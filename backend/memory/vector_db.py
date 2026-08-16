import chromadb

client = None
collection = None


def init_vector_db():
    global client, collection

    print("[VECTOR_DB] Initializing ChromaDB persistent client at './data/chroma'...")
    client = chromadb.PersistentClient(
        path="./data/chroma"
    )

    print("[VECTOR_DB] Getting or creating collection 'memories'...")
    collection = client.get_or_create_collection(
        name="memories"
    )
    print(f"[VECTOR_DB] Vector DB initialized successfully. Total items in collection: {collection.count()}")


def get_client():
    global client
    if client is None:
        print("[VECTOR_DB] Client is None. Lazily initializing vector database...")
        init_vector_db()
    return client


def get_collection():
    global collection
    if collection is None:
        print("[VECTOR_DB] Collection is None. Lazily initializing vector database...")
        init_vector_db()
    return collection
