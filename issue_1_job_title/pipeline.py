from .normalizer import normalize_query
from .retriever import retrieve_job_titles

import hashlib

cache = {}

def process_job_title(job_description: str, model, collection) -> dict:
    # Step 1: Truncate input to 500 chars to focus on title context
    short_desc = job_description[:500]
    
    # Step 2: Normalize
    cleaned = normalize_query(short_desc)
    
    # Add simple caching
    cache_key = hashlib.md5(cleaned.encode()).hexdigest()
    if cache_key in cache:
        return cache[cache_key]
        
    # Step 3: Embed & Retrieve
    embedding = model.encode([cleaned]).tolist()[0]
    docs, distances = retrieve_job_titles(embedding, collection, n_results=5)
    
    if not docs:
        res = {"status": "fallback", "title": "Software Engineer", "candidates": []}
        cache[cache_key] = res
        return res

    top_dist = distances[0]
    top_doc = docs[0]
    
    # Step 4: Confidence Threshold Routing
    if top_dist < 0.35:
        # High confidence -> Skip LLM, return exact match
        res = {"status": "exact_match", "title": top_doc, "candidates": []}
    elif top_dist <= 0.65:
        # Medium confidence -> Trigger LLM to pick one
        res = {"status": "llm_trigger", "title": None, "candidates": docs[:3]}
    else:
        # Low confidence -> Safe default
        res = {"status": "fallback", "title": "Software Engineer", "candidates": docs[:3]}
        
    cache[cache_key] = res
    return res
