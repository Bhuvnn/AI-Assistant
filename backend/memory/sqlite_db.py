"""
backend/memory/database.py - SQLAlchemy Database Connection & Initialization

This module manages the persistent storage layer setup for SQLite using SQLAlchemy.
It instantiates the database engine, configures thread-local database sessions (`SessionLocal`),
and provides the `init_db()` utility function to initialize database tables on startup.

Design Decisions:
    - SQLite was chosen for zero-configuration, lightweight local file-based persistence ('memory.db').
    - `autocommit=False, autoflush=False` are standard SQLAlchemy ORM session practices to ensure explicit transaction boundaries.
    - Lazy import of `Base` inside `init_db()` avoids circular import issues between ORM models and database setup.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.core.config import DB_URL

# Instantiate SQLAlchemy database engine connected to SQLite DB URL
engine = create_engine(DB_URL)

# Configure session factory for creating short-lived database sessions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)






def init_sqlite_db():
    """
    Initialize all database tables defined in SQLAlchemy ORM models (`backend.memory.models`).
    
    Creates table schemas (conversations, messages) in SQLite if they do not already exist.
    Called once during FastAPI application startup in main.py.
    """
    print(f"[SQLITE_DB] Initializing SQLite database at '{DB_URL}'...")
    from backend.memory.models import Base
    Base.metadata.create_all(bind=engine)
    print("[SQLITE_DB] SQLite database tables initialized successfully.")