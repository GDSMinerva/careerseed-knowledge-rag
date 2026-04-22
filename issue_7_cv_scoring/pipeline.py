from .benchmark_retriever import retrieve_benchmarks

def process_cv_scoring(target_job_title: str, experience_level: str, model, collection) -> str:
    # Set fallback default query if inputs are missing
    query_str = getattr(target_job_title, "strip", lambda: "")() or "Software Engineer"
    exp = getattr(experience_level, "strip", lambda: "")() or "mid-level"
    
    # Step 1: Build robust query combining target role and exp level
    combined_query = f"{query_str} role at {exp} experience level"
    
    # Step 2: Embed
    embedding = model.encode([combined_query]).tolist()[0]
    
    # Step 3: Retrieve
    docs = retrieve_benchmarks(embedding, collection, n_results=6)
    
    # Step 4: Format output for LLM system prompt context
    if not docs:
        return ""
    
    return "\n".join(f"- {doc}" for doc in docs)
