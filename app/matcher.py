"""Allocate real inventory parts to the abstract requirements of a build."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .partspec import PartSpec, classify


@dataclass
class MatchResult:
    specs: list[PartSpec]
    satisfied: bool
    coverage: float  # 0..1, how much of the required quantity we could fill
    missing: list[str]


class InventoryPool:
    """Tracks how many of each inventory line are still unallocated.

    A pool is scoped to a single build so two ideas can both claim the same
    bricks — you build one at a time.
    """

    def __init__(self, inventory: list[dict[str, Any]]):
        self.lines: list[dict[str, Any]] = []
        for row in inventory:
            shape = classify(row["name"])
            self.lines.append(
                {
                    **row,
                    "shape": shape,
                    "remaining": int(row["quantity"]),
                }
            )

    def take(self, spec: PartSpec) -> tuple[list[dict[str, Any]], int]:
        """Allocate up to ``spec.qty`` parts. Returns (allocations, shortfall)."""
        needed = spec.qty
        allocations: list[dict[str, Any]] = []

        # Two passes: exact kind match first, then allow substitute kinds.
        for strict in (True, False):
            if needed <= 0:
                break
            candidates = [
                line
                for line in self.lines
                if line["remaining"] > 0 and spec.matches(line["shape"], strict=strict)
            ]
            candidates.sort(key=lambda line: self._priority(line, spec), reverse=True)

            for line in candidates:
                if needed <= 0:
                    break
                take = min(needed, line["remaining"])
                line["remaining"] -= take
                needed -= take
                allocations.append(
                    {
                        "part_num": line["part_num"],
                        "name": line["name"],
                        "color_name": line["color_name"],
                        "color_rgb": line["color_rgb"],
                        "img_url": line["img_url"],
                        "quantity": take,
                        "shape": line["shape"].describe(),
                        "substitute": not spec.matches(line["shape"], strict=True),
                    }
                )

        return allocations, needed

    @staticmethod
    def _priority(line: dict[str, Any], spec: PartSpec) -> tuple:
        """Prefer the requested colour, then plentiful parts, for a tidy model."""
        colour_bonus = 0
        if spec.color_hint:
            hint = spec.color_hint.lower()
            if hint in line["color_name"].lower():
                colour_bonus = 2
        return (colour_bonus, line["remaining"])


def match_build(specs: list[PartSpec], pool: InventoryPool) -> MatchResult:
    """Fill every spec from the pool, reporting what couldn't be covered."""
    total_needed = 0
    total_filled = 0
    missing: list[str] = []

    for spec in specs:
        allocations, shortfall = pool.take(spec)
        spec.matched = allocations
        filled = sum(a["quantity"] for a in allocations)

        if not spec.optional:
            total_needed += spec.qty
            total_filled += filled
            if shortfall > 0:
                missing.append(f"{shortfall}x {spec.describe().split('x ', 1)[-1]}")

    coverage = 1.0 if total_needed == 0 else total_filled / total_needed
    required_specs = [s for s in specs if not s.optional]
    satisfied = all(
        sum(a["quantity"] for a in s.matched) >= s.qty for s in required_specs
    )
    return MatchResult(specs=specs, satisfied=satisfied, coverage=coverage, missing=missing)


def _pluralize(word: str) -> str:
    if word.endswith(("s", "x", "ch", "sh")):
        return word + "es"
    return word + "s"


def _describe_match(spec: PartSpec) -> tuple[str, str, str]:
    """Return (prefix, kind, suffix) for the part a spec resolved to.

    e.g. ("red 2x4", "brick", "") — split so the caller can pluralize the kind
    or drop it when the surrounding sentence already supplies the noun.
    """
    if spec.matched:
        first = spec.matched[0]
        shape = first["shape"]  # "2x4 brick" or just "wheel"
        head, _, kind = shape.rpartition(" ")
        colour = first["color_name"].lower()
        prefix = f"{colour} {head}".strip() if head else colour
        return prefix, kind or shape, ""

    # Nothing matched — fall back to the abstract requirement.
    described = spec.describe().split("x ", 1)[-1]
    head, _, kind = described.rpartition(" ")
    return head, kind or described, ""


# A noun immediately after a placeholder that the substitution already supplies.
_TRAILING_NOUN = re.compile(r"\{(\w+)\}(\s+)([A-Za-z]+)")


def render_steps(steps: list[str], specs: list[PartSpec]) -> list[str]:
    """Replace ``{spec_id}`` placeholders in step text with real part names.

    Template steps are written as ``"Stack the {body} bricks"`` so they read
    naturally when a placeholder can't be filled. Once we substitute a real
    part the noun would double up ("2x4 brick bricks"), so an immediately
    following noun that repeats the part kind — or the generic "piece" — is
    absorbed, carrying its plurality onto the substituted text.
    """
    parts = {spec.id: _describe_match(spec) for spec in specs}
    quantities = {spec.id: spec.qty for spec in specs}

    def substitute(match: re.Match[str]) -> str:
        spec_id, gap, next_word = match.group(1), match.group(2), match.group(3)
        if spec_id not in parts:
            return match.group(0)
        prefix, kind, _ = parts[spec_id]

        singular = next_word[:-1] if next_word.endswith("s") else next_word
        redundant = singular.lower() in {kind.lower(), "piece"}
        if not redundant:
            # The following word is real prose ("onto", "flat"), so plurality has
            # to come from how many of the part the build calls for.
            noun = _pluralize(kind) if quantities[spec_id] > 1 else kind
            return f"{prefix} {noun}".strip() + gap + next_word

        noun = _pluralize(kind) if next_word.endswith("s") else kind
        return f"{prefix} {noun}".strip()

    rendered = []
    for step in steps:
        text = _TRAILING_NOUN.sub(substitute, step)
        # Any placeholder the regex didn't reach: end of sentence, or followed by
        # punctuation. Nothing supplies a noun here, so pluralize from the quantity.
        for spec in specs:
            prefix, kind, _ = parts[spec.id]
            noun = _pluralize(kind) if spec.qty > 1 else kind
            text = text.replace("{" + spec.id + "}", f"{prefix} {noun}".strip())
        rendered.append(text)
    return rendered
