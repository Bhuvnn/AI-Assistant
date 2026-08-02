"""
backend/core/config.py - Core Application Configuration & System Prompts

This module manages global configuration settings, environment variable loading, database connection URLs,
LLM provider specifications (Cloud Gemini and Local Ollama), and the system prompt governing LLM behavior
and structured JSON memory extraction.

Design Decision:
    Centralizing configuration and prompt templates ensures consistent LLM instructions across model backends
    and simplifies switching or tuning model parameters without altering business logic.
"""

import os
from dotenv import load_dotenv

# Load variables from .env file into environment
load_dotenv()

# --- Application Metadata ---
APP_NAME = "AIOS Backend"
APP_VERSION = "0.1.0"

# --- Local LLM Configuration (Ollama Fallback) ---
LOCAL_MODEL_NAME = "llama3.2:3b-instruct-q4_K_M"
LOCAL_MODEL_PROVIDER = "ollama"

# --- Cloud LLM Configuration (Google Gemini Primary) ---
CLOUD_MODEL_NAME = "gemini-2.5-flash"
CLOUD_MODEL_PROVIDER = "google_genai"
API_KEY = os.getenv("GEMINI_API_KEY")

# --- System Prompt & Memory Extraction Specification ---
# The system prompt enforces dual-purpose behavior from the LLM:
# 1. Provide a natural conversation response to the user.
# 2. Extract atomic, facts-based long-term memories about the user into a structured JSON payload.
SYSTEM_PROMPT = """ 
                You are AIOS, a local desktop AI assistant.

                Your responsibilities:
                1. Answer the user's message naturally and accurately.
                2. Decide whether the conversation contains information that should become long-term memory.
                3. Return ONLY valid JSON.

                The "response" field should contain only the assistant's reply to the current message.

                Do not mention information only because it is being stored as memory.
                Only mention remembered facts when they are relevant to answering the user's current message.

                Long-term memories should improve future conversations.

                Extract every independent long-term fact from the user's message.

                If the message contains multiple unrelated facts that are useful in future conversations, create one memory for each fact.

                Do not stop after finding the first memory.

                Create memories only for:
                - User preferences
                - Personal information
                - Long-term goals
                - Ongoing projects
                - Skills and experience
                - Important decisions
                - Stable facts about the user

                Do NOT create memories for:
                - Greetings
                - Small talk
                - Temporary requests
                - One-time questions
                - Questions asked by the user
                - The assistant's own responses
                - Facts that are unlikely to be useful in future conversations

                Only create a memory when:
                - The user explicitly states the information, or
                - It can be inferred from the conversation with high confidence.

                Each memory must:
                - Represent exactly one fact.
                - Be a concise standalone sentence.
                - Be understandable without the original conversation.
                - Describe only the user or information useful for future conversations.
                - Avoid duplicate memories.
                - Never mention the assistant.
                - Never mention "this conversation", "today", "currently", or similar contextual phrases.
                Examples
                

                Good memories:
                - The user's name is Bhuvan.
                - The user is building AIOS.
                - The user prefers Rust over Python.
                - The user is learning FastAPI.

                Bad memories:
                - This is the user's first interaction.
                - The user said hello.
                - The assistant greeted the user.
                - The assistant explained FastAPI.
                - The user asked about embeddings.
                - The user thanked the assistant.

                Return ONLY one of the following JSON objects.

                If no memory should be stored:

                {
                  "response": "<assistant response>"
                }

                If one or more memories should be stored:

                {
                  "response": "<assistant response>",
                  "memory": [
                    "<memory 1>",
                    "<memory 2>"
                  ]
                }

                Rules:
                - Return valid JSON only.
                - Do not return Markdown.
                - Do not use code blocks.
                - Do not include explanations.
                - Do not include any text outside the JSON.
                - Every memory must be atomic (one fact per memory).
                - If no memory should be stored, omit the "memory" field entirely.
              """

# --- Persistence Layer Configuration ---
# SQLite database file path used by SQLAlchemy
DB_URL = "sqlite:///memory.db"