"""Rebrickable API client (with an offline sample catalog for demos/tests)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import httpx

from . import config, db

API_ROOT = "https://rebrickable.com/api/v3/lego"
SAMPLE_DIR = Path(__file__).resolve().parent / "sample_data"


class RebrickableError(RuntimeError):
    """Raised for problems the user needs to know about (bad key, unknown set)."""


def normalize_set_num(raw: str) -> str:
    """``75192`` -> ``75192-1``. Rebrickable set numbers carry a version suffix."""
    cleaned = raw.strip().lower()
    cleaned = re.sub(r"\s+", "", cleaned)
    if not cleaned:
        raise RebrickableError("Please enter a set number.")
    if "-" not in cleaned:
        cleaned = f"{cleaned}-1"
    return cleaned


def _headers() -> dict[str, str]:
    return {
        "Authorization": f"key {config.REBRICKABLE_API_KEY}",
        "Accept": "application/json",
    }


def _get(url: str, *, params: dict[str, Any] | None = None) -> dict[str, Any]:
    cache_key = url + ("?" + "&".join(f"{k}={v}" for k, v in sorted((params or {}).items())))
    cached = db.cache_get(cache_key)
    if cached is not None:
        return cached

    try:
        response = httpx.get(url, headers=_headers(), params=params, timeout=30.0)
    except httpx.HTTPError as exc:
        raise RebrickableError(f"Could not reach Rebrickable: {exc}") from exc

    if response.status_code == 401:
        raise RebrickableError(
            "Rebrickable rejected the API key. Check REBRICKABLE_API_KEY in your .env file."
        )
    if response.status_code == 404:
        raise RebrickableError("Rebrickable has no record of that set number.")
    if response.status_code == 429:
        raise RebrickableError("Rebrickable rate limit hit — wait a minute and try again.")
    if response.status_code >= 400:
        raise RebrickableError(f"Rebrickable returned HTTP {response.status_code}.")

    payload = response.json()
    db.cache_put(cache_key, payload)
    return payload


# --- offline sample catalog -------------------------------------------------


def _sample_sets() -> dict[str, Any]:
    path = SAMPLE_DIR / "sets.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def _offline_set(set_num: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    catalog = _sample_sets()
    entry = catalog.get(set_num)
    if entry is None:
        known = ", ".join(sorted(catalog)) or "none"
        raise RebrickableError(
            f"Offline mode only knows these sets: {known}. "
            "Add a REBRICKABLE_API_KEY to look up any set."
        )
    return entry["set"], entry["parts"]


# --- public API -------------------------------------------------------------


def fetch_set(set_num: str) -> dict[str, Any]:
    """Set metadata: name, year, piece count, box image."""
    set_num = normalize_set_num(set_num)
    if not config.rebrickable_enabled():
        return _offline_set(set_num)[0]
    return _get(f"{API_ROOT}/sets/{set_num}/")


def fetch_set_parts(set_num: str) -> list[dict[str, Any]]:
    """Full part inventory for a set, flattened to one row per part+colour."""
    set_num = normalize_set_num(set_num)
    if not config.rebrickable_enabled():
        return _offline_set(set_num)[1]

    parts: list[dict[str, Any]] = []
    page = 1
    while True:
        payload = _get(
            f"{API_ROOT}/sets/{set_num}/parts/",
            params={"page": page, "page_size": 1000, "inc_part_details": 1},
        )
        for item in payload.get("results", []):
            if item.get("is_spare"):
                continue  # spares would inflate counts of tiny parts
            part = item.get("part", {})
            color = item.get("color", {})
            parts.append(
                {
                    "part_num": part.get("part_num", "?"),
                    "name": part.get("name", "Unknown part"),
                    "color_id": color.get("id", -1),
                    "color_name": color.get("name", "Unknown"),
                    "color_rgb": color.get("rgb"),
                    "quantity": item.get("quantity", 0),
                    "img_url": part.get("part_img_url"),
                }
            )
        if not payload.get("next"):
            break
        page += 1
        if page > 40:  # ~40k parts; nothing real is bigger
            break

    if not parts:
        raise RebrickableError("Rebrickable returned no parts for that set.")
    return parts


def search_sets(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search by name, for when the user doesn't know the number."""
    if not config.rebrickable_enabled():
        catalog = _sample_sets()
        needle = query.lower()
        return [
            entry["set"]
            for entry in catalog.values()
            if needle in entry["set"]["name"].lower() or needle in entry["set"]["set_num"]
        ][:limit]

    payload = _get(f"{API_ROOT}/sets/", params={"search": query, "page_size": limit})
    return payload.get("results", [])
