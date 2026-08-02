"""
backend/api/chat.py - Chat API Router

This module defines API endpoints for processing chat messages within active conversation sessions.
It handles user input persistence, historical message retrieval, LLM response generation,
structured JSON response validation, and storing assistant replies.

Data Flow:
    1. Client POST /chat/ with ChatRequest payload (conversation_id, message).
    2. Persist user message to SQLite via conversation_manager.
    3. Retrieve conversation history and convert into LangChain HumanMessage/AIMessage objects.
    4. Call AI engine (ai_engine.generate_response) to invoke LLM with system prompt + history.
    5. Parse and validate LLM output against Pydantic AIResponse schema.
    6. Persist assistant reply to SQLite.
    7. Return validated AIResponse (response string and extracted memories list) to client.
"""

from fastapi import APIRouter
from pydantic import ValidationError

from backend.core.structure import AIResponse, ChatRequest
from backend.services.ai_engine import generate_response
from backend.services.conversation_manager import (
    add_message_to_conversation,
    convert_messages_to_langchain_format,
    get_conversation_messages,
)

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/")
def get_chat_reply(chat_request: ChatRequest):
    """
    Process an incoming chat message and return the AI assistant's response.

    Args:
        chat_request (ChatRequest): Incoming payload containing conversation_id and user message string.

    Returns:
        AIResponse | dict: Validated response containing assistant reply and optional extracted memories,
                           or error message dict if JSON validation fails.

    Design Decision:
        Messages are persisted immediately upon receipt and completion to guarantee conversational state consistency
        in SQLite even if model execution or JSON parsing encounters an unexpected failure.
    """
    # Step 1: Persist the user's incoming message to the database
    add_message_to_conversation(
        conversation_id=chat_request.conversation_id,
        role="user",
        content=chat_request.message
    )

    # Step 2: Fetch updated conversation history and convert to LangChain message format
    raw_messages = get_conversation_messages(chat_request.conversation_id) or []
    messages = convert_messages_to_langchain_format(raw_messages)

    # Step 3: Invoke the AI service engine (handles cloud LLM with local fallback)
    response_content = generate_response(messages)

    # Step 4: Validate that the raw LLM output adheres to the required JSON structure
    try:
        response = AIResponse.model_validate_json(response_content)
    except ValidationError:
        # Fallback handling when LLM produces malformed or non-JSON output
        return {
            "error": "LLM returned invalid response."
        }

    # Step 5: Save the assistant's clean reply text into the conversation history
    add_message_to_conversation(
        conversation_id=chat_request.conversation_id,
        role="assistant",
        content=response.response
    )

    # Step 6: Return structured response (containing response and extracted memory array) to client
    return response