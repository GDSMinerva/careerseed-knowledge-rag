def retrieve_mcq_rules(query_embedding: list[float], collection, n_results: int = 10):
    """Retrieve closest MCQ quality rules from ChromaDB."""
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )
    if not results["documents"] or not results["documents"][0]:
        return []
    return results["documents"][0]
