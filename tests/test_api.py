"""Baseline tests for the Todo API's primary flows."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from todo_api.api import create_app


@pytest.fixture
def client(tmp_path) -> Iterator[TestClient]:
    app = create_app(tmp_path / "test-todos.sqlite3")
    with TestClient(app) as test_client:
        yield test_client


def test_create_todo(client: TestClient) -> None:
    response = client.post(
        "/todos",
        json={"title": "Write tests", "description": "Cover the main API flows"},
    )

    assert response.status_code == 201
    todo = response.json()
    assert todo["id"] == 1
    assert todo["title"] == "Write tests"
    assert todo["description"] == "Cover the main API flows"
    assert todo["completed"] is False
    assert todo["created_at"] == todo["updated_at"]


def test_list_todos(client: TestClient) -> None:
    client.post("/todos", json={"title": "First"})
    client.post("/todos", json={"title": "Second"})

    response = client.get("/todos")

    assert response.status_code == 200
    assert [todo["title"] for todo in response.json()] == ["First", "Second"]


def test_list_todos_searches_title_case_insensitively_and_trims_query(
    client: TestClient,
) -> None:
    client.post("/todos", json={"title": "Write a searchable note"})
    client.post("/todos", json={"title": "Unrelated"})

    response = client.get("/todos", params={"q": "  SEARCHABLE  "})

    assert response.status_code == 200
    assert [todo["title"] for todo in response.json()] == ["Write a searchable note"]


def test_list_todos_searches_description(client: TestClient) -> None:
    client.post(
        "/todos",
        json={"title": "Prepare agenda", "description": "Review meeting notes"},
    )
    client.post("/todos", json={"title": "Other task", "description": "Buy milk"})

    response = client.get("/todos", params={"q": "MEETING NOTES"})

    assert response.status_code == 200
    assert [todo["title"] for todo in response.json()] == ["Prepare agenda"]


def test_list_todos_search_returns_no_matches(client: TestClient) -> None:
    client.post("/todos", json={"title": "Existing task"})

    response = client.get("/todos", params={"q": "not present"})

    assert response.status_code == 200
    assert response.json() == []


def test_fetch_todo(client: TestClient) -> None:
    created = client.post("/todos", json={"title": "Fetch me"}).json()

    response = client.get(f"/todos/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_update_todo_preserves_omitted_fields(client: TestClient) -> None:
    created = client.post(
        "/todos",
        json={"title": "Original", "description": "Keep this description"},
    ).json()

    response = client.patch(f"/todos/{created['id']}", json={"completed": True})

    assert response.status_code == 200
    updated = response.json()
    assert updated["title"] == "Original"
    assert updated["description"] == "Keep this description"
    assert updated["completed"] is True
    assert updated["updated_at"] >= created["updated_at"]


def test_delete_todo(client: TestClient) -> None:
    created = client.post("/todos", json={"title": "Remove me"}).json()

    response = client.delete(f"/todos/{created['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/todos").json() == []


@pytest.mark.parametrize("title", ["", "   ", "x" * 201])
def test_create_todo_rejects_invalid_title(
    client: TestClient,
    title: str,
) -> None:
    response = client.post("/todos", json={"title": title})

    assert response.status_code == 422
    assert client.get("/todos").json() == []


def test_create_todo_rejects_unexpected_fields(client: TestClient) -> None:
    response = client.post(
        "/todos",
        json={"title": "Valid title", "unexpected": True},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "   "},
        {"description": None},
        {"unexpected": True},
    ],
)
def test_update_todo_rejects_invalid_fields(
    client: TestClient,
    payload: dict[str, object],
) -> None:
    created = client.post("/todos", json={"title": "Keep this title"}).json()

    response = client.patch(f"/todos/{created['id']}", json=payload)

    assert response.status_code == 422
    assert client.get(f"/todos/{created['id']}").json()["title"] == (
        "Keep this title"
    )


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("get", "/todos/999", None),
        ("patch", "/todos/999", {"completed": True}),
        ("delete", "/todos/999", None),
    ],
)
def test_missing_todo_endpoints_return_404(
    client: TestClient,
    method: str,
    path: str,
    payload: dict[str, object] | None,
) -> None:
    response = client.request(method, path, json=payload)

    assert response.status_code == 404


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
        {"completed": "not-a-boolean"},
    ],
)
def test_list_todos_rejects_invalid_query_parameters(
    client: TestClient,
    params: dict[str, object],
) -> None:
    response = client.get("/todos", params=params)

    assert response.status_code == 422
