"""
Phase 1 — Dataset Validation
"""
import json, os

DATA_DIR = os.path.dirname(__file__)

def load(filename):
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path): return None
    with open(path) as f: return json.load(f)

passed = True

titles = load("job_titles.json")
if not titles: passed = False; print("❌ job_titles.json missing")
else: print(f"✅ job_titles.json: {len(titles)} titles")

aliases = load("aliases.json")
if not aliases: passed = False; print("❌ aliases.json missing")
else: print(f"✅ aliases.json: {len(aliases)} alias mappings")

benchmarks = load("cv_benchmarks.json")
if not benchmarks: passed = False; print("❌ cv_benchmarks.json missing")
else: print(f"✅ cv_benchmarks.json: {len(benchmarks)} benchmark documents")

rules = load("mcq_rules.json")
if not rules: passed = False; print("❌ mcq_rules.json missing")
else: print(f"✅ mcq_rules.json: {len(rules)} quality rules")

pk = load("platform_knowledge.json")
if not pk: passed = False; print("❌ platform_knowledge.json missing")
else: print(f"✅ platform_knowledge.json: {len(pk)} knowledge chunks")

cases = load("dashboard_test_cases.json")
if cases is None: passed = False; print("❌ dashboard_test_cases.json missing")
else: print(f"✅ dashboard_test_cases.json: {len(cases)} users with missing skills")

if passed: print("\n🟢 Phase 1 PASSED — Ready to proceed to Phase 2.")
else: print("\n🔴 Phase 1 INCOMPLETE")
