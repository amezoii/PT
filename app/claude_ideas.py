"""Claude-generated build ideas, matched back onto the real inventory."""

from __future__ import annotations

import json
from typing import Any

from . import config
from .ideas import summarize_inventory
from .matcher import InventoryPool, match_build, render_steps
from .partspec import PartSpec

KINDS = [
    "brick", "plate", "tile", "slope", "round", "cone", "wheel", "window",
    "door", "windscreen", "panel", "arch", "hinge", "bar", "plant", "technic",
    "minifig", "baseplate", "other",
]

IDEA_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ideas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Short name for the model."},
                    "tagline": {"type": "string", "description": "One sentence on what it is."},
                    "difficulty": {"type": "string", "enum": ["easy", "medium", "hard"]},
                    "parts": {
                        "type": "array",
                        "description": "The shapes this build needs, in the order they are used.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {
                                    "type": "string",
                                    "description": "lowercase_snake identifier, referenced from steps as {id}",
                                },
                                "label": {"type": "string", "description": "What this part is for, e.g. 'roof slopes'."},
                                "kind": {"type": "string", "enum": KINDS},
                                "qty": {"type": "integer"},
                                "min_studs": {
                                    "type": "integer",
                                    "description": "Minimum width*length in studs, or 0 for no minimum.",
                                },
                                "max_studs": {
                                    "type": "integer",
                                    "description": "Maximum width*length in studs, or 0 for no maximum.",
                                },
                                "color_hint": {
                                    "type": "string",
                                    "description": "Preferred colour word, or empty string for any colour.",
                                },
                                "optional": {"type": "boolean"},
                            },
                            "required": [
                                "id", "label", "kind", "qty",
                                "min_studs", "max_studs", "color_hint", "optional",
                            ],
                            "additionalProperties": False,
                        },
                    },
                    "steps": {
                        "type": "array",
                        "description": "Numbered build steps. Reference parts as {id} placeholders.",
                        "items": {"type": "string"},
                    },
                },
                "required": ["name", "tagline", "difficulty", "parts", "steps"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["ideas"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """You design small, buildable LEGO models from a person's existing collection.

You are given a summary of every brick they own. Invent original models they can \
actually build from those parts — nothing that needs a piece they don't have.

Rules:
- Describe parts by shape, never by a specific LEGO part number or element ID.
- Every step must reference the parts it uses via {placeholder} ids you declared in `parts`.
- Steps must be concrete physical actions: what goes where, which way round, what it \
  connects to. Assume the builder can see the pile of bricks but has never built before.
- Prefer 5-8 steps per model. Simple is fine; a working model beats an ambitious one.
- Mark a part optional when the model still works without it.
- Keep quantities realistic against the counts you were given, and stay well under them \
  so the builder isn't scraping the bottom of the bin.
- Vary the models: don't propose three variations of the same vehicle."""


class ClaudeUnavailable(RuntimeError):
    pass


def _client():
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover - dependency is in requirements
        raise ClaudeUnavailable("The `anthropic` package is not installed.") from exc

    if not config.claude_enabled():
        raise ClaudeUnavailable(
            "No ANTHROPIC_API_KEY set — add one to .env to use Claude-generated ideas."
        )
    return anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)


def _normalize_spec(raw: dict[str, Any]) -> PartSpec:
    """Convert Claude's sentinel-based spec into a real PartSpec."""
    return PartSpec(
        id=raw["id"],
        label=raw.get("label", raw["id"]),
        kind=raw.get("kind", "brick"),
        qty=max(1, int(raw.get("qty", 1))),
        min_studs=raw.get("min_studs") or None,
        max_studs=raw.get("max_studs") or None,
        color_hint=(raw.get("color_hint") or "").strip() or None,
        optional=bool(raw.get("optional", False)),
    )


def generate_ideas(
    inventory: list[dict[str, Any]],
    *,
    count: int = 4,
    theme: str = "",
) -> list[dict[str, Any]]:
    """Ask Claude for build ideas, then match them against the real inventory."""
    client = _client()
    summary = summarize_inventory(inventory)

    ask = f"Suggest {count} models I could build."
    if theme.strip():
        ask += f" Theme or constraint from the builder: {theme.strip()}"

    message = client.messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        output_config={
            "effort": "medium",
            "format": {"type": "json_schema", "schema": IDEA_SCHEMA},
        },
        messages=[
            {
                "role": "user",
                "content": (
                    f"Here is my collection:\n\n```json\n{json.dumps(summary, indent=1)}\n```\n\n{ask}"
                ),
            }
        ],
    )

    if message.stop_reason == "refusal":
        raise ClaudeUnavailable("Claude declined to answer that request.")

    text = next((b.text for b in message.content if b.type == "text"), "")
    if not text:
        raise ClaudeUnavailable("Claude returned an empty response.")

    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ClaudeUnavailable(f"Could not parse Claude's response: {exc}") from exc

    ideas: list[dict[str, Any]] = []
    for index, raw_idea in enumerate(payload.get("ideas", [])):
        pool = InventoryPool(inventory)
        specs = [_normalize_spec(p) for p in raw_idea.get("parts", [])]
        if not specs:
            continue
        result = match_build(specs, pool)

        ideas.append(
            {
                "id": f"claude-{index}",
                "source": "claude",
                "name": raw_idea.get("name", "Untitled build"),
                "tagline": raw_idea.get("tagline", ""),
                "difficulty": raw_idea.get("difficulty", "easy"),
                "buildable": result.satisfied,
                "coverage": round(result.coverage, 3),
                "missing": result.missing,
                "steps": render_steps(raw_idea.get("steps", []), specs),
                "parts": [
                    {
                        "id": s.id,
                        "label": s.label,
                        "requirement": s.describe(),
                        "optional": s.optional,
                        "needed": s.qty,
                        "found": sum(a["quantity"] for a in s.matched),
                        "parts": s.matched,
                    }
                    for s in specs
                ],
            }
        )

    if not ideas:
        raise ClaudeUnavailable("Claude did not return any usable ideas.")
    return ideas
