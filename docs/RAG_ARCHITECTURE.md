# RAG Architecture — Knowledge Microservice

This document provides a deep dive into the architecture and internal workflows of the `knowledge-rag` microservice.

## 1. Core Technology Stack
- **Language:** Python 3.10+
- **API Framework:** FastAPI (Asynchronous, high-performance)
- **Vector Database:** ChromaDB (Open-source, persistent storage)
- **Embeddings:** `all-MiniLM-L6-v2` via `sentence-transformers`
- **Data Format:** JSON-based knowledge datasets

## 2. High-Level Workflow

```text
[Backend Request] -> [FastAPI Endpoint] -> [Pipeline Logic] -> [ChromaDB Query]
                                                                     |
[Enriched Response] <- [Validation/Routing] <- [Vector Results] <----+
```

## 3. Component Breakdown

### A. Vector Storage (`chroma_db/`)
ChromaDB stores high-dimensional embeddings of our knowledge base. It is organized into specialized collections:
- `job_titles`: Canonical industry roles and aliases.
- `cv_benchmarks`: Ground truth patterns for CV scoring.
- `mcq_rules`: Directives for generating high-quality interview questions.
- `platform_knowledge`: Atomic chunks of CareerSeed documentation.

### B. Pipelines (`issue_X_.../`)
Each feature has a dedicated pipeline that handles more than just retrieval:
- **Normalization:** Cleaning input queries (e.g., removing "Senior" or "Junior" from job titles).
- **Confidence Routing:** Deciding whether to use the retrieved result directly, trigger an LLM fallback, or return a safe default based on vector distance.
- **Context Formatting:** Wrapping retrieved documents into structured blocks ready for prompt injection.

### C. Seeding Engine (`seed.py`)
The seeding engine ensures the vector database is in sync with the source data in the `data/` directory. It uses `upsert` operations to allow for repeatable, safe updates without duplicating records.

## 4. Key Endpoints

| Endpoint | Purpose | Collection Used |
|---|---|---|
| `POST /pipeline/job-title` | Standardizes job titles | `job_titles` |
| `POST /pipeline/cv-scoring` | Retrieves scoring anchors | `cv_benchmarks` |
| `POST /pipeline/mcq-rules` | Retrieves question quality rules | `mcq_rules` |
| `POST /pipeline/chatbot` | Retrieves platform FAQ/Docs | `platform_knowledge` |
| `POST /retrieve` | Generic vector search | Dynamic |

## 5. Deployment & Performance
- **Port:** 8001
- **Latency:** Average retrieval time is <150ms on standard CPU hardware.
- **Resource Usage:** The `all-MiniLM-L6-v2` model uses ~80MB of RAM and requires no GPU.
- **Persistence:** Data is stored locally in the `chroma_db/` folder, making it easy to backup or migrate.
