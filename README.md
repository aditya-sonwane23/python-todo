# Todo API

A small REST API built with Python 3.11+, FastAPI, and SQLite's standard-library
`sqlite3` module. It stores todos locally and requires no external services.

## Install

From the project directory, create and activate a virtual environment, then
install the application and development dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Run locally

```bash
uvicorn todo_api.main:app --app-dir src --reload
```

The API uses `todos.db` in the current directory by default. To choose another
database file, set `TODO_DATABASE_PATH`.

## Test and measure coverage

Run the baseline tests:

```bash
pytest
```

Run tests with line and branch coverage:

```bash
pytest --cov=todo_api --cov-branch --cov-report=term-missing
```

Tests create an isolated SQLite database under pytest's temporary directory.

## Endpoints

- `POST /todos` creates a todo.
- `GET /todos` lists todos, with optional `q` (case-insensitive substring
  search in title and description), `completed`, `limit` (1-100), and `offset`
  (0 or greater) query parameters.
- `GET /todos/{id}` fetches one todo.
- `PATCH /todos/{id}` updates supplied fields only.
- `DELETE /todos/{id}` deletes one todo.

Titles are trimmed and must contain 1-200 characters. Missing todos return
404; invalid request data and pagination values return 422.
