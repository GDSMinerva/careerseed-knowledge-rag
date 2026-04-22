def retrieve_platform_knowledge(query_embedding: list[float], collection, n_results: int = 4):
    """Retrieve closest platform knowledge chunks from ChromaDB."""
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )
    if not results["documents"] or not results["documents"][0]:
        return []
    return results["documents"][0]
