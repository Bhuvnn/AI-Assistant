"""
backend/services/ai_engine.py - LangChain LLM Orchestration & Model Fallback Service

This service module handles LLM client initialization and generation pipeline using LangChain standard interfaces.
It implements a primary Cloud LLM provider (Google Gemini Flash) with an automatic fallback to a Local LLM provider
(Ollama running Llama 3.2 3B) when network issues or API quota limits occur.
"""

from langchain.chat_models.base import init_chat_model
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from backend.core.structure import AIResponse, ChatRequest, MemoryDecision
from backend.core.config import (
    API_KEY,
    CLOUD_MODEL_NAME,
    CLOUD_MODEL_PROVIDER,
    LOCAL_MODEL_NAME,
    LOCAL_MODEL_PROVIDER,
)

from backend.core.prompts import SYSTEM_PROMPT,ROUTER_PROMPT

print(f"[AI_ENGINE] Initializing Cloud Model '{CLOUD_MODEL_NAME}' ({CLOUD_MODEL_PROVIDER})...")
cloud_model = init_chat_model(
    model=CLOUD_MODEL_NAME,
    model_provider=CLOUD_MODEL_PROVIDER,
    api_key=API_KEY,
)

print(f"[AI_ENGINE] Initializing Local Model '{LOCAL_MODEL_NAME}' ({LOCAL_MODEL_PROVIDER})...")
local_model = init_chat_model(
    model=LOCAL_MODEL_NAME,
    model_provider=LOCAL_MODEL_PROVIDER,
)

ai_response_parser = PydanticOutputParser(pydantic_object=AIResponse)
memory_decision_parser = PydanticOutputParser(pydantic_object=MemoryDecision)


def generate_response(message: ChatRequest, memories: str, recent_messages: list) -> AIResponse:
    """
    Generate an AI response from conversation history with automatic Cloud-to-Local fallback.

    Data Flow:
        1. Format prompt with system prompt, retrieved memories, and current user message.
        2. Attempt LCEL chain execution (prompt | cloud_model | parser).
        3. If cloud execution raises an Exception, log failure and failover to Ollama (local_model).
        4. Return validated AIResponse Pydantic object.

    Args:
        message (ChatRequest): The incoming chat request containing conversation_id and user message.
        memories (str): Concatenated memory text string retrieved from vector DB.
        recent_messages (list): List of recent messages in the conversation.

    Returns:
        AIResponse: The validated AI response object.
    """
    print(f"[AI_ENGINE] Preparing prompt template for user message: '{message.message}'")
    prompt = PromptTemplate.from_template(SYSTEM_PROMPT)

    # Correct LCEL Chain Order: prompt | model | parser
    # Input dict -> PromptTemplate -> Model -> Pydantic Output Parser -> AIResponse object
    try:
        print(f"[AI_ENGINE] Attempting LLM generation via primary Cloud Model ({CLOUD_MODEL_NAME})...")
        chain = prompt | cloud_model | ai_response_parser
        response = chain.invoke({"memories": memories, "user_message": message.message, "recent_messages": recent_messages})
        print(f"[AI_ENGINE] Cloud Model response successfully parsed: {response}")
        return response

    except Exception as e:
        print(f"[AI_ENGINE_WARNING] Primary Cloud Model failed: {e}")
        print(f"[AI_ENGINE] Failing over to Local Model ({LOCAL_MODEL_NAME})...")
        try:
            chain = prompt | local_model | ai_response_parser
            response = chain.invoke({"memories": memories, "user_message": message.message, "recent_messages": recent_messages})
            print(f"[AI_ENGINE] Local Model response successfully parsed: {response}")
            return response
        except Exception as local_e:
            print(f"[AI_ENGINE_ERROR] Both Cloud and Local models failed! Error: {local_e}")
            raise local_e

def ai_decision(message:str, recent_messages: list):
    """
    Determine whether to use the Cloud or Local LLM based on the content of the user message.

    Args:
        message (ChatRequest): The incoming chat request containing conversation_id and user message.
        recent_messages (list): List of recent messages in the conversation.

    Returns:
        str: Decision string indicating which model to use ("cloud" or "local").
    """
    print(f"[AI_ENGINE] Evaluating decision for user message: '{message}'")
    prompt = PromptTemplate.from_template(ROUTER_PROMPT)

    try:
        print(f"[AI_ENGINE] Attempting decision routing via primary Cloud Model ({CLOUD_MODEL_NAME})...")
        chain = prompt | cloud_model | memory_decision_parser
        decision_response = chain.invoke({"user_message": message, "recent_messages": recent_messages, "format_instructions": memory_decision_parser.get_format_instructions()})
        print(f"[AI_ENGINE] Cloud Model decision response: {decision_response}")
        return decision_response.decision

    except Exception as e:
        print(f"[AI_ENGINE_WARNING] Primary Cloud Model failed for decision routing: {e}")
        print(f"[AI_ENGINE] Failing over to Local Model ({LOCAL_MODEL_NAME}) for decision routing...")
        try:
            chain = prompt | local_model | memory_decision_parser
            decision_response = chain.invoke({"user_message": message, "recent_messages": recent_messages, "format_instructions": memory_decision_parser.get_format_instructions()})
            print(f"[AI_ENGINE] Local Model decision response: {decision_response}")
            return decision_response.decision
        except Exception as local_e:
            print(f"[AI_ENGINE_ERROR] Both Cloud and Local models failed for decision routing! Error: {local_e}")
            raise local_e