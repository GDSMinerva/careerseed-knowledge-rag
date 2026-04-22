def retrieve_benchmarks(query_embedding: list[float], collection, n_results: int = 6):
    """Retrieve closest CV scoring benchmarks from ChromaDB."""
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )
    if not results["documents"] or not results["documents"][0]:
        return []
    return results["documents"][0]
