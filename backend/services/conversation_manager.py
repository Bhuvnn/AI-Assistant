"""
backend/services/conversation_manager.py - Conversation Data Access & Transformation Service

This service module abstracts database CRUD operations for Conversation and Message entities.
It acts as the data access layer between FastAPI API routes and the underlying SQLAlchemy ORM / SQLite database.

Design Decision:
    - Encapsulating database interaction inside explicit try...finally blocks ensures database connections
      are safely closed back to the pool after every transaction, preventing connection leakage.
    - `convert_messages_to_langchain_format` acts as an adapter converting database Message models
      into LangChain `HumanMessage` and `AIMessage` domain objects.
"""

from typing import List, Optional
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from sqlalchemy import select

from backend.memory.database import SessionLocal
from backend.memory.models import Conversation, Message


def create_conversation(title: str) -> Conversation:
    """
    Create a new conversation session record in SQLite.

    Args:
        title (str): Display title of the conversation.

    Returns:
        Conversation: Persistent SQLAlchemy Conversation ORM instance with populated ID and timestamps.
    """
    db = SessionLocal()
    try:
        conversation = Conversation(title=title)
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        return conversation
    finally:
        db.close()


def get_all_conversations() -> List[Conversation]:
    """
    Retrieve all conversation records stored in the database.

    Returns:
        List[Conversation]: List of all Conversation ORM objects.
    """
    db = SessionLocal()
    try:
        statement = select(Conversation)
        conversations = db.execute(statement).scalars().all()
        return conversations
    finally:
        db.close()


def get_conversation(conversation_id: int) -> Optional[Conversation]:
    """
    Retrieve a single conversation record by its primary key ID.

    Args:
        conversation_id (int): Primary key ID of the conversation.

    Returns:
        Optional[Conversation]: Conversation ORM object if found, otherwise None.
    """
    db = SessionLocal()
    try:
        statement = select(Conversation).where(
            Conversation.id == conversation_id
        )
        conversation = db.execute(statement).scalar_one_or_none()
        return conversation
    finally:
        db.close()


def delete_conversation(conversation_id: int) -> bool:
    """
    Delete a conversation record and cascade-delete all associated messages.

    Args:
        conversation_id (int): Primary key ID of the target conversation.

    Returns:
        bool: True if conversation was found and deleted, False if not found.
    """
    db = SessionLocal()
    try:
        statement = select(Conversation).where(
            Conversation.id == conversation_id
        )
        conversation = db.execute(statement).scalar_one_or_none()

        if conversation:
            db.delete(conversation)
            db.commit()
            return True
        else:
            return False
    finally:
        db.close()


def rename_conversation(conversation_id: int, new_title: str) -> Optional[Conversation]:
    """
    Update the display title of a conversation record.

    Args:
        conversation_id (int): Primary key ID of the conversation.
        new_title (str): New title string.

    Returns:
        Optional[Conversation]: Updated Conversation ORM object if found, otherwise None.
    """
    db = SessionLocal()
    try:
        statement = select(Conversation).where(
            Conversation.id == conversation_id
        )
        conversation = db.execute(statement).scalar_one_or_none()

        if conversation:
            conversation.title = new_title
            db.commit()
            db.refresh(conversation)
            return conversation
        else:
            return None
    finally:
        db.close()


def get_conversation_messages(conversation_id: int) -> Optional[List[Message]]:
    """
    Retrieve all message records associated with a given conversation ID.

    Args:
        conversation_id (int): Primary key ID of target conversation.

    Returns:
        Optional[List[Message]]: List of Message ORM instances or None if conversation doesn't exist.
    """
    db = SessionLocal()
    try:
        statement = select(Conversation).where(
            Conversation.id == conversation_id
        )
        conversation = db.execute(statement).scalar_one_or_none()

        if conversation:
            return conversation.messages
        else:
            return None
    finally:
        db.close()


def add_message_to_conversation(
    conversation_id: int,
    role: str,
    content: str
) -> Optional[Message]:
    """
    Append a new chat message to an existing conversation thread.

    Args:
        conversation_id (int): Foreign key ID of parent conversation.
        role (str): Sender role ("user" or "assistant").
        content (str): Plain text body of the message.

    Returns:
        Optional[Message]: Created Message ORM instance, or None if target conversation does not exist.
    """
    db = SessionLocal()

    try:
        conversation = db.get(Conversation, conversation_id)

        if conversation is None:
            return None

        message = Message(
            role=role,
            content=content
        )

        conversation.messages.append(message)

        db.commit()
        db.refresh(message)

        return message

    finally:
        db.close()


def convert_messages_to_langchain_format(messages) -> List[BaseMessage]:
    """
    Transform ORM Message database records into LangChain message format (HumanMessage / AIMessage).

    Args:
        messages (list[Message] | int): List of Message ORM objects or conversation ID int.

    Returns:
        List[BaseMessage]: Ordered list of LangChain HumanMessage and AIMessage instances ready for LLM consumption.
    """
    if isinstance(messages, int):
        messages = get_conversation_messages(messages) or []

    langchain_messages = []
    for message in messages:
        if message.role == "user":
            langchain_messages.append(HumanMessage(content=message.content))
        elif message.role == "assistant":
            langchain_messages.append(AIMessage(content=message.content))
    return langchain_messages
