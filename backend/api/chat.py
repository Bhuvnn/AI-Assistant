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

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from backend.core.config import TOP_K
from backend.core.structure import ChatRequest
from backend.services.ai_engine import generate_response,ai_decision
from backend.services.conversation_manager import (
    add_message_to_conversation,
    get_conversation,
)
from backend.services.conversation_manager import get_recent_messages, convert_messages_to_langchain_format

from backend.services.memory_manager import add_memory, memory_exists, search_memory

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/")
def get_chat_reply(chat_request: ChatRequest):
    """
    Process an incoming chat message and return the AI assistant's response.

    Args:
        chat_request (ChatRequest): Incoming payload containing conversation_id and user message string.

    Returns:
        AIResponse: Validated response containing assistant reply and optional extracted memories.
    """
    print(f"\n[CHAT_API] Received POST /chat/ request for conversation ID {chat_request.conversation_id}: '{chat_request.message}'")

    # Step 0: Verify target conversation exists in database
    conversation = get_conversation(chat_request.conversation_id)
    if not conversation:
        print(f"[CHAT_API_ERROR] Conversation ID {chat_request.conversation_id} does not exist.")
        raise HTTPException(status_code=404, detail=f"Conversation ID {chat_request.conversation_id} not found.")

    # Step 1: Persist the user's incoming message to SQLite
    print("[CHAT_API] Step 1: Persisting user message to database...")
    add_message_to_conversation(
        conversation_id=chat_request.conversation_id,
        role="user",
        content=chat_request.message
    )


    print(f"[CHAT_API] Retrieved top {TOP_K} recent messages items from conversation ID {chat_request.conversation_id}")
    recent_messages = get_recent_messages(
        conversation_id=chat_request.conversation_id,
        limit=TOP_K
    )
    langchain_messages = convert_messages_to_langchain_format(recent_messages)

        # Step 2: Retrieve relevant memories from vector database
    decision_statement=ai_decision(chat_request.message,langchain_messages)

    if decision_statement=="DIRECT":
        print("[CHAT_API] Step 2: Skipping memory retrieval based on AI decision.")
        memories = ""
    else:
        print("[CHAT_API] Step 2: Retrieving relevant memories from vector database...")
        memories = search_memory(
            conversation_id=chat_request.conversation_id,
            query=chat_request.message,
            top_k=TOP_K
        )

    # Step 3: Invoke the AI service engine (handles cloud LLM with local fallback)
    print("[CHAT_API] Step 3: Invoking AI Engine to generate response...")
    response_content = generate_response(chat_request, memories, langchain_messages)
    
    print(f"[CHAT_API] Step 4: Processing LLM response object: {response_content}")
    
    # Step 4: Store any newly extracted memories into vector DB
    if response_content.memory:
        print(f"[CHAT_API] Found {len(response_content.memory)} new memory item(s) to store.")
        for memory in response_content.memory:
            if memory_exists(
                conversation_id=chat_request.conversation_id,
                memory_content=memory
            ):
                print(
                    "[MEMORY_MANAGER] Duplicate memory detected. Skipping."
                )
                continue

            add_memory(
                conversation_id=chat_request.conversation_id,
                memory_content=memory
            )
    else:
        print("[CHAT_API] No new memories extracted in this turn.")

    # Step 5: Save the assistant's clean reply text into SQLite conversation history
    print("[CHAT_API] Step 5: Persisting assistant reply to database...")
    add_message_to_conversation(
        conversation_id=chat_request.conversation_id,
        role="assistant",
        content=response_content.response
    )

    # Step 6: Return structured response to client
    print("[CHAT_API] Step 6: Successfully completed chat turn. Returning response.\n")
    return response_content