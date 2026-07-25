"""Idea generation: rule-based templates first, Claude on request."""

from __future__ import annotations

from typing import Any

from .builds import BUILD_LIBRARY
from .matcher import InventoryPool, match_build, render_steps
from .partspec import PartSpec


def _spec_payload(spec: PartSpec) -> dict[str, Any]:
    return {
        "id": spec.id,
        "label": spec.label,
        "requirement": spec.describe(),
        "optional": spec.optional,
        "needed": spec.qty,
        "found": sum(a["quantity"] for a in spec.matched),
        "parts": spec.matched,
    }


def evaluate_build(build: dict[str, Any], inventory: list[dict[str, Any]]) -> dict[str, Any]:
    """Match one template against an inventory and render its instructions."""
    pool = InventoryPool(inventory)
    specs = [PartSpec.from_dict(s) for s in build["specs"]]
    result = match_build(specs, pool)

    return {
        "id": build["id"],
        "source": "template",
        "name": build["name"],
        "tagline": build.get("tagline", ""),
        "difficulty": build.get("difficulty", "easy"),
        "buildable": result.satisfied,
        "coverage": round(result.coverage, 3),
        "missing": result.missing,
        "steps": render_steps(build["steps"], specs),
        "parts": [_spec_payload(s) for s in specs],
    }


def template_ideas(
    inventory: list[dict[str, Any]],
    *,
    include_partial: bool = True,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Score every build in the library against what the user owns."""
    ideas = [evaluate_build(build, inventory) for build in BUILD_LIBRARY]

    if not include_partial:
        ideas = [i for i in ideas if i["buildable"]]
    else:
        # A build we can barely start isn't a useful suggestion.
        ideas = [i for i in ideas if i["buildable"] or i["coverage"] >= 0.5]

    ideas.sort(key=lambda i: (i["buildable"], i["coverage"]), reverse=True)
    return ideas[:limit] if limit else ideas


def summarize_inventory(inventory: list[dict[str, Any]], top_n: int = 60) -> dict[str, Any]:
    """A compact view of the collection — used for the UI and for Claude prompts."""
    from .partspec import classify

    by_kind: dict[str, int] = {}
    colors: dict[str, int] = {}
    for row in inventory:
        shape = classify(row["name"])
        by_kind[shape.kind] = by_kind.get(shape.kind, 0) + row["quantity"]
        colors[row["color_name"]] = colors.get(row["color_name"], 0) + row["quantity"]

    biggest = sorted(inventory, key=lambda r: r["quantity"], reverse=True)[:top_n]
    return {
        "total_parts": sum(r["quantity"] for r in inventory),
        "distinct_lines": len(inventory),
        "by_kind": dict(sorted(by_kind.items(), key=lambda kv: kv[1], reverse=True)),
        "by_color": dict(sorted(colors.items(), key=lambda kv: kv[1], reverse=True)[:15]),
        "notable_parts": [
            {
                "name": r["name"],
                "color": r["color_name"],
                "quantity": r["quantity"],
                "shape": classify(r["name"]).describe(),
            }
            for r in biggest
        ],
    }
