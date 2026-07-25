"""FastAPI app: owned-set management plus build-idea generation."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import claude_ideas, config, db, ideas as ideas_mod, rebrickable

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init()
    yield


app = FastAPI(title="Bodhi's Bricks", version="1.0.0", lifespan=lifespan)


# --- request models ---------------------------------------------------------


class AddSetRequest(BaseModel):
    set_num: str = Field(..., description="Set number, e.g. 75192 or 75192-1")


class CopiesRequest(BaseModel):
    copies: int = Field(1, ge=1, le=99)


class IdeasRequest(BaseModel):
    set_nums: list[str] | None = None
    engine: str = Field("templates", pattern="^(templates|claude|both)$")
    include_partial: bool = True
    count: int = Field(4, ge=1, le=8)
    theme: str = ""


# --- meta -------------------------------------------------------------------


@app.get("/api/status")
def status() -> dict[str, Any]:
    return {
        "rebrickable": config.rebrickable_enabled(),
        "claude": config.claude_enabled(),
        "claude_model": config.CLAUDE_MODEL,
        "offline_mode": not config.rebrickable_enabled(),
    }


# --- sets -------------------------------------------------------------------


@app.get("/api/sets")
def get_sets() -> dict[str, Any]:
    owned = db.list_sets()
    inv = db.inventory()
    return {"sets": owned, "summary": ideas_mod.summarize_inventory(inv)}


@app.post("/api/sets")
def post_set(body: AddSetRequest) -> dict[str, Any]:
    try:
        set_num = rebrickable.normalize_set_num(body.set_num)
        info = rebrickable.fetch_set(set_num)
        parts = rebrickable.fetch_set_parts(set_num)
    except rebrickable.RebrickableError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    info.setdefault("set_num", set_num)
    db.add_set(info, parts)
    return {"set": info, "part_lines": len(parts)}


@app.patch("/api/sets/{set_num}")
def patch_set(set_num: str, body: CopiesRequest) -> dict[str, Any]:
    if not db.has_set(set_num):
        raise HTTPException(status_code=404, detail="You don't own that set.")
    db.set_copies(set_num, body.copies)
    return {"ok": True, "set_num": set_num, "copies": body.copies}


@app.delete("/api/sets/{set_num}")
def delete_set(set_num: str) -> dict[str, Any]:
    if not db.has_set(set_num):
        raise HTTPException(status_code=404, detail="You don't own that set.")
    db.remove_set(set_num)
    return {"ok": True}


@app.get("/api/search")
def search(q: str) -> dict[str, Any]:
    try:
        return {"results": rebrickable.search_sets(q)}
    except rebrickable.RebrickableError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# --- inventory & ideas ------------------------------------------------------


@app.get("/api/inventory")
def get_inventory(limit: int = 400) -> dict[str, Any]:
    inv = db.inventory()
    return {
        "summary": ideas_mod.summarize_inventory(inv),
        "parts": inv[:limit],
        "truncated": len(inv) > limit,
    }


@app.post("/api/ideas")
def post_ideas(body: IdeasRequest) -> dict[str, Any]:
    inv = db.inventory(body.set_nums)
    if not inv:
        raise HTTPException(
            status_code=400,
            detail="No parts to work with — add at least one set first.",
        )

    results: list[dict[str, Any]] = []
    warnings: list[str] = []

    if body.engine in {"templates", "both"}:
        results.extend(
            ideas_mod.template_ideas(inv, include_partial=body.include_partial)
        )

    if body.engine in {"claude", "both"}:
        try:
            results.extend(
                claude_ideas.generate_ideas(inv, count=body.count, theme=body.theme)
            )
        except claude_ideas.ClaudeUnavailable as exc:
            if body.engine == "claude":
                # Nothing else would be returned, so fall back rather than fail.
                warnings.append(f"{exc} Showing template ideas instead.")
                results.extend(
                    ideas_mod.template_ideas(inv, include_partial=body.include_partial)
                )
            else:
                warnings.append(str(exc))
        except Exception as exc:  # noqa: BLE001 - surface API errors to the UI
            warnings.append(f"Claude request failed: {exc}")
            if body.engine == "claude":
                results.extend(
                    ideas_mod.template_ideas(inv, include_partial=body.include_partial)
                )

    results.sort(key=lambda i: (i["source"] == "claude", i["buildable"], i["coverage"]), reverse=True)
    return {
        "ideas": results,
        "warnings": warnings,
        "inventory_summary": ideas_mod.summarize_inventory(inv),
    }


# --- static frontend --------------------------------------------------------

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
