"""
Phase 1 — Platform Knowledge Dataset Builder
"""
import os, re, json

DOCS_DIR   = r"C:\Users\MSI-PC\Desktop\CareerSeed\Backend\CareerSeedAPI"
OUTPUT_DIR = os.path.dirname(__file__)

DOC_FILES = ["AI_LLM_INTEGRATION.md", "user-side.md"]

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
    if not os.path.exists(filepath): return []
    with open(filepath, encoding="utf-8") as f: content = f.read()
    chunks = []
    for para in re.split(r"\n{2,}", content):
        para = re.sub(r"^#+\s+", "", para.strip(), flags=re.MULTILINE)
        para = re.sub(r"```[\s\S]*?```", "", para).strip()
        if 40 <= len(para) <= 500 and not para.startswith("|"): chunks.append(para)
    return chunks

all_chunks = list(MANUAL_CHUNKS)
for doc_file in DOC_FILES:
    all_chunks.extend(extract_chunks_from_markdown(os.path.join(DOCS_DIR, doc_file)))

seen = set()
unique_chunks = []
for chunk in all_chunks:
    key = chunk[:80].lower()
    if key not in seen:
        seen.add(key)
        unique_chunks.append(chunk)

output = [{"id": f"pk_{i}", "text": chunk} for i, chunk in enumerate(unique_chunks)]
with open(os.path.join(OUTPUT_DIR, "platform_knowledge.json"), "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

print(f"✅ Total platform knowledge chunks: {len(output)}")
