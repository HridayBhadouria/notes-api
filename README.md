# notes-api

A small, clean **REST API** for notes, built with **FastAPI** and **Pydantic**,
backed by SQLite. CRUD plus search, tag filtering and pagination — with a full
test suite and CI.

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Liveness check |
| `POST` | `/notes` | Create a note |
| `GET` | `/notes` | List notes — `?q=` search, `?tag=` filter, `?limit/?offset` paging |
| `GET` | `/notes/{id}` | Get one note (404 if missing) |
| `PUT` | `/notes/{id}` | Partial update (only provided fields change) |
| `DELETE` | `/notes/{id}` | Delete a note |

Interactive docs are generated automatically at `/docs`.

## Quick start

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
# open http://127.0.0.1:8000/docs
```

```bash
curl -X POST localhost:8000/notes -H "content-type: application/json" \
  -d '{"title": "Buy milk", "tags": ["home"]}'

curl "localhost:8000/notes?tag=home"
curl "localhost:8000/notes?q=milk"
```

## Design notes

- **Layered**: `models.py` (validation) · `db.py` (a small SQLite store) ·
  `main.py` (routes). The store is injected via an app factory
  (`create_app(store)`), so tests run against an in-memory database.
- **Validation** is handled by Pydantic — e.g. an empty title is rejected with
  a `422` before it ever reaches the store.
- **Partial updates**: `PUT` uses `exclude_unset` so you only change the fields
  you send.

## Tests

```bash
pytest -q
```

The suite (`tests/test_api.py`) covers CRUD, validation errors, 404s, search,
tag filtering and pagination using FastAPI's `TestClient`. CI runs it on every
push.

## Docker

```bash
docker build -t notes-api .
docker run -p 8000:8000 notes-api
```

## License

MIT — see [LICENSE](LICENSE).
