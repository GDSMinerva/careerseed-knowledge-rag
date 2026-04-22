def retrieve_job_titles(query_embedding: list[float], collection, n_results: int = 5):
    """Retrieve closest canonical job titles from ChromaDB."""
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )
    if not results["documents"] or not results["documents"][0]:
        return [], []
    
    docs = results["documents"][0]
    distances = results["distances"][0] if "distances" in results else [0]*len(docs)
    return docs, distances
