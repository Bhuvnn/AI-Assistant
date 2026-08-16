"""
backend/api/conversations.py - Conversation Lifecycle API Endpoints

This module implements RESTful FastAPI endpoints for conversation lifecycle management.
It allows frontend clients to perform full CRUD operations on conversation threads and list stored messages.

Endpoints:
    POST /conversations/              - Create a new conversation session
    GET  /conversations/              - List all active conversation sessions
    GET  /conversations/{id}          - Retrieve details of a specific conversation session
    PUT  /conversations/{id}          - Rename an existing conversation session
    DELETE /conversations/{id}       - Delete a conversation session (cascades to all messages)
    GET  /conversations/{id}/messages - Fetch all stored messages for a given conversation
"""

from fastapi import APIRouter
from backend.core.structure import ConversationRequest
from backend.services.conversation_manager import (
    create_conversation,
    delete_conversation,
    get_all_conversations,
    get_conversation,
    get_conversation_messages,
    rename_conversation,
)

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.post("/")
def create_new_conversation(request: ConversationRequest):
    """
    Create a new conversation entry in the database.

    Args:
        request (ConversationRequest): JSON body containing the conversation title string.

    Returns:
        dict: Confirmation message, generated unique conversation_id, and title.
    """
    print(f"[CONVERSATIONS_API] POST /conversations/ title='{request.title}'")
    conversation = create_conversation(title=request.title)
    return {
        "message": "New conversation created.",
        "conversation_id": conversation.id,
        "title": conversation.title,
    }


@router.get("/")
def list_conversations():
    """
    Retrieve all stored conversation sessions from SQLite.

    Returns:
        dict: List of all conversation records.
    """
    print("[CONVERSATIONS_API] GET /conversations/")
    conversations = get_all_conversations()
    return {"conversations": conversations}


@router.get("/{conversation_id}")
def get_conversation_by_id(conversation_id: int):
    """
    Retrieve a specific conversation session by its ID.

    Args:
        conversation_id (int): Primary key ID of the conversation.

    Returns:
        dict: Conversation details dictionary or an error message if not found.
    """
    print(f"[CONVERSATIONS_API] GET /conversations/{conversation_id}")
    conversation = get_conversation(conversation_id)
    if conversation:
        return {"conversation": conversation}
    else:
        return {"error": "Conversation not found."}


@router.delete("/{conversation_id}")
def delete_conversation_by_id(conversation_id: int):
    """
    Delete a conversation session and all associated messages (cascade deletion).

    Args:
        conversation_id (int): Primary key ID of the conversation to remove.

    Returns:
        dict: Success message or error message if conversation ID does not exist.
    """
    print(f"[CONVERSATIONS_API] DELETE /conversations/{conversation_id}")
    success = delete_conversation(conversation_id)
    if success:
        return {"message": "Conversation deleted successfully."}
    else:
        return {"error": "Conversation not found."}


@router.put("/{conversation_id}")
def rename_conversation_by_id(conversation_id: int, request: ConversationRequest):
    """
    Update the display title of an existing conversation session.

    Args:
        conversation_id (int): Target conversation primary key ID.
        request (ConversationRequest): Payload containing the updated title string.

    Returns:
        dict: Success response with updated title or error message if not found.
    """
    print(f"[CONVERSATIONS_API] PUT /conversations/{conversation_id} new_title='{request.title}'")
    conversation = rename_conversation(conversation_id, request.title)
    if conversation:
        return {
            "message": "Conversation renamed successfully.",
            "conversation_id": conversation.id,
            "new title": conversation.title,
        }
    else:
        return {"error": "Conversation not found."}


@router.get("/{conversation_id}/messages")
def get_messages_in_conversation(conversation_id: int):
    """
    Retrieve all message records belonging to a specific conversation thread.

    Args:
        conversation_id (int): Target conversation ID.

    Returns:
        dict: List of message objects belonging to the conversation or error if session missing.
    """
    print(f"[CONVERSATIONS_API] GET /conversations/{conversation_id}/messages")
    messages = get_conversation_messages(conversation_id)
    if messages is not None:
        return {"messages": messages}
    else:
        return {"error": "Conversation not found."}

