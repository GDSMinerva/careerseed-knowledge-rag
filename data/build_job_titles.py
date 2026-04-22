"""
Phase 1 — Job Title Dataset Builder
"""
import json, re, os

RAW_FILE    = os.path.join(os.path.dirname(__file__), "raw_job_titles.json")
OUTPUT_DIR  = os.path.dirname(__file__)

CANONICAL_TITLES = [
    "Software Engineer", "Backend Developer", "Frontend Developer", "Full Stack Developer", "Mobile Developer", 
    "DevOps Engineer", "Cloud Engineer", "Data Engineer", "Machine Learning Engineer", "Java Developer", 
    "Python Developer", ".NET Developer", "iOS Developer", "Android Developer", "React Developer", 
    "Node.js Developer", "Embedded Systems Engineer", "Systems Architect", "API Developer", "Microservices Engineer",
    "Data Scientist", "Data Analyst", "Business Intelligence Analyst", "AI Engineer", "NLP Engineer", 
    "Computer Vision Engineer", "MLOps Engineer", "Research Scientist", "Product Manager", "UX Designer", 
    "UI Designer", "Product Designer", "UX Researcher", "Engineering Manager", "Tech Lead", "CTO", 
    "Project Manager", "Scrum Master", "Agile Coach", "Delivery Manager", "Program Manager", "QA Engineer", 
    "Test Automation Engineer", "Security Engineer", "Penetration Tester", "DevSecOps Engineer", "SOC Analyst",
    "Site Reliability Engineer", "Platform Engineer", "Infrastructure Engineer", "Database Administrator", 
    "Network Engineer", "Cloud Architect", "Frontend Engineer", "Backend Engineer", "Software Developer"
]

ALIASES = {
    "fe developer": "Frontend Developer", "be developer": "Backend Developer", "fs developer": "Full Stack Developer",
    "fullstack developer": "Full Stack Developer", "full-stack developer": "Full Stack Developer",
    "devops": "DevOps Engineer", "sre": "Site Reliability Engineer", "ml engineer": "Machine Learning Engineer",
    "ai/ml engineer": "Machine Learning Engineer", "nlp engineer": "NLP Engineer", "qa": "QA Engineer",
    "qae": "QA Engineer", "sdet": "Test Automation Engineer", "dev": "Software Engineer", 
    "engineer": "Software Engineer", "developer": "Software Developer", "coder": "Software Engineer", 
    "programmer": "Software Engineer", "java engineer": "Java Developer", "spring developer": "Java Developer",
    "react engineer": "React Developer", "angular developer": "Frontend Developer", "vue developer": "Frontend Developer",
    "node developer": "Node.js Developer", "django developer": "Python Developer", "flask developer": "Python Developer",
    "c# developer": ".NET Developer", "asp.net developer": ".NET Developer", "dotnet developer": ".NET Developer",
    "swift developer": "iOS Developer", "kotlin developer": "Android Developer", "bi developer": "Business Intelligence Analyst",
    "bi analyst": "Business Intelligence Analyst", "ml scientist": "Data Scientist", "pm": "Product Manager", 
    "po": "Product Manager", "scrum": "Scrum Master", "agile": "Scrum Master", "tech lead": "Tech Lead", 
    "team lead": "Engineering Manager"
}

SENIORITY_PREFIXES = ["junior", "senior", "mid-level", "mid level", "lead", "principal", "staff", "associate", "entry-level", "entry level", "experienced", "sr.", "sr ", "jr.", "jr ", "i ", "ii ", "iii "]

def clean_title(title: str) -> str:
    t = title.lower().strip()
    t = re.sub(r"\s*\(.*?\)", "", t)
    for prefix in SENIORITY_PREFIXES:
        if t.startswith(prefix): t = t[len(prefix):].strip()
    t = re.sub(r"\s*/\s*", " ", t)
    return re.sub(r"\s+", " ", t).strip()

def find_canonical(cleaned: str) -> str | None:
    canonical_lower = {c.lower(): c for c in CANONICAL_TITLES}
    if cleaned in canonical_lower: return canonical_lower[cleaned]
    for lower, original in canonical_lower.items():
        if cleaned in lower or lower in cleaned: return original
    return None

if os.path.exists(RAW_FILE):
    with open(RAW_FILE) as f: raw = json.load(f)
    all_raw = raw.get("from_cv_analyses", []) + raw.get("from_jobs_table", []) + raw.get("from_user_profiles", [])
else:
    all_raw = []

final_titles = set(CANONICAL_TITLES)
unresolved = []

for raw_title in all_raw:
    cleaned = clean_title(raw_title)
    canonical = ALIASES.get(cleaned) or find_canonical(cleaned)
    if canonical: final_titles.add(canonical)
    else:
        words = cleaned.split()
        if 2 <= len(words) <= 5 and not any(c.isdigit() for c in cleaned): final_titles.add(cleaned.title())
        else: unresolved.append(raw_title)

final_list = sorted(final_titles)
with open(os.path.join(OUTPUT_DIR, "job_titles.json"), "w", encoding="utf-8") as f:
    json.dump(final_list, f, indent=2, ensure_ascii=False)
with open(os.path.join(OUTPUT_DIR, "aliases.json"), "w", encoding="utf-8") as f:
    json.dump(ALIASES, f, indent=2, ensure_ascii=False)
with open(os.path.join(OUTPUT_DIR, "unresolved_titles.json"), "w", encoding="utf-8") as f:
    json.dump(unresolved, f, indent=2, ensure_ascii=False)

print(f"✅ Final canonical titles: {len(final_list)}")
print(f"⚠️  Unresolved: {len(unresolved)}")
