import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import chromadb
from sentence_transformers import SentenceTransformer

from issue_1_job_title.pipeline import process_job_title
from issue_3_mcq_quality.pipeline import process_mcq_retrieval
from issue_3_mcq_quality.shuffler import shuffle_options
from issue_4_chatbot.pipeline import process_chatbot_query
from issue_7_cv_scoring.pipeline import process_cv_scoring

app = FastAPI(title="CareerSeed Knowledge RAG", version="1.0.0")

# Setup ChromaDB in-memory mode & Model
# Use in-memory client for Render deployment instead of persistent storage
client = chromadb.Client()
model = SentenceTransformer("all-MiniLM-L6-v2")

@app.on_event("startup")
def verify_collections():
    cols = [c.name for c in client.list_collections()]
    print(f"Server started. Available collections: {cols}")

# --- General Vector Retrieval Endpoint ---
class RetrieveRequest(BaseModel):
    query: str
    collection: str
    n_results: int = 3

class RetrieveResponse(BaseModel):
    documents: list[str]

@app.post("/retrieve", response_model=RetrieveResponse)
def retrieve(req: RetrieveRequest):
    try:
        col = client.get_collection(req.collection)
        embedding = model.encode([req.query]).tolist()[0]
        results = col.query(
            query_embeddings=[embedding],
            n_results=min(req.n_results, col.count())
        )
        docs = results["documents"][0] if results["documents"] else []
        return {"documents": docs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Issue 1: Job Title Pipeline ---
class JobTitleRequest(BaseModel):
    job_description: str

@app.post("/pipeline/job-title")
def get_job_title_pipeline(req: JobTitleRequest):
    try:
        col = client.get_collection("job_titles")
        return process_job_title(req.job_description, model, col)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Issue 3: MCQ Pipeline ---
class McqRulesRequest(BaseModel):
    job_role: str

@app.post("/pipeline/mcq-rules")
def get_mcq_rules_pipeline(req: McqRulesRequest):
    try:
        col = client.get_collection("mcq_rules")
        context_block = process_mcq_retrieval(req.job_role, model, col)
        return {"context": context_block}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Issue 4: Chatbot Pipeline ---
class ChatbotRequest(BaseModel):
    user_message: str

@app.post("/pipeline/chatbot")
def get_chatbot_pipeline(req: ChatbotRequest):
    try:
        col = client.get_collection("platform_knowledge")
        context_block = process_chatbot_query(req.user_message, model, col)
        return {"context": context_block}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Issue 7: CV Scoring Pipeline ---
class CvScoringRequest(BaseModel):
    target_job_title: str
    experience_level: str

@app.post("/pipeline/cv-scoring")
def get_cv_scoring_pipeline(req: CvScoringRequest):
    try:
        col = client.get_collection("cv_benchmarks")
        context_block = process_cv_scoring(req.target_job_title, req.experience_level, model, col)
        return {"context": context_block}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Health Check ---
@app.get("/health")
def health():
    return {
        "status": "ok", 
        "collections": [c.name for c in client.list_collections()]
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port)
