"""
Reasoning Generator — Produce human-readable explanations for each ranked candidate.

The submission spec says:
- "Plain-language reasoning that demonstrates you actually understood the 
   candidate's profile will rank highly."
- "Don't try to be impressive; try to be specific and honest."
- Penalized: empty, identical, templated, hallucinated, or contradictory reasoning.

Each reasoning string should mention:
1. What makes them a fit (or not)
2. Key skills/experience that matched
3. Any concerns or caveats
"""


def generate_reasoning(candidate: dict, score_result: dict) -> str:
    """
    Generate a specific, honest 1-2 sentence reasoning for a candidate.
    
    This avoids template-stuffing by using actual candidate data to construct
    unique, specific explanations.
    """
    profile = candidate.get("profile", {})
    signals = candidate.get("redrob_signals", {})
    
    cid = candidate.get("candidate_id", "")
    title = profile.get("current_title", "Unknown")
    company = profile.get("current_company", "Unknown")
    yoe = profile.get("years_of_experience", 0)
    location = profile.get("location", "Unknown")
    country = profile.get("country", "")
    
    skill_result = score_result["skills"]
    career_result = score_result["career"]
    behavioral_result = score_result["behavioral"]
    honeypot = score_result["honeypot"]
    
    parts = []
    
    # ---- Part 1: Role and experience summary ----
    parts.append(f"{title} at {company} with {yoe:.1f} yrs exp")
    
    # ---- Part 2: Key strengths ----
    strengths = []
    
    # Skill strengths
    must_have_count = skill_result["must_have_count"]
    nice_count = skill_result["nice_to_have_count"]
    groups = skill_result["core_groups_covered"]
    
    if must_have_count >= 3:
        strengths.append(f"{must_have_count} must-have JD skills matched")
    elif must_have_count >= 1:
        strengths.append(f"{must_have_count} must-have skill")
    
    if groups:
        group_names = []
        group_map = {
            "nlp_retrieval": "NLP/retrieval",
            "ml_engineering": "ML engineering",
            "embeddings_vectors": "embeddings/vectors",
            "llm_finetuning": "LLM fine-tuning",
            "data_engineering": "data engineering",
            "software_engineering": "software engineering",
        }
        for g in list(groups)[:3]:
            group_names.append(group_map.get(g, g))
        strengths.append(f"covers {', '.join(group_names)}")
    
    # Career strengths
    if career_result["has_ai_work"]:
        strengths.append("AI/ML work evidenced in career history")
    
    if career_result["title_score"] >= 0.9:
        strengths.append("highly relevant current title")
    elif career_result["title_score"] >= 0.5:
        strengths.append("relevant engineering title")
    
    # Behavioral strengths
    response_rate = signals.get("recruiter_response_rate", 0)
    if response_rate >= 0.5:
        strengths.append(f"strong recruiter engagement ({response_rate:.0%} response rate)")
    
    if signals.get("open_to_work_flag", False):
        strengths.append("open to work")
    
    notice = signals.get("notice_period_days", 90)
    if notice <= 30:
        strengths.append(f"{notice}d notice period")
    
    # ---- Part 3: Concerns ----
    concerns = []
    
    if honeypot["is_honeypot"]:
        concerns.append("profile inconsistencies detected")
    
    if career_result["consulting_only"]:
        concerns.append("consulting-only career background")
    
    if career_result["title_score"] <= 0.1:
        concerns.append(f"non-technical title ({title})")
    
    if response_rate < 0.2:
        concerns.append(f"low recruiter response rate ({response_rate:.0%})")
    
    if notice > 90:
        concerns.append(f"long notice period ({notice}d)")
    
    if yoe < 3:
        concerns.append("limited experience for senior role")
    
    github = signals.get("github_activity_score", -1)
    
    # ---- Assemble reasoning ----
    reason = parts[0]
    
    if strengths:
        reason += "; " + "; ".join(strengths[:3])
    
    if concerns:
        reason += ". Concerns: " + "; ".join(concerns[:2])
    
    # Location note
    if country and country.lower() != "india":
        reason += f". Based in {location}, {country}"
    elif location:
        reason += f". {location}"
    
    # Truncate to reasonable length (the spec samples 10 random rows)
    if len(reason) > 300:
        reason = reason[:297] + "..."
    
    return reason
