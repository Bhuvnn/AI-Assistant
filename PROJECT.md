# PROJECT.md - AI Operating System (AIOS) Backend Architecture & Flow

This document provides a comprehensive technical overview of the **AI-Assistant (AIOS)** codebase. It is designed to allow developers and AI assistants to quickly understand the project's architecture, data flows, persistence layer, LLM integration strategy, and development roadmap without reviewing the entire codebase.

---

## 1. Project Overview

**AIOS (AI Operating System)** is a local-first desktop AI assistant backend engineered for privacy, resiliency, and continuous conversational intelligence. 

### High-Level Goals:
* **Dual-Model Resiliency**: Execute model completions via a primary cloud provider ([Google Gemini 2.5 Flash](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/core/config.py#L10)) with immediate, automatic fallback to a local LLM ([Ollama Llama 3.2 3B](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/core/config.py#L7)) if offline or API limits are met.
* **Structured Memory Extraction**: Extract atomic, facts-based user preferences and long-term knowledge directly from conversations in structured JSON format without breaking conversational flow.
* **Persistent Session Management**: Store full conversation history and message timelines locally using SQLite and SQLAlchemy.
* **Decoupled Architecture**: Maintain clear boundaries between REST API routers, conversation management services, storage layers, and LLM inference engines.

---

## 2. Current Architecture

The application is structured into decoupled functional modules, each holding specific architectural responsibilities:

```
                  +-----------------------------------+
                  |           Client / UI             |
                  +-----------------------------------+
                                    |
                                    v
+-----------------------------------------------------------------------+
|                              FastAPI Router                           |
|  - [routes.py](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/api/routes.py) (Health Check)                     |
|  - [conversations.py](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/api/conversations.py) (Session CRUD)             |
|  - [chat.py](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/api/chat.py) (Message dispatch & JSON validation)   |
+-----------------------------------------------------------------------+
            |                                       |
            v                                       v
+-----------------------+               +-------------------------------+
|  Conversation Service |               |           LLM Engine          |
|  ([conversation_manager.py](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/services/conversation_manager.py)) |               |  ([ai_engine.py](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/services/ai_engine.py))                 |
+-----------------------+               |  - System Prompt Assembly     |
            |                           |  - Primary: Gemini Flash      |
            v                           |  - Fallback: Ollama Llama 3.2 |
+-----------------------+               +-------------------------------+
|    Database Layer     |                               |
|  - [database.py](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/memory/database.py)        |                               |
|  - [models.py](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/memory/models.py)          | <------------------------------+
|  - SQLite (memory.db) |                (Formatted LangChain Messages)
+-----------------------+
```

### Core Module Breakdown:

* **API Layer ([backend/api](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/api))**:
  Exposes HTTP REST endpoints via FastAPI. Validates inbound payloads using Pydantic request models and routes requests to underlying service modules.
* **Services Layer ([backend/services](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/services))**:
  Contains core domain logic. `conversation_manager.py` manages conversation state and database access; `ai_engine.py` orchestrates prompt formatting, model stream generation, and fallback policies.
* **Database Layer ([backend/memory](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/memory))**:
  Handles ORM model definitions (`Conversation`, `Message`) and SQLite database connection factories via SQLAlchemy.
* **Core Configuration & Schemas ([backend/core](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/core))**:
  Centralizes environment parameters, model configuration constants, system prompt instructions, and Pydantic schemas (`AIResponse`, `ChatRequest`, etc.).
* **Memory System ([backend/memory/manager.py](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/memory/manager.py) & [prompts.py](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/memory/prompts.py))**:
  Placeholder infrastructure reserved for future vector database indexing and RAG retrieval pipelines.

---

## 3. Folder Structure

```
AI-Assistant/
├── main.py                     # Entry point: Instantiates FastAPI app, initializes DB, mounts routers
├── test.py                     # Benchmark script for isolated Ollama streaming verification
├── pyproject.toml              # Project dependencies and environment metadata
├── backend/
│   ├── api/                    # REST HTTP API layer
│   │   ├── routes.py           # Health check root router
│   │   ├── conversations.py    # CRUD endpoints for session thread management
│   │   └── chat.py             # Endpoint handling user messages and AI completion
│   ├── core/                   # Shared configurations and data validation schemas
│   │   ├── config.py           # Model settings, system prompt, DB URL, env vars
│   │   └── structure.py        # Pydantic models (AIResponse, ChatRequest, etc.)
│   ├── memory/                 # Database models and storage abstractions
│   │   ├── database.py         # SQLAlchemy engine setup and session generator
│   │   ├── models.py           # Database tables (Conversation, Message)
│   │   ├── manager.py          # [Placeholder] Vector memory manager module
│   │   └── prompts.py          # [Placeholder] Specialized memory prompt templates
│   └── services/               # Core business services
│       ├── ai_engine.py        # Model initialization, streaming, and cloud-to-local fallback
│       └── conversation_manager.py # DB CRUD operations & LangChain model format converters
├── desktop/                    # [Placeholder] Desktop frontend client application directory
├── frontend/                   # [Placeholder] Web frontend client application directory
└── docs/                       # Project documentation directory
```

---

## 4. Request Flow

The following sequence details what happens from receiving an incoming HTTP request at `POST /chat/` until returning a JSON response to the client:

```
[Client]
   │
   │ 1. POST /chat/ {conversation_id: 1, message: "Hi, I prefer Rust over Python"}
   ▼
[FastAPI Router: backend/api/chat.py]
   │
   │ 2. Persist user message: add_message_to_conversation(id, role="user", content)
   ▼
[Conversation Service: backend/services/conversation_manager.py]
   │
   │ 3. Execute INSERT into 'messages' table via SQLite
   ▼
[SQLite DB: memory.db]
   │
   │ 4. Query all historical messages for conversation_id
   ▼
[Conversation Service: backend/services/conversation_manager.py]
   │
   │ 5. Transform ORM Message objects -> LangChain HumanMessage/AIMessage list
   ▼
[LLM Engine: backend/services/ai_engine.py]
   │
   │ 6. Prepend SystemMessage(SYSTEM_PROMPT) to message history
   │ 7. Attempt stream = cloud_model.stream(messages) [Google Gemini]
   │    └─► (If Exception occurs) ──► Failover to local_model.stream(messages) [Ollama]
   │ 8. Aggregate streamed content chunks into raw JSON string
   ▼
[FastAPI Router: backend/api/chat.py]
   │
   │ 9. Parse JSON string via AIResponse.model_validate_json(raw_json)
   │ 10. Persist assistant reply: add_message_to_conversation(id, role="assistant", response.response)
   ▼
[SQLite DB: memory.db]
   │
   │ 11. Return JSON payload to Client:
   │     {
   │       "response": "Hello! I have noted your preference for Rust.",
   │       "memory": ["The user prefers Rust over Python."]
   │     }
   ▼
[Client]
```

---

## 5. Database Schema

The persistence layer uses a local SQLite database (`memory.db`) managed via SQLAlchemy ORM.

### Table: `conversations`
Stores high-level metadata for distinct conversation threads.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key, Auto-Increment | Unique identifier for the conversation session |
| `title` | String(255) | Non-Nullable | User-assigned or generated session title |
| `created_at` | DateTime | Default: `now(UTC)` | Timestamp when the conversation was created |
| `updated_at` | DateTime | Default: `now(UTC)`, OnUpdate: `now(UTC)` | Timestamp of last session modification |

### Table: `messages`
Stores individual turn-by-turn chat messages within a conversation.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key, Auto-Increment | Unique identifier for the message |
| `conversation_id` | Integer | Foreign Key (`conversations.id`) | Foreign key linking to parent conversation |
| `role` | String(20) | Non-Nullable | Sender role: `"user"` or `"assistant"` |
| `content` | Text | Non-Nullable | Raw text message content |
| `created_at` | DateTime | Default: `now(UTC)` | Timestamp when the message was recorded |

### Relationships:
* **One-to-Many (`conversations` -> `messages`)**: A single conversation contains multiple messages.
* **Cascade Deletion**: Configured with `cascade="all, delete-orphan"`. Deleting a conversation record automatically purges all corresponding message rows from the `messages` table.

---

## 6. LLM Flow

The LLM pipeline converts stored chat history into structured assistant outputs through the following stages:

1. **System Prompt Construction**:
   The engine prepends a strict system instruction ([SYSTEM_PROMPT](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/core/config.py#L15)) defining the assistant's persona, strict rules for long-term fact extraction (identifying preferences, personal info, long-term goals), and formatting constraints (mandatory valid JSON output).

2. **Conversation Loading & Formatting**:
   Database `Message` objects are retrieved for the given `conversation_id` and converted into domain-specific LangChain message objects (`HumanMessage` for user input, `AIMessage` for assistant replies).

3. **Response Generation & Resilience**:
   * **Primary Attempt**: Messages are streamed from Google Gemini 2.5 Flash via `langchain-google-genai`.
   * **Automatic Fallback**: If an exception occurs (network disconnect, API rate limits, invalid API key), the engine catches the error, logs a failover warning, and immediately re-streams using local Ollama (`llama3.2:3b-instruct-q4_K_M`).
   * **Stream Concatenation**: Streamed content tokens are flushed to the server console for live monitoring and accumulated into a full string response.

4. **Response Parsing & Validation**:
   The resulting string is validated against the [AIResponse](file:///c:/Users/bhuva/OneDrive/Desktop/Projects/AI-Assistant/backend/core/structure.py#L4) Pydantic schema:
   ```json
   {
     "response": "Assistant's reply text",
     "memory": ["Fact 1", "Fact 2"]  // Optional list of extracted facts
   }
   ```
   If validation fails due to malformed LLM output, an error structure is returned without corrupting application state.

---

## 7. Memory System

### Implemented Features (Current):
* **In-Context Memory Extraction**: The system prompt instructs the LLM to inspect every user turn and extract atomic, context-independent long-term facts (e.g., `"The user prefers Rust over Python."`).
* **Structured Output Parsing**: Extracted memory statements are delivered alongside the conversational response in the `AIResponse.memory` JSON array.

### Planned Features (Future):
* **Vector Store Persistence**: Store extracted atomic memory strings into a persistent vector database (e.g., ChromaDB, FAISS, or Qdrant).
* **Embedding Model Integration**: Generate dense vector embeddings for long-term user facts using a dedicated embedding model.
* **Semantic Memory Retrieval (RAG)**: Query the vector store before generating responses to dynamically inject relevant user facts into the prompt based on semantic similarity.

---

## 8. Design Decisions

* **Why SQLAlchemy ORM?**
  SQLAlchemy 2.0 provides explicit, type-safe database mapping with Python type annotations (`Mapped[T]`), guaranteeing database engine abstraction and simple schema migrations.
* **Why a Service Layer (`conversation_manager.py`, `ai_engine.py`)?**
  Separating database transactions and LLM orchestration from FastAPI router functions keeps endpoints thin and simplifies unit testing and future framework shifts.
* **Why Persistent Conversation History?**
  Persisting all user and assistant turns immediately in SQLite ensures context continuity across user sessions and prevents state loss during server restarts or network interruptions.
* **Why Decouple LLM Engine from Conversation Logic?**
  Isolating `ai_engine.py` allows swapping model providers (e.g., OpenAI, Anthropic, local vLLM) or adjusting model fallback logic without modifying conversation data structures or API routes.
* **Why Cloud Primary with Local Fallback?**
  Provides the high reasoning capability and speed of cloud-based Gemini Flash while retaining 100% operational uptime via local Ollama inference when internet access is unavailable.

---

## 9. Future Roadmap

1. **Vector Memory Storage**: Integrate ChromaDB / FAISS inside `backend/memory/manager.py` to persist long-term facts extracted from conversations.
2. **Dense Semantic Retrieval**: Implement semantic search querying to retrieve only context-relevant user facts instead of relying entirely on message window history.
3. **Tool Calling & Agentic Workflows**: Implement LangGraph or FastMCP agents enabling the AI assistant to perform system tasks, inspect desktop files, and execute automation scripts.
4. **Desktop UI Integration**: Connect the backend API service to a desktop interface located in the `desktop/` directory.
