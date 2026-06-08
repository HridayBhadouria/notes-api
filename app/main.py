"""A small, well-tested notes REST API built with FastAPI.

Run locally:
    uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/docs for the interactive API docs.
"""
from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException, Query

from .db import Store
from .models import Note, NoteCreate, NoteUpdate


def create_app(store: Store | None = None) -> FastAPI:
    app = FastAPI(
        title="Notes API",
        version="1.0.0",
        description="A small CRUD notes service with search, tag filtering and pagination.",
    )
    app.state.store = store or Store(os.environ.get("NOTES_DB", "notes.db"))

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/notes", response_model=Note, status_code=201)
    def create_note(payload: NoteCreate) -> dict:
        return app.state.store.create(payload.model_dump())

    @app.get("/notes", response_model=list[Note])
    def list_notes(
        tag: str | None = None,
        q: str | None = Query(default=None, description="Search in title and body"),
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
    ) -> list[dict]:
        return app.state.store.list(tag=tag, q=q, limit=limit, offset=offset)

    @app.get("/notes/{note_id}", response_model=Note)
    def get_note(note_id: int) -> dict:
        note = app.state.store.get(note_id)
        if note is None:
            raise HTTPException(status_code=404, detail="note not found")
        return note

    @app.put("/notes/{note_id}", response_model=Note)
    def update_note(note_id: int, payload: NoteUpdate) -> dict:
        note = app.state.store.update(note_id, payload.model_dump(exclude_unset=True))
        if note is None:
            raise HTTPException(status_code=404, detail="note not found")
        return note

    @app.delete("/notes/{note_id}", status_code=204)
    def delete_note(note_id: int) -> None:
        if not app.state.store.delete(note_id):
            raise HTTPException(status_code=404, detail="note not found")

    return app


app = create_app()
