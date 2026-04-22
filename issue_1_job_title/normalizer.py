import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
r_path = os.path.join(BASE_DIR, "data", "aliases.json")

if os.path.exists(r_path):
    with open(r_path, "r", encoding="utf-8") as f:
        ALIASES = json.load(f)
else:
    ALIASES = {}

SENIORITY_PREFIXES = ["junior", "senior", "mid-level", "mid level", "lead", "principal", "staff", "associate", "entry-level", "entry level"]

def normalize_query(query: str) -> str:
    """Lowercase, strip seniority, expand aliases, clean string."""
    q = query.lower().strip()
    for prefix in SENIORITY_PREFIXES:
        if q.startswith(prefix):
            q = q[len(prefix):].strip()
    
    # Simple alias replacement (first match)
    for alias, canonical in ALIASES.items():
        if alias in q:
            return canonical.lower()
            
    return q
