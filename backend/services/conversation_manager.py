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
from sqlalchemy import select

from backend.memory.sqlite_db import SessionLocal
from backend.memory.models import Conversation, Message
from langchain_core.messages import HumanMessage, AIMessage

def create_conversation(title: str) -> Conversation:
    """
    Create a new conversation session record in SQLite.

    Args:
        title (str): Display title of the conversation.

    Returns:
        Conversation: Persistent SQLAlchemy Conversation ORM instance with populated ID and timestamps.
    """
    print(f"[CONVERSATION_MANAGER] Creating new conversation with title: '{title}'")
    db = SessionLocal()
    try:
        conversation = Conversation(title=title)
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        print(f"[CONVERSATION_MANAGER] Created conversation ID {conversation.id} ('{conversation.title}')")
        return conversation
    finally:
        db.close()


def get_all_conversations() -> List[Conversation]:
    """
    Retrieve all conversation records stored in the database.

    Returns:
        List[Conversation]: List of all Conversation ORM objects.
    """
    print("[CONVERSATION_MANAGER] Fetching all conversations...")
    db = SessionLocal()
    try:
        statement = select(Conversation)
        conversations = list(db.execute(statement).scalars().all())
        print(f"[CONVERSATION_MANAGER] Retrieved {len(conversations)} conversations.")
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
    print(f"[CONVERSATION_MANAGER] Fetching conversation ID {conversation_id}...")
    db = SessionLocal()
    try:
        statement = select(Conversation).where(
            Conversation.id == conversation_id
        )
        conversation = db.execute(statement).scalar_one_or_none()
        if conversation:
            print(f"[CONVERSATION_MANAGER] Found conversation ID {conversation_id} ('{conversation.title}')")
        else:
            print(f"[CONVERSATION_MANAGER_WARNING] Conversation ID {conversation_id} not found.")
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
    print(f"[CONVERSATION_MANAGER] Deleting conversation ID {conversation_id}...")
    db = SessionLocal()
    try:
        statement = select(Conversation).where(
            Conversation.id == conversation_id
        )
        conversation = db.execute(statement).scalar_one_or_none()

        if conversation:
            db.delete(conversation)
            db.commit()
            print(f"[CONVERSATION_MANAGER] Successfully deleted conversation ID {conversation_id}")
            return True
        else:
            print(f"[CONVERSATION_MANAGER_WARNING] Failed to delete: conversation ID {conversation_id} not found.")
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
    print(f"[CONVERSATION_MANAGER] Renaming conversation ID {conversation_id} to '{new_title}'...")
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
            print(f"[CONVERSATION_MANAGER] Successfully renamed conversation ID {conversation_id}")
            return conversation
        else:
            print(f"[CONVERSATION_MANAGER_WARNING] Failed to rename: conversation ID {conversation_id} not found.")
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
    print(f"[CONVERSATION_MANAGER] Fetching messages for conversation ID {conversation_id}...")
    db = SessionLocal()
    try:
        statement = select(Conversation).where(
            Conversation.id == conversation_id
        )
        conversation = db.execute(statement).scalar_one_or_none()

        if conversation:
            messages = list(conversation.messages)
            print(f"[CONVERSATION_MANAGER] Retrieved {len(messages)} messages for conversation ID {conversation_id}")
            return messages
        else:
            print(f"[CONVERSATION_MANAGER_WARNING] Conversation ID {conversation_id} not found when fetching messages.")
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
    print(f"[CONVERSATION_MANAGER] Adding message (role='{role}') to conversation ID {conversation_id}...")
    db = SessionLocal()

    try:
        conversation = db.get(Conversation, conversation_id)

        if conversation is None:
            print(f"[CONVERSATION_MANAGER_ERROR] Cannot add message: conversation ID {conversation_id} does not exist.")
            return None

        message = Message(
            role=role,
            content=content
        )

        conversation.messages.append(message)

        db.commit()
        db.refresh(message)

        print(f"[CONVERSATION_MANAGER] Added message ID {message.id} to conversation ID {conversation_id}")
        return message

    finally:
        db.close()


def get_recent_messages(conversation_id: int, limit: int = 5) -> List[Message]:
    """
    Retrieve the most recently added messages for a specific conversation, ordered by creation timestamp.

    Args:
        conversation_id (int): The ID of the conversation to fetch messages from.
        limit (int): Maximum number of messages to return (default is 5).

    Returns:
        List[Message]: List of recent Message ORM instances.
    """
    print(f"[CONVERSATION_MANAGER] Fetching {limit} most recent messages for conversation ID {conversation_id}...")
    db = SessionLocal()
    try:
        statement = select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at.desc()).limit(limit)
        recent_messages = list(db.execute(statement).scalars().all())
        recent_messages.reverse()
        print(f"[CONVERSATION_MANAGER] Retrieved {len(recent_messages)} recent messages.")
        return recent_messages
    finally:
        db.close()

def convert_messages_to_langchain_format(messages: List[Message]) -> List:
    """
    Convert a list of Message ORM instances into LangChain message format.

    Args:
        messages (List[Message]): List of Message ORM objects to convert.

    Returns:
        List: List of LangChain message objects (HumanMessage or AIMessage).
    """
    langchain_messages = []
    for msg in messages:
        if msg.role == "user":
            langchain_messages.append(HumanMessage(content=msg.content))
        elif msg.role == "assistant":
            langchain_messages.append(AIMessage(content=msg.content))
        else:
            print(f"[CONVERSATION_MANAGER_WARNING] Unknown role '{msg.role}' for message ID {msg.id}. Skipping conversion.")
    return langchain_messages

