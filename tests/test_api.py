import pytest
from fastapi.testclient import TestClient

from app.db import Store
from app.main import create_app


@pytest.fixture
def client():
    return TestClient(create_app(Store(":memory:")))


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_and_get(client):
    r = client.post("/notes", json={"title": "First", "body": "hello", "tags": ["a"]})
    assert r.status_code == 201
    note = r.json()
    assert note["id"] >= 1 and note["title"] == "First" and note["tags"] == ["a"]

    got = client.get(f"/notes/{note['id']}").json()
    assert got == note


def test_get_missing_returns_404(client):
    assert client.get("/notes/999").status_code == 404


def test_validation_rejects_empty_title(client):
    assert client.post("/notes", json={"title": ""}).status_code == 422


def test_update_is_partial(client):
    nid = client.post("/notes", json={"title": "T", "body": "B"}).json()["id"]
    r = client.put(f"/notes/{nid}", json={"body": "B2"})
    assert r.status_code == 200
    assert r.json()["title"] == "T" and r.json()["body"] == "B2"


def test_delete(client):
    nid = client.post("/notes", json={"title": "x"}).json()["id"]
    assert client.delete(f"/notes/{nid}").status_code == 204
    assert client.get(f"/notes/{nid}").status_code == 404


def test_search_and_tag_filter(client):
    client.post("/notes", json={"title": "groceries", "tags": ["home"]})
    client.post("/notes", json={"title": "deploy server", "tags": ["work"]})

    assert len(client.get("/notes", params={"q": "deploy"}).json()) == 1
    assert len(client.get("/notes", params={"tag": "home"}).json()) == 1
    assert len(client.get("/notes").json()) == 2


def test_pagination(client):
    for i in range(5):
        client.post("/notes", json={"title": f"n{i}"})
    page = client.get("/notes", params={"limit": 2, "offset": 0}).json()
    assert len(page) == 2
