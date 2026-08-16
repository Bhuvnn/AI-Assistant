from sentence_transformers import SentenceTransformer

print("[EMBEDDING_MODEL] Loading SentenceTransformer model 'BAAI/bge-small-en-v1.5'...")
embedding_model = SentenceTransformer(
    "BAAI/bge-small-en-v1.5"
)
print("[EMBEDDING_MODEL] SentenceTransformer model loaded successfully.")


def generate_embedding(text: str) -> list[float]:
    """
    Generate a dense vector embedding for the given text.

    Args:
        text: Input text to embed.

    Returns:
        List of floating point values representing the semantic embedding.
    """
    print(f"[EMBEDDING_MODEL] Generating embedding for text snippet (length {len(text)}): '{text[:50]}...'")
    embedding = embedding_model.encode(
        text,
        normalize_embeddings=True
    ).tolist()
    print(f"[EMBEDDING_MODEL] Generated embedding vector of dimension {len(embedding)}.")
    return embedding


# Alias for backward compatibility
get_embedding = generate_embedding