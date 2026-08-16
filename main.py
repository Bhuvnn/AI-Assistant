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
from backend.api.conversations import router as conversations_router
from backend.core.config import APP_NAME, APP_VERSION
from backend.memory.sqlite_db import init_sqlite_db
from backend.memory.vector_db import init_vector_db

print(f"[MAIN] Starting {APP_NAME} v{APP_VERSION} backend server initialization...")

# Initialize FastAPI application with configuration metadata
app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION
)

# Initialize database schemas on startup (SQLite and ChromaDB Vector Store)
print("[MAIN] Triggering database schema initializations...")
init_sqlite_db()
init_vector_db()

# Mount API routers for root health checks, conversations CRUD, and chat operations
print("[MAIN] Mounting API routers...")
app.include_router(main_router)
app.include_router(chat_router)
app.include_router(conversations_router)

print("[MAIN] AIOS Backend application successfully initialized and ready to accept requests.")

