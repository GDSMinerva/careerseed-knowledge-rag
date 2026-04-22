import os
import json
import chromadb
from sentence_transformers import SentenceTransformer

BASE_DIR = os.path.dirname(__file__)
client = chromadb.PersistentClient(path=os.path.join(BASE_DIR, "chroma_db"))
model = SentenceTransformer("all-MiniLM-L6-v2")

def load_data(filename):
    path = os.path.join(BASE_DIR, "data", filename)
    if not os.path.exists(path): return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def seed_collection(name, documents, metadatas, ids):
    col = client.get_or_create_collection(name)
    if not documents: return
    col.upsert(
        ids=ids,
        documents=documents,
        embeddings=model.encode(documents).tolist(),
        metadatas=metadatas
    )
    print(f"✅ Seeded '{name}' with {len(documents)} entries.")

print("Loading data and generating embeddings (this may take a minute)...")

# 1. Job Titles
job_titles = load_data("job_titles.json")
seed_collection(
    "job_titles",
    documents=job_titles,
    metadatas=[{"type": "job_title"} for _ in job_titles],
    ids=[f"job_{i}" for i in range(len(job_titles))]
)

# 2. Benchmarks
benchmarks = load_data("cv_benchmarks.json")
b_docs = [b["text"] for b in benchmarks]
b_ids = [b["id"] for b in benchmarks]
seed_collection("cv_benchmarks", b_docs, [{"type": "benchmark"}] * len(b_docs), b_ids)

# 3. MCQ Rules
mcq_rules = load_data("mcq_rules.json")
m_docs = [m["text"] for m in mcq_rules]
m_ids = [m["id"] for m in mcq_rules]
seed_collection("mcq_rules", m_docs, [{"type": "mcq_rule"}] * len(m_docs), m_ids)

# 4. Platform Knowledge
pk = load_data("platform_knowledge.json")
pk_docs = [p["text"] for p in pk]
pk_ids = [p["id"] for p in pk]
seed_collection("platform_knowledge", pk_docs, [{"type": "platform_doc"}] * len(pk_docs), pk_ids)

print("\n🚀 All collections seeded successfully. ChromaDB is ready.")
