"""
backend/memory/models.py - SQLAlchemy ORM Data Models

This module defines the relational database schema using SQLAlchemy 2.0 style Mapped columns.
The database schema consists of two core tables:
    1. conversations: Represents chat session metadata (title, created_at, updated_at timestamps).
    2. messages: Represents individual chat messages (role, content, timestamp) linked to a conversation.

Relationships & Cascades:
    - One-to-Many relationship from Conversation to Message.
    - `cascade="all, delete-orphan"` ensures that deleting a conversation automatically removes all associated messages.
"""

from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    """Base ORM declarative class from which all SQL models inherit."""
    pass


class Conversation(Base):
    """
    ORM Model representing a conversation session thread.

    Table: conversations

    Attributes:
        id (int): Auto-incrementing primary key identifier.
        title (str): Display title of the conversation (max length 255).
        created_at (datetime): Time of session creation in UTC timezone.
        updated_at (datetime): Time of last modification/message insertion in UTC timezone.
        messages (list[Message]): One-to-Many bidirectional relationship to child Message objects.
    """
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(primary_key=True)

    title: Mapped[str] = mapped_column(String(255))

    # Explicit lambda ensures dynamic generation of UTC timestamp on record insert
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    # Updates timestamp automatically whenever conversation record is modified
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationship to child messages with orphan cleanup on conversation deletion
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
    )


class Message(Base):
    """
    ORM Model representing an individual message within a conversation.

    Table: messages

    Attributes:
        id (int): Auto-incrementing primary key identifier.
        conversation_id (int): Foreign key referencing conversations.id.
        role (str): Sender role, typically "user" or "assistant" (max length 20).
        content (str): Text body of the message.
        created_at (datetime): Message timestamp in UTC timezone.
        conversation (Conversation): Many-to-One relationship back to parent Conversation.
    """
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id")
    )

    role: Mapped[str] = mapped_column(String(20))

    content: Mapped[str] = mapped_column(String)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    # Inverse relationship to parent Conversation instance
    conversation: Mapped["Conversation"] = relationship(
        back_populates="messages"
    )