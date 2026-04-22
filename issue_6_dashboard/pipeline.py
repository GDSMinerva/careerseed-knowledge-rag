# Issue 6 actually has no ChromaDB retrieval, only prompt enrichment based on DB data.
# This logic is implemented primarily on the C# side by injecting the MissingSkills list
# correctly into the prompt, as specified in the execution plan.

# Placeholder to ensure directory structure matches the plan expectations.
def enrich_dashboard_prompt(skills: list[str]) -> str:
    if not skills:
        return "No skill gaps identified yet. Encourage the user to upload and analyze their CV."
    
    return f"Specific skill gaps vs target role: {', '.join(skills[:5])}"
