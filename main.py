"""
main.py - Application Entry Point

This file serves as the main execution entry point for the AIOS (AI Operating System) FastAPI backend application.
It initializes the FastAPI web server instance, triggers database schema initialization (SQLite via SQLAlchemy),
and mounts API routers for core application routes and chat endpoints.

Data Flow:
    Client HTTP Requests -> FastAPI App Router Dispatcher -> API Endpoints (chat.py, routes.py, conversations.py)
"""

from fastapi import FastAPI
from backend.api.routes import router as main_router
from backend.api.chat import router as chat_router
from backend.core.config import APP_NAME, APP_VERSION
from backend.memory.database import init_db

# Initialize FastAPI application with configuration metadata
app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION
)

# Initialize database schema on startup by creating all defined ORM tables (conversations, messages) if they do not exist
init_db()

# Mount API routers for root health checks and chat operations
app.include_router(main_router)
app.include_router(chat_router)
