"""Tests for the Claude idea path, with the API call stubbed out.

These verify our half of the contract: that a schema-shaped response is turned
into ideas whose parts are matched against the real inventory. They do not
exercise the network.
"""

import json
import types

import pytest

from app import claude_ideas


def line(name, color="Red", quantity=20, part_num="0001"):
    return {
        "part_num": part_num,
        "name": name,
        "color_name": color,
        "color_rgb": "C91A09",
        "quantity": quantity,
        "img_url": "http://example.test/p.png",
    }


INVENTORY = [
    line("Brick 2 x 4", quantity=20),
    line("Plate 2 x 6", color="Green", quantity=10, part_num="3795"),
    line("Slope 45 2 x 2", color="Black", quantity=6, part_num="3039"),
]

RESPONSE = {
    "ideas": [
        {
            "name": "Test Tower",
            "tagline": "A tower for testing.",
            "difficulty": "easy",
            "parts": [
                {
                    "id": "base", "label": "base plate", "kind": "plate", "qty": 1,
                    "min_studs": 8, "max_studs": 0, "color_hint": "green", "optional": False,
                },
                {
                    "id": "body", "label": "tower bricks", "kind": "brick", "qty": 6,
                    "min_studs": 0, "max_studs": 0, "color_hint": "", "optional": False,
                },
                {
                    "id": "cap", "label": "roof", "kind": "slope", "qty": 2,
                    "min_studs": 0, "max_studs": 0, "color_hint": "", "optional": True,
                },
            ],
            "steps": [
                "Put the {base} down.",
                "Stack the {body} bricks on it.",
                "Top it with the {cap} pieces.",
            ],
        }
    ]
}


def fake_client(payload, stop_reason="end_turn"):
    """Stand-in for anthropic.Anthropic with just the surface we use."""
    captured = {}

    def create(**kwargs):
        captured.update(kwargs)
        block = types.SimpleNamespace(type="text", text=json.dumps(payload))
        return types.SimpleNamespace(content=[block], stop_reason=stop_reason)

    client = types.SimpleNamespace(messages=types.SimpleNamespace(create=create))
    return client, captured


def test_generates_and_matches_ideas(monkeypatch):
    client, captured = fake_client(RESPONSE)
    monkeypatch.setattr(claude_ideas, "_client", lambda: client)

    ideas = claude_ideas.generate_ideas(INVENTORY, count=1, theme="towers")
    assert len(ideas) == 1

    idea = ideas[0]
    assert idea["source"] == "claude"
    assert idea["name"] == "Test Tower"
    assert idea["buildable"]
    # The colour hint was honoured and real parts were attached.
    base = next(p for p in idea["parts"] if p["id"] == "base")
    assert base["parts"][0]["color_name"] == "Green"
    # Placeholders resolved to actual parts.
    assert "{" not in " ".join(idea["steps"])
    assert "red 2x4 bricks" in idea["steps"][1]


def test_prompt_carries_the_inventory_and_theme(monkeypatch):
    client, captured = fake_client(RESPONSE)
    monkeypatch.setattr(claude_ideas, "_client", lambda: client)

    claude_ideas.generate_ideas(INVENTORY, count=3, theme="pirates")

    prompt = captured["messages"][0]["content"]
    assert "Brick 2 x 4" in prompt
    assert "pirates" in prompt
    assert "Suggest 3 models" in prompt
    # Structured output is requested so we can parse the reply.
    assert captured["output_config"]["format"]["type"] == "json_schema"


def test_sentinel_zero_means_no_constraint(monkeypatch):
    """min_studs/max_studs of 0 must not be read as "must be 0 studs"."""
    spec = claude_ideas._normalize_spec(
        {"id": "a", "label": "a", "kind": "brick", "qty": 2,
         "min_studs": 0, "max_studs": 0, "color_hint": "", "optional": False}
    )
    assert spec.min_studs is None
    assert spec.max_studs is None
    assert spec.color_hint is None


def test_refusal_is_surfaced(monkeypatch):
    client, _ = fake_client(RESPONSE, stop_reason="refusal")
    monkeypatch.setattr(claude_ideas, "_client", lambda: client)

    with pytest.raises(claude_ideas.ClaudeUnavailable):
        claude_ideas.generate_ideas(INVENTORY)


def test_unparseable_response_is_surfaced(monkeypatch):
    def create(**kwargs):
        block = types.SimpleNamespace(type="text", text="not json{")
        return types.SimpleNamespace(content=[block], stop_reason="end_turn")

    client = types.SimpleNamespace(messages=types.SimpleNamespace(create=create))
    monkeypatch.setattr(claude_ideas, "_client", lambda: client)

    with pytest.raises(claude_ideas.ClaudeUnavailable):
        claude_ideas.generate_ideas(INVENTORY)


def test_missing_key_raises_before_any_call(monkeypatch):
    monkeypatch.setattr("app.config.ANTHROPIC_API_KEY", "")
    with pytest.raises(claude_ideas.ClaudeUnavailable, match="ANTHROPIC_API_KEY"):
        claude_ideas.generate_ideas(INVENTORY)
