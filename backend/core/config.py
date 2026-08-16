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
# --- Persistence Layer Configuration ---
# SQLite database file path used by SQLAlchemy
DB_URL = "sqlite:///memory.db"
TOP_K = 5  # Number of top relevant memories to retrieve for context