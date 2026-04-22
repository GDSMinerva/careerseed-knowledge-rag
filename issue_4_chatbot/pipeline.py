from .knowledge_retriever import retrieve_platform_knowledge

def process_chatbot_query(user_message: str, model, collection) -> str:
    query = getattr(user_message, "strip", lambda: "")()
    if not query:
        return ""
        
    # Step 1: Embed
    embedding = model.encode([query]).tolist()[0]
    
    # Step 2: Retrieve top 4 relevant chunks
    docs = retrieve_platform_knowledge(embedding, collection, n_results=4)
    
    # Step 3: Format output
    if not docs:
        return ""
        
    return "\n".join(f"- {doc}" for doc in docs)
