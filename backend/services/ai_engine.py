"""
backend/services/ai_engine.py - LangChain LLM Orchestration & Model Fallback Service

This service module handles LLM client initialization and generation pipeline using LangChain standard interfaces.
It implements a primary Cloud LLM provider (Google Gemini Flash) with an automatic fallback to a Local LLM provider
(Ollama running Llama 3.2 3B) when network issues or API quota limits occur.

Design Decision:
    - LangChain's unified `init_chat_model` interface decouples model setup from downstream business logic.
    - Cloud-first strategy provides high-speed, high-intelligence responses, while Local Ollama fallback guarantees
      offline resilience and privacy-focused local availability.
    - Streaming (`.stream()`) is consumed locally and concatenated into a complete JSON string for payload validation.
"""

from langchain.chat_models.base import init_chat_model
from langchain_core.messages import SystemMessage

from backend.core.config import (
    API_KEY,
    CLOUD_MODEL_NAME,
    CLOUD_MODEL_PROVIDER,
    LOCAL_MODEL_NAME,
    LOCAL_MODEL_PROVIDER,
    SYSTEM_PROMPT,
)

# --- Primary Cloud Model Setup (Google Gemini) ---
cloud_model = init_chat_model(
    model=CLOUD_MODEL_NAME,
    model_provider=CLOUD_MODEL_PROVIDER,
    api_key=API_KEY,
)

# --- Secondary Local Model Setup (Ollama Llama 3.2) ---
local_model = init_chat_model(
    model=LOCAL_MODEL_NAME,
    model_provider=LOCAL_MODEL_PROVIDER,
)


def construct_messages(history: list) -> list:
    """
    Prepend the system prompt (which enforces JSON structure and memory extraction) to the conversation history.

    Args:
        history (list): List of LangChain message objects (HumanMessage, AIMessage).

    Returns:
        list: Combined list starting with SystemMessage followed by conversation history.
    """
    return [
        SystemMessage(content=SYSTEM_PROMPT),
        *history,
    ]


def generate_response(history: list) -> str:
    """
    Generate an AI response from conversation history with automatic Cloud-to-Local fallback.

    Data Flow:
        1. Prepend SystemMessage to user/assistant message history.
        2. Attempt streaming completion via Google Gemini (cloud_model).
        3. If cloud execution raises an Exception, log failure and failover to Ollama (local_model).
        4. Accumulate streaming content chunks into a single response string and return.

    Args:
        history (list): List of formatted LangChain message objects.

    Returns:
        str: Accumulated raw output string from the LLM (expected to be valid JSON matching AIResponse schema).
    """
    messages = construct_messages(history)

    # Attempt execution with primary cloud LLM, failing over to local LLM on error
    try:
        stream = cloud_model.stream(messages)
    except Exception as e:
        print(f"Cloud model failed: {e}")
        print("Switching to local model...")
        stream = local_model.stream(messages)

    response = ""

    # Stream chunks from model, print to server console, and aggregate complete string
    for chunk in stream:
        if chunk.content:
            print(chunk.content, end="", flush=True)
            response += chunk.content

    return response
