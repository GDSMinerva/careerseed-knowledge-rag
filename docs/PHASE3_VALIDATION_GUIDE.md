# Phase 3: Integration Validation & Manual Testing

The RAG pipelines are now actively injecting grounded context directly into the Gemini prompts driving CareerSeed's main features.

Because AI outputs are inherently non-deterministic, Phase 3 involves graded manual testing within your local application interface to confirm that the RAG constraints are actually forcing the LLM into better, more reliable patterns.

---

## Prerequisites (Ensure these are running)

1. **PostgreSQL Database** (`localhost:5432`)
2. **.NET Backend API** (Port 5092/7092 usually)
3. **Angular Frontend** 
4. **CV Job Matcher** Python Service (Port 8001)
5. **Knowledge RAG** Python Service (Port 8002)
   *You can start this at any time by running `AI_Engine\knowledge-rag\run_server.ps1`*

---

## Test Scenario 1: Issue #1 — Job Title Normalization

**Goal:** Ensure verbose, overly-specific job titles are boiled down to their canonical forms (e.g. from `aliases.json` and `job_titles.json`) so the CV matcher has clean targets.

### Steps to Test:
1. Open the **Profile/CV Upload** page (`/user/profile`).
2. Type or paste a messy job description in the target role input, for example:
   * `"Seeking an experienced Java developer with 5 years in Spring Boot and microservices architecture."`
3. Click "Extract Job Title".
4. **Expected Output:** The AI should now strictly return `"Java Developer"` or `"Software Engineer"`.
5. *Try another:* `"junior FE dev working with react"` -> should return `"Frontend Developer"`.

---

## Test Scenario 2: Issue #7 — CV Scoring Benchmarks

**Goal:** Ensure the AI is no longer hallucinating high scores for unproven skills, bounded by the strict 90-100 / 0-34 grading constraints we seeded.

### Steps to Test:
1. Take a **mediocre or sparse CV** (e.g. just lists skills like "Python, Java" without any projects or experience).
2. Upload and analyze it against `"Software Engineer"`.
3. **Expected Output:** 
   - The overall score should hit our structured ceiling (usually falling in the `35-54` or `0-34` bands). 
   - The `missingSkills` list should accurately penalize the candidate for unproven skills.
4. Now, take a **highly detailed CV** (lots of metrics and experience).
5. Analyze it.
6. **Expected Output:** It should push into the `75-89` band without automatically maxing out at `100` just because keywords match.

---

## Test Scenario 3: Issue #3 — MCQ Quality Control

**Goal:** Ensure questions no longer follow predictable patterns (e.g., correct answer always longest option) and cover diverse architectural mixes.

### Steps to Test:
1. Navigate to the **Interview Prep** page (`/user/interview`).
2. Start a New Session for `"Backend Developer"`.
3. Review the 20 generated questions.
4. **Target Metrics to visually verify:**
   - Are the four answer option lengths relatively similar?
   - Is there at least 1-2 architectural or conceptual questions, rather than just raw syntax?
   - Do consecutive questions vary in correct answer position (A, B, C, D)? (Note: The LLM might still drift, but it should be vastly improved).

---

## Test Scenario 4: Issue #4 — Chatbot Platform Awareness

**Goal:** The chatbot should now correctly answer questions about the platform's specific mechanics rather than making up generic answers.

### Steps to Test:
1. Navigate to the **Chatbot Support** widget (`/user/support`).
2. Ask: *"Why is my CV score so low?"*
3. **Expected Output:** The AI should explicitly mention that the system only credits skills proven by *concrete project evidence* (because we seeded this precise chunk into ChromaDB).
4. Ask: *"Are scanned image CVs supported?"*
5. **Expected Output:** The AI should explain that only text-layer PDFs are currently supported by PdfPig, avoiding generic hallucinations.

---

## Test Scenario 5: Issue #6 — Dashboard Enrichment

**Goal:** The daily motivational message should specifically cite the technical missing skills extracted from the user's latest CV.

### Steps to Test:
1. Navigate to the **Dashboard** (`/user/dashboard`).
2. Expand the AI "Daily Insights" or "Actionable Steps" cards at the top.
3. If you have run a CV scan recently, read the optimization bullet points.
4. **Expected Output:** The insights should explicitly name the missing skills (e.g., *"Focus on improving your Docker knowledge to better match the DevOps role"*). 
*(Note: These insights cache for 24 hours in `DashboardInsights`. If it doesn't update, you may need to clear the row in PgAdmin to force a fresh LLM generation).*
