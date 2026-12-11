"""Local development entry point."""

import os

from todo_api.api import create_app


app = create_app(os.getenv("TODO_DATABASE_PATH", "todos.db"))
