"""End-to-end API tests against the bundled offline catalog."""

import os
import tempfile
from pathlib import Path

import pytest

os.environ["BODHIS_BRICKS_OFFLINE"] = "1"
os.environ["BODHIS_BRICKS_DB"] = str(Path(tempfile.mkdtemp()) / "test.db")

from fastapi.testclient import TestClient  # noqa: E402

from app import db  # noqa: E402
from app.builds import BUILD_LIBRARY  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    db.init()
    with db.connect() as conn:
        conn.execute("DELETE FROM set_parts")
        conn.execute("DELETE FROM sets")
    with TestClient(app) as test_client:
        yield test_client


def test_status_reports_offline(client):
    body = client.get("/api/status").json()
    assert body["offline_mode"] is True


def test_add_list_and_remove_a_set(client):
    added = client.post("/api/sets", json={"set_num": "demo1"})
    assert added.status_code == 200
    assert added.json()["set"]["set_num"] == "demo1-1"

    sets = client.get("/api/sets").json()
    assert len(sets["sets"]) == 1
    assert sets["summary"]["total_parts"] > 0

    assert client.delete("/api/sets/demo1-1").status_code == 200
    assert client.get("/api/sets").json()["sets"] == []


def test_unknown_set_is_a_clean_400(client):
    response = client.post("/api/sets", json={"set_num": "99999999"})
    assert response.status_code == 400
    assert "offline" in response.json()["detail"].lower()


def test_copies_multiply_the_inventory(client):
    client.post("/api/sets", json={"set_num": "demo2"})
    before = client.get("/api/sets").json()["summary"]["total_parts"]

    client.patch("/api/sets/demo2-1", json={"copies": 3})
    after = client.get("/api/sets").json()["summary"]["total_parts"]
    assert after == before * 3


def test_inventory_combines_multiple_sets(client):
    client.post("/api/sets", json={"set_num": "demo1"})
    one_set = client.get("/api/inventory").json()["summary"]["total_parts"]

    client.post("/api/sets", json={"set_num": "demo3"})
    two_sets = client.get("/api/inventory").json()["summary"]["total_parts"]
    assert two_sets > one_set


def test_ideas_require_an_inventory(client):
    response = client.post("/api/ideas", json={"engine": "templates"})
    assert response.status_code == 400


def test_template_ideas_are_buildable_from_the_demo_box(client):
    client.post("/api/sets", json={"set_num": "demo1"})
    payload = client.post("/api/ideas", json={"engine": "templates"}).json()

    ideas = payload["ideas"]
    assert ideas, "the demo brick box should match at least one build"
    buildable = [i for i in ideas if i["buildable"]]
    assert len(buildable) >= 5

    idea = buildable[0]
    assert idea["steps"]
    assert "{" not in " ".join(idea["steps"]), "all placeholders should be rendered"
    assert any(slot["parts"] for slot in idea["parts"])


def test_claude_engine_falls_back_without_a_key(client, monkeypatch):
    monkeypatch.setattr("app.config.ANTHROPIC_API_KEY", "")
    client.post("/api/sets", json={"set_num": "demo1"})
    payload = client.post("/api/ideas", json={"engine": "claude"}).json()

    assert payload["warnings"], "should explain why Claude was skipped"
    assert payload["ideas"], "should still return template ideas"
    assert all(i["source"] == "template" for i in payload["ideas"])


def test_every_library_build_has_consistent_placeholders():
    for build in BUILD_LIBRARY:
        spec_ids = {s["id"] for s in build["specs"]}
        for step in build["steps"]:
            for token in _placeholders(step):
                assert token in spec_ids, f"{build['id']}: step references unknown {{{token}}}"


def _placeholders(text: str) -> list[str]:
    import re

    return re.findall(r"\{(\w+)\}", text)
