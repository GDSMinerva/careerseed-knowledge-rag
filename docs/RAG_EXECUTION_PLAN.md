# CareerSeed — RAG for LLM Content: Execution Plan
> **Format:** Direct, sequential, no-code. Designed for immediate team execution.
> **Scope:** LLM-generated content optimization only — Issues 1, 3, 4, 6, 7.
> **Excluded:** Issue #5 · Course recommendation RAG · AI model RAG (already implemented)

---

## Final Project Structure

```
AI_Engine/
└── knowledge-rag/
    │
    ├── requirements.txt                  ← Python dependencies
    ├── seed.py                           ← Master seed script (run once)
    ├── main.py                           ← FastAPI app exposing /retrieve endpoint
    │
    ├── issue_1_job_title/                ← Job Title Standardization
    │   ├── normalizer.py                 ← Input cleaning & alias expansion
    │   ├── retriever.py                  ← ChromaDB vector search
    │   └── pipeline.py                   ← Orchestrates: normalize → retrieve → route → validate
    │
    ├── issue_3_mcq_quality/              ← MCQ Predictability Fix
    │   ├── rules_retriever.py            ← Retrieves MCQ quality rules from ChromaDB
    │   ├── shuffler.py                   ← Post-generation option shuffle logic
    │   └── pipeline.py                   ← Orchestrates: retrieve rules → inject → shuffle output
    │
    ├── issue_4_chatbot/                  ← Chatbot Platform Awareness
    │   ├── knowledge_retriever.py        ← Retrieves platform docs from ChromaDB
    │   └── pipeline.py                   ← Orchestrates: parse intent → retrieve → inject
    │
    ├── issue_6_dashboard/               ← Dashboard Insight Depth
    │   └── pipeline.py                   ← Enriches prompt with retrieved skill context
    │
    └── issue_7_cv_scoring/              ← CV Scoring Consistency
        ├── benchmark_retriever.py        ← Retrieves scoring anchors from ChromaDB
        └── pipeline.py                   ← Orchestrates: retrieve benchmarks → inject → validate score band

Backend/CareerSeedAPI/Services/AI/
└── KnowledgeRetrieverService.cs         ← Single C# client calling /retrieve per issue
```

---

## Rules of Execution

- Retrieval is the **primary mechanism** — LLM is the fallback, not the default
- Never allow free-form LLM output — all outputs must pass validation against retrieved data
- Measure performance **before and after** each phase
- Use caching to avoid redundant embedding computations
- Treat the knowledge dataset as evolving — it must be easy to update and re-seed
- Each issue pipeline is **independent** — one can be deployed without the others

---

## PHASE 1 — Data & Benchmark Preparation

**Objective:** Build and validate the knowledge datasets that will be stored in ChromaDB. Nothing gets built until this phase is complete and validated.

---

### 1.1 — Job Title Dataset (Issue 1)

**Source:** Extract all job titles appearing in the following existing project data sources, in order of priority:

1. All `TargetJobTitle` values stored in the `CVAnalyses` table in the CareerSeed database
2. All job titles from `Jobs` table (Adzuna-sourced and manually added)
3. All job titles from `UserJobMatches` table
4. Supplement with O*NET Open Database (free) or ESCO taxonomy (EU standard, free) for coverage gaps

**Processing steps:**
1. Deduplicate all extracted titles (case-insensitive)
2. Remove titles with fewer than 2 words or more than 5 words (too vague or too specific)
3. Remove seniority prefixes: strip "Junior", "Senior", "Mid-level", "Lead", "Principal", "Staff" — keep the base role
4. Build an **alias map**: map common abbreviations and variants to their canonical form
   - Examples: "dev" → "developer", "eng" → "engineer", "FE" → "Frontend", "BE" → "Backend", "FS" → "Full Stack"
5. Target a final dataset of **1,000–2,000 unique canonical job titles**

**Deliverable:** `issue_1_job_title/job_titles.json` — a JSON array of canonical titles + `aliases.json` mapping variants to canonical forms

**Validation gate:** Dataset must cover at minimum the top 20 most common job categories in the existing database. Sample 50 random existing `TargetJobTitle` values from the DB — at least 45 of them must map to a title in the dataset (90% coverage).

---

### 1.2 — CV Scoring Benchmark Dataset (Issue 7)

**Source:** Derive from existing project data and define calibration anchors:

1. Pull all `CVAnalyses` records, group by `AnalysisScore` into 5 bands: 0–34, 35–54, 55–74, 75–89, 90–100
2. For each band, sample 5–10 real analyses and extract common patterns in `Strengths`, `Weaknesses`, `MissingSkills`
3. Write a scoring anchor for each band using observed real patterns — not invented criteria
4. Add 8–12 explicit scoring rules derived from the most common false positives (e.g., "listing a skill without a project" observed as a recurring error in the data)
5. Add section weight ratios: Experience 40%, Skills 25%, Education 15%, Presentation 10%, Keywords 10%

**Deliverable:** `issue_7_cv_scoring/benchmarks.json` — a list of 15–20 grounded benchmark documents

**Validation gate:** Show 3 real CV analyses where the current LLM score deviates significantly from the benchmark band. These become your baseline test cases for Phase 3.

---

### 1.3 — MCQ Quality Rules Dataset (Issue 3)

**Source:** Derive from observation of existing generated interview questions:

1. Start an interview session for 3 different roles. Export the 20 questions per session (60 total)
2. For each MCQ, record: length of each option, position of correct answer, whether wrong options are plausible
3. Identify the 3–5 most frequent quality failures (e.g., correct answer is always position 1, options are vastly different lengths)
4. Write each rule as a single, unambiguous directive targeting a specific observed failure
5. Add topic diversity rules to prevent same-topic consecutive questions
6. Target 12–15 total rule documents

**Deliverable:** `issue_3_mcq_quality/rules.json` — 12–15 quality rule documents  
**Validation gate:** Each rule must map to at least one observed real failure in the 60-question sample.

---

### 1.4 — Platform Knowledge Dataset (Issue 4)

**Source:** Extract from existing project documentation:

1. Use `user-side.md`, `admin-side.md`, `AI_LLM_INTEGRATION.md`, and `API_IMPLEMENTATION_GUIDE.md` already present in the backend
2. Break each document into **atomic chunks** of 1–3 sentences each — one concept per chunk
3. Label each chunk with a category tag: `feature`, `faq`, `navigation`, `scoring`, `limitation`
4. Focus on the 15–20 most commonly asked categories (CV scoring logic, image PDF limitation, match score meaning, readiness score, interview session behavior)
5. Add the 6 most expected user questions as explicit FAQ chunks with direct answers

**Deliverable:** `issue_4_chatbot/platform_docs.json` — 30–40 atomic knowledge chunks  
**Validation gate:** List 10 real user questions the chatbot should answer. Verify that the chunked dataset contains the answer to each.

---

### 1.5 — Dashboard Insight Context Dataset (Issue 6)

**Note:** Issue 6 requires no ChromaDB retrieval. The fix is entirely prompt-side — passing the already-computed `missingSkills` list from the database into the insight generation prompt.

**Action for this phase:** Confirm that `missingSkills` is correctly deserialized from `MissingSkillsJson` in `GetDashboardAsync` and is non-empty for at least the last 5 test users. Document the current average list size.

**Deliverable:** Verified that `missingSkills` data is available and populated for real users.  
**Validation gate:** At least 3 test accounts have at least 3 missing skills each.

---

### Phase 1 Summary Gate

Do not proceed to Phase 2 until all of the following are confirmed:

- [ ] Job title dataset: 1,000+ entries, 90% coverage of existing DB titles
- [ ] Alias map: documented and reviewable  
- [ ] Scoring benchmark: 15–20 grounded documents, 3 baseline failing test cases identified  
- [ ] MCQ rules: 12–15 documents, each mapped to a real observed failure  
- [ ] Platform knowledge: 30–40 chunks, covers 10 expected user questions  
- [ ] Dashboard: `missingSkills` confirmed populated for real users

---

## PHASE 2 — Core Pipeline Build

**Objective:** Build the retrieval pipeline for each issue independently and sequentially. Validate each before starting the next.

---

### 2.1 — Infrastructure Setup

**Order of actions:**

1. Create the `AI_Engine/knowledge-rag/` directory and all sub-folders per the structure above
2. Create `requirements.txt` — include: `fastapi`, `uvicorn`, `chromadb`, `sentence-transformers`
3. Select the embedding model: **`all-MiniLM-L6-v2`** (384 dimensions, 80MB, runs on CPU, fast)
   - Rationale: sufficient semantic quality for bounded vocabulary retrieval; no GPU required; already available via `sentence-transformers` which is in the existing microservice `requirements.txt`
4. Initialize ChromaDB with a **persistent client** pointing to `./chroma_db/` inside `knowledge-rag/`
5. Create one collection per issue:
   - `job_titles` — for Issue 1
   - `cv_benchmarks` — for Issue 7
   - `mcq_rules` — for Issue 3
   - `platform_knowledge` — for Issue 4

---

### 2.2 — Seed Script (`seed.py`)

**Actions:**
1. Write a master `seed.py` at the root of `knowledge-rag/`
2. The script must: load each dataset JSON → embed all documents → upsert into the corresponding ChromaDB collection
3. Use `upsert` (not `add`) so the script is safely re-runnable when datasets are updated
4. Print a summary after each collection: collection name + document count

**Run order:** Always run `seed.py` before starting `main.py`.

---

### 2.3 — Issue 1 Pipeline (`issue_1_job_title/`)

Build in this order:

**`normalizer.py`**
- Lowercase the input
- Strip seniority prefixes using the alias map from Phase 1
- Expand abbreviations using the alias map
- Remove special characters and extra whitespace
- Output: a cleaned query string ready for embedding

**`retriever.py`**
- Accept a normalized query string and `n_results` parameter
- Embed the query using `all-MiniLM-L6-v2`
- Query the `job_titles` ChromaDB collection
- Return: top-N documents with their distances

**`pipeline.py`**
- Accept the raw job description text
- Step 1: Truncate input to 500 characters (job title extraction needs context, not the full JD)
- Step 2: Call `normalizer.py`
- Step 3: Call `retriever.py` with `n_results=5`
- Step 4: Apply confidence threshold
  - If top result distance < 0.35 → return top result directly (high confidence, no LLM)
  - If distance 0.35–0.65 → pass top-3 retrieved titles to LLM with strict "pick one from this list" instruction
  - If distance > 0.65 → return "Software Engineer" as safe default (no LLM call)
- Step 5: Validate LLM output — confirm it matches one of the retrieved candidates; if not, force fallback to rank-1 result
- Step 6: Cache the result keyed on a hash of the normalized query (in-memory dict, TTL 1 hour)

---

### 2.4 — Issue 7 Pipeline (`issue_7_cv_scoring/`)

Build in this order:

**`benchmark_retriever.py`**
- Accept a query string composed of: `targetJobTitle + experienceLevel + topSkills`
- Embed and query the `cv_benchmarks` collection with `n_results=6`
- Return: retrieved benchmark documents as a list of strings

**`pipeline.py`**
- Accept: target job title, experience level, key skills from CV
- Step 1: Build the retrieval query from these inputs
- Step 2: Call `benchmark_retriever.py`
- Step 3: Format the retrieved benchmarks as a numbered context block
- Step 4: Return the context block to be prepended to the CV analysis system prompt
- Note: No LLM fallback or routing needed here — the retrieved benchmarks are always injected, regardless of confidence

---

### 2.5 — Issue 3 Pipeline (`issue_3_mcq_quality/`)

Build in this order:

**`rules_retriever.py`**
- Accept the job role string as the query
- Embed and query the `mcq_rules` collection with `n_results=10`
- Return all retrieved rules as a list of strings

**`shuffler.py`**
- Accept the generated question list returned by Gemini
- For each MCQ with exactly 4 options:
  - Record the text of the correct option
  - Shuffle the options list using a random seed
  - Recalculate `correctOptionIndex` by finding the correct text in the shuffled list
- Return the modified question list
- Note: This logic runs **after** the LLM responds — it requires no retrieval and no LLM call

**`pipeline.py`**
- Step 1: Call `rules_retriever.py` to get quality rules for the given role
- Step 2: Pass rules as a structured block to the interview prompt builder (injected before Gemini is called)
- Step 3: After Gemini responds, pass the result through `shuffler.py`
- Step 4: Return the shuffled, rule-grounded question list

---

### 2.6 — Issue 4 Pipeline (`issue_4_chatbot/`)

Build in this order:

**`knowledge_retriever.py`**
- Accept the user's message text as the query
- Embed and query the `platform_knowledge` collection with `n_results=4`
- Return: top-4 retrieved knowledge chunks as a list of strings

**`pipeline.py`**
- Step 1: Call `knowledge_retriever.py` with the user's message
- Step 2: Format retrieved chunks as a labeled "Relevant Platform Knowledge" block
- Step 3: Return the block to be injected into the chatbot system prompt before calling Gemini
- Note: If retrieval fails or returns 0 results, return an empty string — the chatbot still runs

---

### 2.7 — Issue 6 Pipeline (`issue_6_dashboard/`)

**`pipeline.py`**
- Accept: `targetRole`, `cvScore`, `missingSkills` (list), `enrolledCourses`, `completedCourses`, `interviewSessions`, `savedJobs`
- Step 1: Validate that `missingSkills` is non-empty — if empty, set the prompt to encourage CV upload
- Step 2: Build an enriched prompt string that names each missing skill explicitly
- Step 3: Return the enriched prompt to `DashboardService.GenerateDashboardInsightsAsync`
- Note: No ChromaDB retrieval needed — the prompt enrichment is purely data-driven from the DB

---

### 2.8 — FastAPI Endpoint (`main.py`)

**Actions:**
1. Create a single `POST /retrieve` endpoint
2. Request body: `{ "query": string, "collection": string, "n_results": int }`
3. The endpoint must: embed the query → query the specified collection → return `{ "documents": [string] }`
4. Add a `GET /health` endpoint returning `{ "status": "ok", "collections": [list of collection names] }`
5. Add a `GET /collections/{name}/count` endpoint for diagnostics (returns document count)
6. Start on port **8001** to avoid conflicts with the existing microservice

---

### 2.9 — C# Integration (`KnowledgeRetrieverService.cs`)

**Actions:**
1. Create `KnowledgeRetrieverService.cs` in `Backend/CareerSeedAPI/Services/AI/`
2. The service must expose one method per issue: `GetJobTitleContextAsync`, `GetScoringBenchmarkContextAsync`, `GetMcqRulesContextAsync`, `GetChatbotContextAsync`
3. Each method calls `POST /retrieve` on `http://localhost:8001` with the appropriate collection name
4. All failures must be caught silently — return `string.Empty` on any error so the LLM call always proceeds
5. Register as `Scoped` in `Program.cs`
6. Add `"KnowledgeRag": { "BaseUrl": "http://localhost:8001" }` to `appsettings.json`
7. Wire into the 4 affected services: inject `KnowledgeRetrieverService` via constructor into `CVAnalysisService`, `InterviewAIService`, `ChatbotService`, `DashboardService`

---

### Phase 2 Summary Gate

Do not proceed to Phase 3 until all of the following pass:

- [ ] `seed.py` runs without errors and all 4 collections report correct document counts
- [ ] `GET /health` returns all 4 collection names
- [ ] `POST /retrieve` returns 3+ results for a test query on each collection
- [ ] Issue 1: Calling the endpoint with a verbose Java JD returns titles within the dataset
- [ ] Issue 3: Shuffler correctly recalculates `correctOptionIndex` after shuffle (manual trace)
- [ ] Issue 4: Calling the endpoint with "why is my CV score low" returns relevant chunks
- [ ] Issue 7: Calling the endpoint with "Java Developer, mid-level" returns scoring anchors
- [ ] C# service: returns `string.Empty` without throwing when the RAG service is stopped

---

## PHASE 3 — Validation & Tuning

**Objective:** Measure actual improvement against the baseline, tune thresholds, and confirm integration stability.

---

### 3.1 — Issue 1: Job Title Accuracy Test

1. Collect 30 real job descriptions from the `Jobs` table in the CareerSeed database
2. Run each through the current system (before the fix) — record the LLM-generated title
3. Run each through the new pipeline — record the retrieved/routed title
4. Manually label the correct expected title for each description (ground truth)
5. Calculate accuracy for both:
   - **Before:** number of titles that are LinkedIn-searchable and match ground truth / 30
   - **After:** same metric

**Target:** After ≥ 85% of outputs are a valid LinkedIn-searchable title from the dataset  
**Target:** LLM fallback rate ≤ 30% (retrieval should handle 70%+ directly)  
**Target:** Zero outputs containing seniority prefixes or parenthetical qualifiers

**Tuning action:** If fallback rate is high, lower the high-confidence threshold from 0.35 to 0.30. If too many false positives at high confidence, raise it to 0.40.

---

### 3.2 — Issue 7: CV Scoring Consistency Test

1. Take the 3 baseline failing test cases identified in Phase 1
2. Run each CV analysis **3 times** with the current system — record score variance
3. Run each CV analysis **3 times** with benchmark context injected — record score variance
4. Compare: `max_score - min_score` across 3 runs for the same input

**Target:** Score variance ≤ 5 points across 3 identical runs (was likely 15–30 points before)  
**Target:** `overallSummary` field references a named score band in at least 2 of 3 cases  
**Target:** Scores fall within the correct benchmark band for the known test cases

---

### 3.3 — Issue 3: MCQ Distribution Test

1. Generate 3 interview sessions of 20 questions each for the same role
2. For each session, record the `correctOptionIndex` for all MCQ questions (4-option only)
3. Calculate the distribution across positions 0, 1, 2, 3

**Target before fix:** Position 1 or 2 accounts for >60% of correct answers  
**Target after fix:** No position accounts for more than 35% — distribution within ±10% of even

4. Manually review 10 MCQs for option length balance: calculate `max_length - min_length` per question  
**Target:** Average length difference ≤ 25 characters per question

---

### 3.4 — Issue 4: Chatbot Accuracy Test

1. Prepare 10 test questions covering: CV scoring logic, image PDF limitation, match score interpretation, interview session behavior, learning path trigger, readiness score meaning
2. Send each question to the chatbot **before** the fix — record the answer
3. Send each question **after** the fix — record the answer
4. Grade each answer: Correct / Partially correct / Incorrect

**Target:** After ≥ 8 of 10 questions answered correctly  
**Target:** Zero answers that contradict documented platform behavior

---

### 3.5 — Issue 6: Dashboard Insight Specificity Test

1. Identify 3 test users who have at least 3 missing skills in their latest CV analysis
2. Delete their `DashboardInsights` rows to force regeneration
3. Record the `dailyMessage` and `actionableSteps` generated **after** the fix
4. Manually verify: does the `dailyMessage` name at least one specific missing skill?
5. Verify: does each `actionableStep` reference a specific technology or skill — not generic advice?

**Target:** 3 of 3 `dailyMessage` outputs name at least one specific skill  
**Target:** 0 of 9 actionable steps are generic (e.g., "keep learning", "apply for jobs")

---

### 3.6 — Latency & Stability Test

1. Measure average response time for each `POST /retrieve` call under normal load (single user)
2. Measure total added latency to the LLM pipeline per issue (retrieval call + prompt size increase)
3. Stop the RAG service while the C# backend is running — confirm: no 500 errors, LLM still responds

**Target:** Each `/retrieve` call completes in ≤ 150ms on local hardware  
**Target:** Total added latency per LLM call ≤ 200ms  
**Target:** All 4 affected endpoints remain functional when RAG service is unavailable

---

### Phase 3 Summary Gate — Final Acceptance Criteria

| Issue | Metric | Target |
|---|---|---|
| 1 — Job Title | Accuracy vs ground truth | ≥ 85% |
| 1 — Job Title | LLM fallback rate | ≤ 30% |
| 1 — Job Title | Outputs with seniority/qualifiers | 0% |
| 7 — CV Scoring | Score variance across 3 identical runs | ≤ 5 points |
| 3 — MCQ | Correct answer position dominance | No position > 35% |
| 3 — MCQ | Average option length difference | ≤ 25 chars |
| 4 — Chatbot | Correct answers on 10-question test | ≥ 8/10 |
| 6 — Dashboard | Daily messages naming specific skills | 3/3 |
| All | Behavior when RAG service is down | No errors, LLM runs |
| All | `/retrieve` latency | ≤ 150ms per call |

---

## Execution Sequence Summary

```
Phase 1 ─────────────────────────────────────────────────────────────
  1.1  Extract job titles from existing DB → clean → alias map → dataset
  1.2  Extract CV score patterns from DB → write 15-20 benchmark docs
  1.3  Sample 60 questions → observe failures → write 12-15 rules
  1.4  Chunk existing .md docs → 30-40 platform knowledge chunks
  1.5  Confirm missingSkills populated for real users
       ↓ Gate: All datasets validated ↓

Phase 2 ─────────────────────────────────────────────────────────────
  2.1  Create folder structure + requirements.txt + ChromaDB setup
  2.2  Write and run seed.py → verify 4 collections populated
  2.3  Build Issue 1 pipeline (normalizer → retriever → routing → cache)
  2.4  Build Issue 7 pipeline (benchmark retriever → context formatter)
  2.5  Build Issue 3 pipeline (rules retriever → prompt inject → shuffler)
  2.6  Build Issue 4 pipeline (knowledge retriever → context inject)
  2.7  Build Issue 6 pipeline (prompt enricher — no retrieval)
  2.8  Build FastAPI main.py → start on port 8001
  2.9  Build KnowledgeRetrieverService.cs → wire into 4 C# services
       ↓ Gate: All smoke tests pass ↓

Phase 3 ─────────────────────────────────────────────────────────────
  3.1  Issue 1 accuracy test → tune confidence threshold if needed
  3.2  Issue 7 consistency test → verify score band anchoring
  3.3  Issue 3 distribution test → verify even position spread
  3.4  Issue 4 chatbot test → 10-question graded evaluation
  3.5  Issue 6 specificity test → verify skill-specific messages
  3.6  Latency + fallback stability test
       ↓ Gate: All acceptance criteria met ↓

  → System is ready for use

---

## POST-INTEGRATION OVERVIEW (April 2026)

The RAG system is now fully integrated into the CareerSeed ecosystem. The standalone Python microservice handles specialized vector retrieval, while the .NET Backend orchestrates these calls before invoking the primary LLM (Gemini).

### Current Deployment Status
*   **Vector Database:** ChromaDB (persistent)
*   **Embedding Model:** `all-MiniLM-L6-v2` (Local execution)
*   **Service Port:** 8001
*   **Integration Points:** CV Analysis (Issue 7 & 1), MCQ Quality (Issue 3), Chatbot (Issue 4), and Dashboard (Issue 6).

### Maintenance Notes
1.  **Updating Data:** To update knowledge, modify the JSON files in `AI_Engine/knowledge-rag/data/` and re-run `python seed.py`.
2.  **Adding Collections:** Add a new JSON source, update `seed.py` to upsert it, and expose a new pipeline or use the general `/retrieve` endpoint.
3.  **Logs:** Monitor terminal output for `KnowledgeRag` to see retrieval distances and confidence scores.

```
