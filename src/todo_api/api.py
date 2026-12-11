"""FastAPI application factory and routes."""

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Response, status

from todo_api.database import initialize_database
from todo_api.models import TodoCreate, TodoResponse, TodoUpdate
from todo_api.repository import TodoRepository


def create_app(database_path: str | Path = "todos.db") -> FastAPI:
    """Create an API application backed by the provided SQLite database."""
    resolved_path = str(database_path)
    initialize_database(resolved_path)
    repository = TodoRepository(resolved_path)
    app = FastAPI(title="Todo API")

    @app.post("/todos", response_model=TodoResponse, status_code=status.HTTP_201_CREATED)
    def create_todo(todo: TodoCreate) -> TodoResponse:
        return repository.create(todo.title, todo.description, todo.completed)

    @app.get("/todos", response_model=list[TodoResponse])
    def list_todos(
        completed: bool | None = None,
        q: str | None = None,
        limit: int = Query(default=100, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ) -> list[TodoResponse]:
        return repository.list(completed, limit, offset, q)

    @app.get("/todos/{todo_id}", response_model=TodoResponse)
    def get_todo(todo_id: int) -> TodoResponse:
        todo = repository.get(todo_id)
        if todo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Todo {todo_id} not found",
            )
        return todo

    @app.patch("/todos/{todo_id}", response_model=TodoResponse)
    def update_todo(todo_id: int, changes: TodoUpdate) -> TodoResponse:
        todo = repository.update(
            todo_id, changes.model_dump(exclude_unset=True)
        )
        if todo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Todo {todo_id} not found",
            )
        return todo

    @app.delete("/todos/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_todo(todo_id: int) -> Response:
        if not repository.delete(todo_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Todo {todo_id} not found",
            )
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return app
