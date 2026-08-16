import time
from backend.memory import vector_db
from backend.memory.embedding_model import generate_embedding


def add_memory(
    conversation_id: int,
    memory_content: str,
    metadata: dict | None = None
) -> None:
    """
    Add a structured memory to the vector store for long-term retrieval.

    Args:
        conversation_id (int): The ID of the conversation associated with this memory.
        memory_content (str): The textual content of the memory to be stored.
        metadata (dict | None): Optional metadata dictionary for additional context.

    Raises:
        ValueError: If the vector store client or collection is not initialized.
    """
    collection = vector_db.get_collection()
    client = vector_db.get_client()

    if client is None or collection is None:
        print("[MEMORY_MANAGER_ERROR] Vector store client or collection is not initialized!")
        raise ValueError("Vector store client or collection is not initialized.")

    print(f"[MEMORY_MANAGER] Adding memory for conversation {conversation_id}: '{memory_content}'")
    # Create a unique ID for the memory entry based on conversation ID and microsecond timestamp
    memory_id = f"{conversation_id}_{int(time.time() * 1000)}"
    embedding = generate_embedding(memory_content)

    # Prepare metadata with conversation context
    if metadata is None:
        metadata = {}
    metadata["conversation_id"] = conversation_id

    # Add the memory to the vector store collection
    collection.add(
        ids=[memory_id],
        embeddings=[embedding],
        documents=[memory_content],
        metadatas=[metadata]
    )
    print(f"[MEMORY_MANAGER] Successfully added memory ID '{memory_id}'. Current collection count: {collection.count()}")


def search_memory(
    query: str,
    conversation_id: int,
    top_k: int = 5
) -> str:
    """
    Search long-term memory for entries matching query and conversation_id.

    Args:
        query (str): The search query text.
        conversation_id (int): Target conversation identifier.
        top_k (int): Maximum number of memory results to return.

    Returns:
        str: Multi-line string of retrieved memory contents.
    """
    collection = vector_db.get_collection()
    client = vector_db.get_client()

    if client is None or collection is None:
        print("[MEMORY_MANAGER_ERROR] Vector store client or collection is not initialized!")
        raise ValueError(
            "Vector store client or collection is not initialized."
        )

    print(f"[MEMORY_MANAGER] Searching memories for conversation {conversation_id} with query: '{query}' (top_k={top_k})")
    
    if collection.count() == 0:
        print(f"[MEMORY_MANAGER] Collection is currently empty. Returning empty memory context.")
        return ""

    query_embedding = generate_embedding(query)

    try:
        results = collection.query(
            query_embeddings=[query_embedding],
            where={
                "conversation_id": conversation_id
            },
            n_results=top_k
        )
    except Exception as e:
        print(f"[MEMORY_MANAGER_WARNING] Error querying collection with metadata filter: {e}")
        return ""

    formatted_results = []
    if results and results.get("documents") and len(results["documents"]) > 0:
        for document, metadata, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            formatted_results.append(
                {
                    "memory": document,
                    "metadata": metadata,
                    "distance": distance,
                }
            )

    memory_context = "\n".join(
        memory["memory"]
        for memory in formatted_results
    )

    print(f"[MEMORY_MANAGER] Search found {len(formatted_results)} matching memories. Context snippet:\n'{memory_context}'")
    return memory_context

def memory_exists(
    conversation_id: int,
    memory_content: str,
    threshold: float = 0.15
) -> bool:
    """
    Check whether a semantically similar memory already exists
    for the given conversation.

    Args:
        conversation_id: Conversation to search within.
        memory_content: Newly extracted memory.
        threshold: Maximum distance considered a duplicate.

    Returns:
        True if a similar memory already exists, otherwise False.
    """

    collection = vector_db.get_collection()
    client = vector_db.get_client()

    if client is None or collection is None:
        raise ValueError(
            "Vector store client or collection is not initialized."
        )

    embedding = generate_embedding(memory_content)

    results = collection.query(
        query_embeddings=[embedding],
        where={
            "conversation_id": conversation_id
        },
        n_results=1
    )

    if not results["documents"][0]:
        return False

    distance = results["distances"][0][0]

    print(
        f"[MEMORY_MANAGER] Closest memory distance: {distance:.4f}"
    )

    return distance < threshold