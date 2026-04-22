"""
Phase 1 — Data Extraction Script
"""
import json
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(
    host     = os.getenv("DB_HOST", "localhost"),
    port     = os.getenv("DB_PORT", "5432"),
    dbname   = os.getenv("DB_NAME", "carrerSeedDb"),
    user     = os.getenv("DB_USER", "postgres"),
    password = os.getenv("DB_PASSWORD", "alijenzri"),
)
cur = conn.cursor()

OUTPUT_DIR = os.path.dirname(__file__)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 1. Job Titles
print("Extracting job titles...")
cur.execute('SELECT DISTINCT "TargetJobTitle" FROM "CVAnalyses" WHERE "TargetJobTitle" IS NOT NULL AND "TargetJobTitle" != \'\' ORDER BY "TargetJobTitle";')
cv_titles = [row[0] for row in cur.fetchall()]

cur.execute('SELECT DISTINCT "Title" FROM "Jobs" WHERE "Title" IS NOT NULL AND "Title" != \'\' ORDER BY "Title";')
job_titles = [row[0] for row in cur.fetchall()]

cur.execute('SELECT DISTINCT "JobTitle" FROM "UserProfiles" WHERE "JobTitle" IS NOT NULL AND "JobTitle" != \'\' ORDER BY "JobTitle";')
profile_titles = [row[0] for row in cur.fetchall()]

raw_titles = {
    "from_cv_analyses": cv_titles,
    "from_jobs_table" : job_titles,
    "from_user_profiles": profile_titles,
    "total_unique"    : len(set(cv_titles + job_titles + profile_titles))
}

with open(os.path.join(OUTPUT_DIR, "raw_job_titles.json"), "w", encoding="utf-8") as f:
    json.dump(raw_titles, f, indent=2, ensure_ascii=False)

print(f"  ✅ CVAnalyses titles: {len(cv_titles)}")
print(f"  ✅ Jobs table titles: {len(job_titles)}")
print(f"  ✅ UserProfile titles: {len(profile_titles)}")
print(f"  ✅ Total unique (pre-clean): {raw_titles['total_unique']}")

# 2. CV Score Samples
print("\nExtracting CV score samples...")
cur.execute('SELECT "TargetJobTitle", "AnalysisScore", "ExperienceLevel", "OverallSummary", "StrengthsJson", "WeaknessesJson", "MissingSkillsJson" FROM "CVAnalyses" WHERE "AnalysisScore" > 0 ORDER BY "AnalyzedAt" DESC LIMIT 100;')
score_samples = [{"targetJobTitle": r[0], "analysisScore": r[1], "experienceLevel": r[2], "overallSummary": r[3], "strengths": r[4], "weaknesses": r[5], "missingSkills": r[6]} for r in cur.fetchall()]

with open(os.path.join(OUTPUT_DIR, "raw_cv_scores.json"), "w", encoding="utf-8") as f:
    json.dump(score_samples, f, indent=2, ensure_ascii=False)
print(f"  ✅ CV score samples extracted: {len(score_samples)}")

# 3. Missing Skills
print("\nExtracting missing skills patterns...")
cur.execute('SELECT "MissingSkillsJson" FROM "CVAnalyses" WHERE "MissingSkillsJson" IS NOT NULL AND "MissingSkillsJson" != \'[]\' LIMIT 200;')
skill_freq = {}
for row in cur.fetchall():
    try:
        skills = json.loads(row[0])
        for skill in skills:
            s = skill.strip().lower()
            if s: skill_freq[s] = skill_freq.get(s, 0) + 1
    except: pass
top_missing = sorted(skill_freq.items(), key=lambda x: x[1], reverse=True)[:50]
with open(os.path.join(OUTPUT_DIR, "top_missing_skills.json"), "w", encoding="utf-8") as f:
    json.dump({"top_50_missing_skills": top_missing}, f, indent=2, ensure_ascii=False)
print(f"  ✅ Unique missing skills found: {len(skill_freq)}")

# 4. Dashboard Cases
print("\nValidating dashboard missing skills availability...")
cur.execute('SELECT u."Id", a."TargetJobTitle", a."AnalysisScore", a."MissingSkillsJson" FROM "CVAnalyses" a JOIN "UserCVs" cv ON cv."Id" = a."UserCvId" JOIN "Users" u ON u."Id" = cv."UserId" WHERE a."MissingSkillsJson" IS NOT NULL AND a."MissingSkillsJson" != \'[]\' ORDER BY a."AnalyzedAt" DESC;')
dashboard_cases = []
for row in cur.fetchall():
    try:
        skills = json.loads(row[3])
        if len(skills) >= 2:
            dashboard_cases.append({"userId": str(row[0]), "targetRole": row[1], "analysisScore": row[2], "missingSkills": skills, "skillCount": len(skills)})
    except: pass

with open(os.path.join(OUTPUT_DIR, "dashboard_test_cases.json"), "w", encoding="utf-8") as f:
    json.dump(dashboard_cases, f, indent=2, ensure_ascii=False)
print(f"  ✅ Users with 2+ missing skills: {len(dashboard_cases)}")

cur.close()
conn.close()
print("\n✅ Extraction complete.")
