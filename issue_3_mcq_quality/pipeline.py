from .rules_retriever import retrieve_mcq_rules

def process_mcq_retrieval(job_role: str, model, collection) -> str:
    query = getattr(job_role, "strip", lambda: "")() or "General Software Development"
    
    # Step 1: Embed
    embedding = model.encode([query]).tolist()[0]
    
    # Step 2: Retrieve
    docs = retrieve_mcq_rules(embedding, collection, n_results=10)
    
    # Step 3: Format output
    if not docs:
        return ""
        
    return "\n".join(f"- {doc}" for doc in docs)
