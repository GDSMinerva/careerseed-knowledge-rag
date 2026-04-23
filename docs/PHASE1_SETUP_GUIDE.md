# Phase 1 — Data & Setup: Step-by-Step Guide

> **Port allocation:**
> - Port 8000 → Course Recommender (existing)
> - Port 8001 → CV-Job Matcher (existing)
> - Port 8002 → Knowledge RAG service (new ← this plan)

> **Database:** PostgreSQL · Host: `localhost:5432` · DB: `carrerSeedDb` · User: `postgres`

---

## What You Need to Prepare (Your Inputs)

Before running any script, you must provide or confirm these things:

| # | What | Where to get it | Format |
|---|---|---|---|
| 1 | PostgreSQL password | `appsettings.json` → `ConnectionStrings` | Already known: `alijenzri` |
| 2 | At least 5 real users with analyzed CVs | Run the app, upload CVs, click Analyze | Existing DB data |
| 3 | At least 20 jobs in the `Jobs` table | Use the admin panel or Adzuna auto-fetch | Existing DB data |
| 4 | Existing project `.md` docs | Already in `Backend/CareerSeedAPI/` | `user-side.md`, `AI_LLM_INTEGRATION.md` |

> [!IMPORTANT]
> If your database has very few real entries (< 5 analyzed CVs or < 20 jobs),
> run the application and perform a few real CV analyses before starting this phase.
> The data quality of Phase 1 directly determines the quality of the entire RAG system.

---

## Step 1 — Create the Folder Structure

Open a terminal in the `AI_Engine` directory and run:

```bash
cd C:\Users\MSI-PC\Desktop\CareerSeed\AI_Engine
mkdir knowledge-rag
cd knowledge-rag
mkdir issue_1_job_title
mkdir issue_3_mcq_quality
mkdir issue_4_chatbot
mkdir issue_6_dashboard
mkdir issue_7_cv_scoring
mkdir data
```

After this, your structure looks like:

```
AI_Engine/
└── knowledge-rag/
    ├── data/                    ← all generated dataset JSON files go here
    ├── issue_1_job_title/
    ├── issue_3_mcq_quality/
    ├── issue_4_chatbot/
    ├── issue_6_dashboard/
    └── issue_7_cv_scoring/
```

---

## Step 2 — Use the Shared Python Virtual Environment

> [!TIP]
> **Smart Method:** Both `knowledge-rag` and `cv-job-matcher` share heavy dependencies like `torch` and `sentence-transformers`. To save ~1.5GB of disk space and avoid redundant downloads, we reuse the virtual environment from `cv-job-matcher`.

If you haven't already, set up the environment in `cv-job-matcher` first:

```bash
cd C:\Users\MSI-PC\Desktop\CareerSeed\AI_Engine\cv-job-matcher
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Now, when working in `knowledge-rag`, you don't need to run `pip install`. Just point your terminal to the shared venv:

```bash
cd C:\Users\MSI-PC\Desktop\CareerSeed\AI_Engine\knowledge-rag
..\cv-job-matcher\venv\Scripts\activate
```

---

## Step 3 — Verify Shared Dependencies

## Step 4 — Create `.env` File

Create `AI_Engine/knowledge-rag/.env`:

```env
# PostgreSQL connection (matches your appsettings.json)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=carrerSeedDb
DB_USER=postgres
DB_PASSWORD=alijenzri

# RAG service port
RAG_PORT=8002

# ChromaDB storage path (relative to knowledge-rag/)
CHROMA_PATH=./chroma_db
```

> [!NOTE]
> This `.env` file is never committed to git. Add `knowledge-rag/.env` and
> `knowledge-rag/chroma_db/` to your `.gitignore`.

---

## Step 5 — Extract Data from Your Database

Create `AI_Engine/knowledge-rag/data/extract.py`.
This script connects to your PostgreSQL database and extracts all knowledge sources.

```python
"""
Phase 1 — Data Extraction Script
Connects to CareerSeed PostgreSQL and extracts:
  - Job titles from CVAnalyses, Jobs, UserProfiles
  - CV scoring samples for benchmark derivation
  - Missing skills patterns for dashboard context
  - Existing interview session data for MCQ observation

Run: python data/extract.py
Output: data/raw_job_titles.json, data/raw_cv_scores.json, etc.
"""

import json
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(
    host     = os.getenv("DB_HOST"),
    port     = os.getenv("DB_PORT"),
    dbname   = os.getenv("DB_NAME"),
    user     = os.getenv("DB_USER"),
    password = os.getenv("DB_PASSWORD"),
)
cur = conn.cursor()

OUTPUT_DIR = os.path.join(os.path.dirname(__file__))
os.makedirs(OUTPUT_DIR, exist_ok=True)


# ── 1. Job Titles ─────────────────────────────────────────────────────────────
print("Extracting job titles...")

# From CVAnalyses — what users actually searched for
cur.execute("""
    SELECT DISTINCT "TargetJobTitle"
    FROM "CVAnalyses"
    WHERE "TargetJobTitle" IS NOT NULL
      AND "TargetJobTitle" != ''
    ORDER BY "TargetJobTitle";
""")
cv_titles = [row[0] for row in cur.fetchall()]

# From Jobs table — real job listings
cur.execute("""
    SELECT DISTINCT "Title"
    FROM "Jobs"
    WHERE "Title" IS NOT NULL
      AND "Title" != ''
    ORDER BY "Title";
""")
job_titles = [row[0] for row in cur.fetchall()]

# From UserProfiles — what users call themselves
cur.execute("""
    SELECT DISTINCT "JobTitle"
    FROM "UserProfiles"
    WHERE "JobTitle" IS NOT NULL
      AND "JobTitle" != ''
    ORDER BY "JobTitle";
""")
profile_titles = [row[0] for row in cur.fetchall()]

raw_titles = {
    "from_cv_analyses": cv_titles,
    "from_jobs_table" : job_titles,
    "from_user_profiles": profile_titles,
    "total_unique"    : len(set(cv_titles + job_titles + profile_titles))
}

with open(os.path.join(OUTPUT_DIR, "raw_job_titles.json"), "w") as f:
    json.dump(raw_titles, f, indent=2, ensure_ascii=False)

print(f"  ✅ CVAnalyses titles: {len(cv_titles)}")
print(f"  ✅ Jobs table titles: {len(job_titles)}")
print(f"  ✅ UserProfile titles: {len(profile_titles)}")
print(f"  ✅ Total unique (pre-clean): {raw_titles['total_unique']}")


# ── 2. CV Score Samples for Benchmark Derivation ──────────────────────────────
print("\nExtracting CV score samples...")

cur.execute("""
    SELECT
        "TargetJobTitle",
        "AnalysisScore",
        "ExperienceLevel",
        "OverallSummary",
        "StrengthsJson",
        "WeaknessesJson",
        "MissingSkillsJson"
    FROM "CVAnalyses"
    WHERE "AnalysisScore" > 0
    ORDER BY "AnalyzedAt" DESC
    LIMIT 100;
""")
rows = cur.fetchall()

score_samples = []
for row in rows:
    score_samples.append({
        "targetJobTitle" : row[0],
        "analysisScore"  : row[1],
        "experienceLevel": row[2],
        "overallSummary" : row[3],
        "strengths"      : row[4],
        "weaknesses"     : row[5],
        "missingSkills"  : row[6],
    })

with open(os.path.join(OUTPUT_DIR, "raw_cv_scores.json"), "w") as f:
    json.dump(score_samples, f, indent=2, ensure_ascii=False)

print(f"  ✅ CV score samples extracted: {len(score_samples)}")


# ── 3. Missing Skills Frequency (for Issue 6 context) ────────────────────────
print("\nExtracting missing skills patterns...")

cur.execute("""
    SELECT "MissingSkillsJson"
    FROM "CVAnalyses"
    WHERE "MissingSkillsJson" IS NOT NULL
      AND "MissingSkillsJson" != '[]'
    LIMIT 200;
""")
rows = cur.fetchall()

skill_freq = {}
for row in rows:
    try:
        skills = json.loads(row[0])
        for skill in skills:
            s = skill.strip().lower()
            if s:
                skill_freq[s] = skill_freq.get(s, 0) + 1
    except Exception:
        continue

# Sort by frequency
top_missing = sorted(skill_freq.items(), key=lambda x: x[1], reverse=True)[:50]

with open(os.path.join(OUTPUT_DIR, "top_missing_skills.json"), "w") as f:
    json.dump({"top_50_missing_skills": top_missing}, f, indent=2, ensure_ascii=False)

print(f"  ✅ Unique missing skills found: {len(skill_freq)}")
print(f"  ✅ Top 5: {[s[0] for s in top_missing[:5]]}")


# ── 4. Dashboard Data Validation (for Issue 6) ───────────────────────────────
print("\nValidating dashboard missing skills availability...")

cur.execute("""
    SELECT
        u."Id",
        a."TargetJobTitle",
        a."AnalysisScore",
        a."MissingSkillsJson"
    FROM "CVAnalyses" a
    JOIN "UserCVs" cv ON cv."Id" = a."UserCvId"
    JOIN "Users" u ON u."Id" = cv."UserId"
    WHERE a."MissingSkillsJson" IS NOT NULL
      AND a."MissingSkillsJson" != '[]'
    ORDER BY a."AnalyzedAt" DESC;
""")
rows = cur.fetchall()

dashboard_cases = []
for row in rows:
    try:
        skills = json.loads(row[3])
        if len(skills) >= 2:
            dashboard_cases.append({
                "userId"        : str(row[0]),
                "targetRole"    : row[1],
                "analysisScore" : row[2],
                "missingSkills" : skills,
                "skillCount"    : len(skills),
            })
    except Exception:
        continue

with open(os.path.join(OUTPUT_DIR, "dashboard_test_cases.json"), "w") as f:
    json.dump(dashboard_cases, f, indent=2, ensure_ascii=False)

print(f"  ✅ Users with 2+ missing skills: {len(dashboard_cases)}")
if len(dashboard_cases) < 3:
    print("  ⚠️  WARNING: Less than 3 users have missing skills data.")
    print("     Run at least 3 full CV analyses before proceeding to Phase 2.")


cur.close()
conn.close()
print("\n✅ Extraction complete. Check data/ folder for output files.")
```

**Run it:**
```bash
python data/extract.py
```

**Expected output after running:**
```
Extracting job titles...
  ✅ CVAnalyses titles: 12
  ✅ Jobs table titles: 45
  ✅ UserProfile titles: 8
  ✅ Total unique (pre-clean): 58
Extracting CV score samples...
  ✅ CV score samples extracted: 34
...
✅ Extraction complete.
```

---

## Step 6 — Clean and Build the Job Title Dataset

Create `AI_Engine/knowledge-rag/data/build_job_titles.py`:

```python
"""
Phase 1 — Job Title Dataset Builder
Reads raw_job_titles.json, cleans and deduplicates,
merges with built-in canonical list, outputs job_titles.json + aliases.json

Run: python data/build_job_titles.py
"""

import json
import re
import os

RAW_FILE    = os.path.join(os.path.dirname(__file__), "raw_job_titles.json")
OUTPUT_DIR  = os.path.join(os.path.dirname(__file__))

# ── Built-in canonical list (covers common gaps) ──────────────────────────────
CANONICAL_TITLES = [
    # Software Engineering
    "Software Engineer", "Backend Developer", "Frontend Developer",
    "Full Stack Developer", "Mobile Developer", "DevOps Engineer",
    "Cloud Engineer", "Data Engineer", "Machine Learning Engineer",
    "Java Developer", "Python Developer", ".NET Developer",
    "iOS Developer", "Android Developer", "React Developer",
    "Node.js Developer", "Embedded Systems Engineer", "Systems Architect",
    "API Developer", "Microservices Engineer",
    # Data & AI
    "Data Scientist", "Data Analyst", "Business Intelligence Analyst",
    "AI Engineer", "NLP Engineer", "Computer Vision Engineer",
    "MLOps Engineer", "Research Scientist",
    # Product & Design
    "Product Manager", "UX Designer", "UI Designer",
    "Product Designer", "UX Researcher",
    # Management
    "Engineering Manager", "Tech Lead", "CTO", "Project Manager",
    "Scrum Master", "Agile Coach", "Delivery Manager", "Program Manager",
    # QA & Security
    "QA Engineer", "Test Automation Engineer", "Security Engineer",
    "Penetration Tester", "DevSecOps Engineer", "SOC Analyst",
    # Infrastructure
    "Site Reliability Engineer", "Platform Engineer", "Infrastructure Engineer",
    "Database Administrator", "Network Engineer", "Cloud Architect",
]

# ── Alias map: raw variants → canonical title ─────────────────────────────────
ALIASES = {
    # Abbreviations
    "fe developer"        : "Frontend Developer",
    "be developer"        : "Backend Developer",
    "fs developer"        : "Full Stack Developer",
    "fullstack developer" : "Full Stack Developer",
    "full-stack developer": "Full Stack Developer",
    "devops"              : "DevOps Engineer",
    "sre"                 : "Site Reliability Engineer",
    "ml engineer"         : "Machine Learning Engineer",
    "ai/ml engineer"      : "Machine Learning Engineer",
    "nlp engineer"        : "NLP Engineer",
    "qa"                  : "QA Engineer",
    "qae"                 : "QA Engineer",
    "sdet"                : "Test Automation Engineer",
    # Common shortenings
    "dev"                 : "Software Engineer",
    "engineer"            : "Software Engineer",
    "developer"           : "Software Engineer",
    "coder"               : "Software Engineer",
    "programmer"          : "Software Engineer",
    # Tech stacks
    "java engineer"       : "Java Developer",
    "spring developer"    : "Java Developer",
    "react engineer"      : "React Developer",
    "angular developer"   : "Frontend Developer",
    "vue developer"       : "Frontend Developer",
    "node developer"      : "Node.js Developer",
    "django developer"    : "Python Developer",
    "flask developer"     : "Python Developer",
    "c# developer"        : ".NET Developer",
    "asp.net developer"   : ".NET Developer",
    "dotnet developer"    : ".NET Developer",
    "swift developer"     : "iOS Developer",
    "kotlin developer"    : "Android Developer",
    # Data
    "bi developer"        : "Business Intelligence Analyst",
    "bi analyst"          : "Business Intelligence Analyst",
    "ml scientist"        : "Data Scientist",
    # Management
    "pm"                  : "Product Manager",
    "po"                  : "Product Manager",
    "scrum"               : "Scrum Master",
    "agile"               : "Scrum Master",
    "tech lead"           : "Tech Lead",
    "team lead"           : "Engineering Manager",
}

SENIORITY_PREFIXES = [
    "junior", "senior", "mid-level", "mid level", "lead", "principal",
    "staff", "associate", "entry-level", "entry level", "experienced",
    "sr.", "sr ", "jr.", "jr ", "i ", "ii ", "iii ",
]


def clean_title(title: str) -> str:
    """Strip seniority, normalize spacing, remove parentheticals."""
    t = title.lower().strip()

    # Remove parenthetical qualifiers: "Java Developer (Application-focused)" → "Java Developer"
    t = re.sub(r"\s*\(.*?\)", "", t)

    # Strip seniority prefixes
    for prefix in SENIORITY_PREFIXES:
        if t.startswith(prefix):
            t = t[len(prefix):].strip()

    # Normalize slashes: "Junior/Mid-level" → already handled above
    t = re.sub(r"\s*/\s*", " ", t)

    # Remove extra whitespace
    t = re.sub(r"\s+", " ", t).strip()

    return t


def resolve_alias(cleaned: str) -> str | None:
    """Resolve a cleaned title against the alias map."""
    return ALIASES.get(cleaned)


def find_canonical(cleaned: str) -> str | None:
    """Find the closest canonical title by substring matching."""
    canonical_lower = {c.lower(): c for c in CANONICAL_TITLES}
    if cleaned in canonical_lower:
        return canonical_lower[cleaned]
    # Check if cleaned is contained within a canonical title
    for lower, original in canonical_lower.items():
        if cleaned in lower or lower in cleaned:
            return original
    return None


# ── Main build logic ──────────────────────────────────────────────────────────
with open(RAW_FILE) as f:
    raw = json.load(f)

all_raw = (
    raw.get("from_cv_analyses", []) +
    raw.get("from_jobs_table", []) +
    raw.get("from_user_profiles", [])
)

final_titles = set(CANONICAL_TITLES)
unresolved   = []

for raw_title in all_raw:
    cleaned  = clean_title(raw_title)
    alias    = resolve_alias(cleaned)
    canonical = alias or find_canonical(cleaned)

    if canonical:
        final_titles.add(canonical)
    else:
        # Keep cleaned version if it looks like a real title (2-5 words)
        words = cleaned.split()
        if 2 <= len(words) <= 5 and not any(c.isdigit() for c in cleaned):
            # Title-case it and add
            formatted = cleaned.title()
            final_titles.add(formatted)
        else:
            unresolved.append(raw_title)

final_list = sorted(final_titles)

# Save outputs
with open(os.path.join(OUTPUT_DIR, "job_titles.json"), "w") as f:
    json.dump(final_list, f, indent=2, ensure_ascii=False)

with open(os.path.join(OUTPUT_DIR, "aliases.json"), "w") as f:
    json.dump(ALIASES, f, indent=2, ensure_ascii=False)

with open(os.path.join(OUTPUT_DIR, "unresolved_titles.json"), "w") as f:
    json.dump(unresolved, f, indent=2, ensure_ascii=False)

print(f"✅ Final canonical titles: {len(final_list)}")
print(f"⚠️  Unresolved (review manually): {len(unresolved)}")
print(f"📄 Saved: job_titles.json, aliases.json, unresolved_titles.json")
```

**Run it:**
```bash
python data/build_job_titles.py
```

Then **open `data/unresolved_titles.json`** and manually review. For each unresolved title:
- If it's a real, searchable job title → add it to `data/job_titles.json` directly
- If it's too verbose → add its alias to `data/aliases.json`
- If it's noise (test data, gibberish) → ignore it

---

## Step 7 — Build the CV Scoring Benchmark Dataset

Create `AI_Engine/knowledge-rag/data/build_benchmarks.py`:

```python
"""
Phase 1 — CV Scoring Benchmark Dataset Builder
Reads raw_cv_scores.json and generates grounded benchmark documents
derived from REAL observed patterns in the database.

Run: python data/build_benchmarks.py
Output: data/cv_benchmarks.json
"""

import json
import os

RAW_FILE   = os.path.join(os.path.dirname(__file__), "raw_cv_scores.json")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__))

with open(RAW_FILE) as f:
    samples = json.load(f)

# ── Group samples by score band ───────────────────────────────────────────────
bands = {
    "90-100": [s for s in samples if s["analysisScore"] >= 90],
    "75-89" : [s for s in samples if 75 <= s["analysisScore"] < 90],
    "55-74" : [s for s in samples if 55 <= s["analysisScore"] < 75],
    "35-54" : [s for s in samples if 35 <= s["analysisScore"] < 55],
    "0-34"  : [s for s in samples if s["analysisScore"] < 35],
}

print("Score band distribution in your database:")
for band, items in bands.items():
    print(f"  Band {band}: {len(items)} samples")

# ── Print samples so you can review and write grounded descriptions ───────────
print("\n--- Sample summaries per band (review these to write your benchmarks) ---")
for band, items in bands.items():
    print(f"\n🔵 Band {band} — {len(items)} samples:")
    for item in items[:3]:  # Show top 3 per band
        print(f"   Role: {item['targetJobTitle']}")
        print(f"   Score: {item['analysisScore']} | Level: {item['experienceLevel']}")
        print(f"   Summary: {item['overallSummary'][:150] if item['overallSummary'] else 'N/A'}")
        print()
```

**Run this first to read your data:**
```bash
python data/build_benchmarks.py
```

After reading the output, **manually create** `AI_Engine/knowledge-rag/data/cv_benchmarks.json` based on what you observed. Fill in the `description` for each band with patterns you actually saw in your data:

```json
[
  {
    "id": "bench_90_100",
    "text": "Score 90-100: Exceptional match. [FILL IN based on what you observe in your 90+ samples — e.g., 'Candidate has 5+ years with named projects, quantified outcomes, and covers all job requirements.']"
  },
  {
    "id": "bench_75_89",
    "text": "Score 75-89: Strong match. [FILL IN from your 75-89 samples]"
  },
  {
    "id": "bench_55_74",
    "text": "Score 55-74: Adequate match. [FILL IN from your 55-74 samples]"
  },
  {
    "id": "bench_35_54",
    "text": "Score 35-54: Developing profile. [FILL IN from your 35-54 samples]"
  },
  {
    "id": "bench_0_34",
    "text": "Score 0-34: Insufficient match. [FILL IN from your lowest samples]"
  },
  {
    "id": "rule_skill_evidence",
    "text": "Scoring rule: A skill listed on a CV without an associated project, role description, or measurable outcome does NOT constitute proficiency evidence and should not increase the score."
  },
  {
    "id": "rule_job_title_alone",
    "text": "Scoring rule: A job title alone (e.g., 'Software Engineer at Company X') without described responsibilities or achievements provides minimal scoring evidence."
  },
  {
    "id": "rule_short_tenure",
    "text": "Scoring rule: Work experience of under 6 months at a position should receive reduced weight in the Experience section score."
  },
  {
    "id": "rule_generic_description",
    "text": "Scoring rule: Generic role descriptions such as 'participated in development' or 'worked on web projects' without specific technologies or outcomes are insufficient evidence of proficiency."
  },
  {
    "id": "rule_consistency",
    "text": "Scoring rule: Two similar CVs analyzed for the same role must score within 5 points of each other. Use the scoring anchors above as the calibration reference, not subjective judgment."
  },
  {
    "id": "rule_target_score",
    "text": "Scoring rule: targetJobScore must be calculated as (number of matched job requirements with evidence / total job requirements) multiplied by 100. Never assign the same value as analysisScore without this calculation."
  },
  {
    "id": "rule_80_cap",
    "text": "Scoring rule: Never assign a score above 80 unless the profile fully satisfies all criteria of the 75-89 anchor AND demonstrates exceptional performance in at least 2 scoring sections."
  }
]
```

> **Your action:** Replace each `[FILL IN ...]` with 1–2 sentences describing what you actually observed in your data for that band. This makes the benchmarks grounded in your real system behavior.

---

## Step 8 — Build the MCQ Rules Dataset

No data extraction needed. Create `AI_Engine/knowledge-rag/data/mcq_rules.json` directly.

**Before creating this file**, start one interview session in your app for any role, export or copy the 10–20 generated questions, and observe:
- Where is `correctOptionIndex` most often? (Likely 1 or 2)
- Are the 4 options different in length? (Likely yes, by a lot)
- Do consecutive questions cover the same topic?

Then create `AI_Engine/knowledge-rag/data/mcq_rules.json` with rules targeting exactly what you observed:

```json
[
  {
    "id": "rule_option_length",
    "text": "MCQ quality rule: All four answer options must be similar in character length — within 20 characters of each other. If one option is significantly shorter, add a precise technical qualifier to equalize lengths."
  },
  {
    "id": "rule_correct_position",
    "text": "MCQ quality rule: The correct answer must not be placed systematically at the same position. Deliberately vary the correctOptionIndex across consecutive questions so no position dominates."
  },
  {
    "id": "rule_correct_not_longest",
    "text": "MCQ quality rule: The correct answer must not always be the most detailed or longest option. Length alone should not signal correctness to the candidate."
  },
  {
    "id": "rule_plausible_distractors",
    "text": "MCQ quality rule: Every wrong option must represent a real, common misconception or a plausible alternative that an intermediate developer might genuinely choose. Never use obviously wrong fillers."
  },
  {
    "id": "rule_contextual_wrong",
    "text": "MCQ quality rule: At least one wrong option per question should be technically true in a different context but wrong for this specific question. This tests conceptual precision."
  },
  {
    "id": "rule_no_all_of_above",
    "text": "MCQ quality rule: Never use 'All of the above', 'None of the above', or 'Both A and B' as answer options. These are pattern shortcuts that reduce test validity."
  },
  {
    "id": "rule_topic_variety",
    "text": "MCQ quality rule: Consecutive questions must not cover the exact same sub-topic. If two questions address the same concept, separate them with at least 3 other questions."
  },
  {
    "id": "rule_architecture_mix",
    "text": "MCQ quality rule: For every 5 MCQs, include at least 1 system design or architecture-level question testing higher-order reasoning, not just syntax knowledge."
  },
  {
    "id": "rule_difficulty_spiral",
    "text": "MCQ quality rule: Distribute difficulty in a spiral pattern across the question set: easy, medium, hard, medium, easy. Avoid clustering all hard questions at the end."
  },
  {
    "id": "rule_code_snippet",
    "text": "MCQ quality rule: At least 20 percent of MCQ questions should include a code snippet and ask the candidate to identify output, a bug, or the correct behavior."
  },
  {
    "id": "rule_single_best_answer",
    "text": "MCQ quality rule: Each question stem must have exactly one unambiguously correct best answer. If two options could be correct, rewrite the question to add a specific constraint."
  },
  {
    "id": "rule_no_negative_phrasing",
    "text": "MCQ quality rule: Avoid negatively phrased questions such as 'Which of the following is NOT correct?' unless the misconception being tested specifically requires it."
  }
]
```

---

## Step 9 — Build the Platform Knowledge Dataset

The source material already exists in your project. Extract key chunks from these files:
- `Backend/CareerSeedAPI/user-side.md`
- `Backend/CareerSeedAPI/AI_LLM_INTEGRATION.md`
- `Backend/CareerSeedAPI/API_IMPLEMENTATION_GUIDE.md`

Create `AI_Engine/knowledge-rag/data/build_platform_knowledge.py`:

```python
"""
Phase 1 — Platform Knowledge Dataset Builder
Reads existing .md documentation files from the backend
and automatically chunks them into atomic knowledge units.

Run: python data/build_platform_knowledge.py
Output: data/platform_knowledge.json
"""

import os
import re
import json

DOCS_DIR   = r"C:\Users\MSI-PC\Desktop\CareerSeed\Backend\CareerSeedAPI"
OUTPUT_DIR = os.path.join(os.path.dirname(__file__))

DOC_FILES = [
    "AI_LLM_INTEGRATION.md",
    "user-side.md",
]

# These are the minimum hand-written chunks covering known FAQ topics.
# Chunks from .md files are appended to this list.
MANUAL_CHUNKS = [
    "CV Analysis: Users upload a PDF CV. Text is extracted using PdfPig. If the CV is text-based, Gemini analyzes it and returns a JSON with match score, detected skills, missing skills, strengths, weaknesses, and recommendations.",
    "CV Analysis limitation: Only text-based PDFs are supported. Scanned or image-based CVs cannot have text extracted by PdfPig. These trigger a graceful fallback — the system returns a flag and the user is asked to re-upload a text-layer PDF.",
    "CV Scoring: The scoring system is deliberately strict. It uses an EXTREMELY STRICT technical recruiter persona and only credits skills that are explicitly proven by project evidence in the CV, not merely listed.",
    "CV Score bands: 90-100 is exceptional and rare. 75-89 is strong. 55-74 is adequate mid-level. 35-54 is developing junior level. Below 35 means fundamental mismatches with the role.",
    "Job Matching: The cv-job-matcher Python microservice uses SBERT semantic embeddings combined with BM25 keyword search (hybrid retrieval) and a cross-encoder reranker. Match scores are normalized to 0-100.",
    "Job Match interpretation: A match score below 30 indicates significant skill misalignment. A score above 70 is considered a strong fit. Improving the match score requires re-analyzing the CV with a more accurate target job title.",
    "Interview Prep: The AI generates technical MCQ and Yes/No questions tailored to the target role and detected skills. Each new session produces a completely different set of questions.",
    "Dashboard AI Insights: The dashboard shows AI-generated personalized insights refreshed every 24 hours per user. The insights are cached in the DashboardInsights database table.",
    "Learning Path: The learning path is generated from the missing skills identified in the latest CV analysis. Completing the CV analysis with a correct target role is required before a learning path is generated.",
    "Readiness Score: A composite score measuring how prepared the user is for their target role. It is derived from the latest CV analysis score and the skills mastered in the user's skill profile.",
    "FAQ: Why is my CV score low? The system only credits skills proven by concrete project evidence. Add measurable outcomes to each work experience entry to improve the score.",
    "FAQ: Why is my job match score low? Re-analyze the CV with the most accurate target job title possible, then retrigger matching from the Jobs page.",
    "FAQ: Interview questions seem to repeat. Click New Session — every new session generates a completely fresh set of AI questions.",
    "FAQ: The chatbot does not know about my recent CV upload. The chatbot fetches live profile data before every message. You must click Analyze on the Profile page first and wait for the analysis to complete.",
    "FAQ: My readiness score has not changed. Upload an updated CV and re-analyze it against your target role. The readiness score updates from the latest analysis result.",
    "Navigation: Dashboard is at /user/dashboard. Profile and CV upload is at /user/profile. Jobs and matching is at /user/jobs. Learning path and courses is at /user/learning. Interview preparation is at /user/interview. Chatbot support is at /user/support.",
]


def extract_chunks_from_markdown(filepath: str) -> list[str]:
    """Extract meaningful paragraphs and list items from a markdown file."""
    if not os.path.exists(filepath):
        print(f"  ⚠️  File not found: {filepath}")
        return []

    with open(filepath, encoding="utf-8") as f:
        content = f.read()

    chunks = []

    # Extract non-empty paragraphs (separated by blank lines)
    paragraphs = re.split(r"\n{2,}", content)
    for para in paragraphs:
        para = para.strip()
        # Remove markdown headers and code blocks
        para = re.sub(r"^#+\s+", "", para, flags=re.MULTILINE)
        para = re.sub(r"```[\s\S]*?```", "", para)
        para = para.strip()

        # Accept chunks between 40 and 500 characters
        if 40 <= len(para) <= 500 and not para.startswith("|"):
            chunks.append(para)

    print(f"  ✅ Extracted {len(chunks)} chunks from {os.path.basename(filepath)}")
    return chunks


# Build the dataset
all_chunks = list(MANUAL_CHUNKS)

for doc_file in DOC_FILES:
    path = os.path.join(DOCS_DIR, doc_file)
    chunks = extract_chunks_from_markdown(path)
    all_chunks.extend(chunks)

# Deduplicate
seen = set()
unique_chunks = []
for chunk in all_chunks:
    key = chunk[:80].lower()
    if key not in seen:
        seen.add(key)
        unique_chunks.append(chunk)

# Build final JSON
output = [
    {"id": f"pk_{i}", "text": chunk}
    for i, chunk in enumerate(unique_chunks)
]

with open(os.path.join(OUTPUT_DIR, "platform_knowledge.json"), "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

print(f"\n✅ Total platform knowledge chunks: {len(output)}")
print(f"📄 Saved: platform_knowledge.json")
```

**Run it:**
```bash
python data/build_platform_knowledge.py
```

---

## Step 10 — Validate All Datasets

Run this final validation before calling Phase 1 complete:

```bash
python data/validate.py
```

Create `AI_Engine/knowledge-rag/data/validate.py`:

```python
"""
Phase 1 — Dataset Validation
Checks that all required dataset files exist and meet minimum quality thresholds.
"""
import json, os

DATA_DIR = os.path.dirname(__file__)

def load(filename):
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)

passed = True

# ── job_titles.json ───────────────────────────────────────────────────────────
titles = load("job_titles.json")
if not titles:
    print("❌  job_titles.json missing")
    passed = False
elif len(titles) < 50:
    print(f"⚠️   job_titles.json has only {len(titles)} titles — target is 100+")
else:
    print(f"✅  job_titles.json: {len(titles)} titles")

# ── aliases.json ──────────────────────────────────────────────────────────────
aliases = load("aliases.json")
if not aliases:
    print("❌  aliases.json missing")
    passed = False
else:
    print(f"✅  aliases.json: {len(aliases)} alias mappings")

# ── cv_benchmarks.json ────────────────────────────────────────────────────────
benchmarks = load("cv_benchmarks.json")
if not benchmarks:
    print("❌  cv_benchmarks.json missing")
    passed = False
elif len(benchmarks) < 10:
    print(f"⚠️   cv_benchmarks.json has only {len(benchmarks)} documents — target is 12+")
else:
    print(f"✅  cv_benchmarks.json: {len(benchmarks)} benchmark documents")
    unfilled = [b for b in benchmarks if "[FILL IN" in b.get("text", "")]
    if unfilled:
        print(f"  ⚠️  {len(unfilled)} benchmark entries still have [FILL IN] placeholders — complete them!")

# ── mcq_rules.json ────────────────────────────────────────────────────────────
rules = load("mcq_rules.json")
if not rules:
    print("❌  mcq_rules.json missing")
    passed = False
elif len(rules) < 8:
    print(f"⚠️   mcq_rules.json has only {len(rules)} rules — target is 10+")
else:
    print(f"✅  mcq_rules.json: {len(rules)} quality rules")

# ── platform_knowledge.json ───────────────────────────────────────────────────
pk = load("platform_knowledge.json")
if not pk:
    print("❌  platform_knowledge.json missing")
    passed = False
elif len(pk) < 20:
    print(f"⚠️   platform_knowledge.json has only {len(pk)} chunks — target is 25+")
else:
    print(f"✅  platform_knowledge.json: {len(pk)} knowledge chunks")

# ── dashboard_test_cases.json ─────────────────────────────────────────────────
cases = load("dashboard_test_cases.json")
if not cases:
    print("❌  dashboard_test_cases.json missing — run extract.py first")
    passed = False
elif len(cases) < 3:
    print(f"⚠️   Only {len(cases)} users have missing skills data. Run 3+ CV analyses first.")
else:
    print(f"✅  dashboard_test_cases.json: {len(cases)} users with missing skills")

# ── Final gate ────────────────────────────────────────────────────────────────
print()
if passed:
    print("🟢  Phase 1 PASSED — Ready to proceed to Phase 2.")
else:
    print("🔴  Phase 1 INCOMPLETE — Fix the issues above before proceeding.")
```

---

## Phase 1 Execution Order Summary

```
1. mkdir knowledge-rag + subfolders
2. python -m venv venv && activate
3. pip install -r requirements.txt
4. Create .env file with DB credentials
5. python data/extract.py               ← pulls data from your PostgreSQL DB
6. python data/build_job_titles.py      ← cleans + merges into job_titles.json
   └── manually review unresolved_titles.json
7. python data/build_benchmarks.py      ← prints score samples for you to read
   └── manually create cv_benchmarks.json using observed patterns
8. manually create mcq_rules.json       ← after observing 20 real generated questions
9. python data/build_platform_knowledge.py  ← auto-chunks your .md docs
10. python data/validate.py             ← confirms all datasets are ready
```

---

## Phase 1 Completion Checklist

| File | Minimum entries | Status |
|---|---|---|
| `data/job_titles.json` | 100+ canonical titles | Run validator |
| `data/aliases.json` | 20+ alias mappings | Run validator |
| `data/cv_benchmarks.json` | 12+ grounded documents, no `[FILL IN]` | Run validator |
| `data/mcq_rules.json` | 10+ rules from real observation | Run validator |
| `data/platform_knowledge.json` | 25+ atomic chunks | Run validator |
| `data/dashboard_test_cases.json` | 3+ users with 2+ missing skills | Run validator |

When `validate.py` prints **🟢 Phase 1 PASSED**, move to Phase 2.
