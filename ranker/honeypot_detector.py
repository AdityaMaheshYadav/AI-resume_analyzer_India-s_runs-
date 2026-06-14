"""
Honeypot Detector — Identify candidates with impossible/contradictory profiles.

The dataset contains ~80 honeypot candidates with subtly impossible profiles.
Examples from the spec:
- "8 years of experience at a company founded 3 years ago"
- "expert proficiency in 10 skills with 0 years used"
- Mismatched titles and descriptions

If >10% of our top-100 are honeypots, we are DISQUALIFIED.
This module catches them before they enter the ranking.
"""

from datetime import datetime, date


def detect_honeypot(candidate: dict) -> dict:
    """
    Check a candidate for honeypot indicators.
    
    Returns:
        dict with:
        - is_honeypot: bool
        - confidence: float (0-1)
        - reasons: list of strings explaining why
    """
    reasons = []
    suspicion_score = 0.0
    
    profile = candidate.get("profile", {})
    career = candidate.get("career_history", [])
    skills = candidate.get("skills", [])
    education = candidate.get("education", [])
    signals = candidate.get("redrob_signals", {})
    
    # ---- Check 1: Expert skills with zero duration or endorsements ----
    expert_no_proof = 0
    for skill in skills:
        prof = skill.get("proficiency", "")
        endorse = skill.get("endorsements", 0)
        duration = skill.get("duration_months", 0)
        
        if prof in ("expert", "advanced") and endorse == 0 and duration <= 2:
            expert_no_proof += 1
    
    if expert_no_proof >= 5:
        reasons.append(f"{expert_no_proof} expert/advanced skills with 0 endorsements and <=2 months")
        suspicion_score += 0.4
    elif expert_no_proof >= 3:
        suspicion_score += 0.2
    
    # ---- Check 2: Title-description mismatch ----
    for job in career:
        title = (job.get("title", "") or "").lower()
        desc = (job.get("description", "") or "").lower()
        
        # Marketing Manager describing mechanical engineering work
        title_domain = _get_domain(title)
        desc_domain = _get_domain(desc)
        
        if title_domain and desc_domain and title_domain != desc_domain:
            reasons.append(f"Title '{job.get('title')}' mismatches description domain")
            suspicion_score += 0.25
    
    # ---- Check 3: Experience duration impossibilities ----
    total_yrs = profile.get("years_of_experience", 0)
    for job in career:
        duration = job.get("duration_months", 0)
        start = job.get("start_date", "")
        end = job.get("end_date", "")
        
        if start and end:
            try:
                start_dt = datetime.strptime(start, "%Y-%m-%d")
                end_dt = datetime.strptime(end, "%Y-%m-%d")
                actual_months = (end_dt.year - start_dt.year) * 12 + (end_dt.month - start_dt.month)
                
                # If declared duration differs wildly from actual date range
                if abs(actual_months - duration) > 12:
                    reasons.append(f"Duration mismatch: says {duration}mo but dates span {actual_months}mo")
                    suspicion_score += 0.2
            except (ValueError, TypeError):
                pass
    
    # ---- Check 4: Headline/title mismatch with current role ----
    headline = (profile.get("headline", "") or "").lower()
    current_title = (profile.get("current_title", "") or "").lower()
    
    # If headline says "Backend Engineer" but current_title says "HR Manager"
    headline_domain = _get_domain(headline)
    title_domain = _get_domain(current_title)
    
    if headline_domain and title_domain and headline_domain != title_domain:
        # This one is subtle — might be transitioning
        suspicion_score += 0.1
    
    # ---- Check 5: Summary contradicts career ----
    summary = (profile.get("summary", "") or "").lower()
    summary_domain = _get_domain(summary)
    
    # If summary talks about "marketing manager" but they list AI/ML skills
    ai_skill_count = sum(
        1 for s in skills 
        if any(kw in s.get("name", "").lower() for kw in [
            "ml", "ai", "deep learning", "nlp", "pytorch", "tensorflow",
            "bert", "gpt", "llm", "neural", "embedding"
        ])
    )
    
    if current_title in ["marketing manager", "hr manager", "accountant", 
                          "sales executive", "graphic designer", "customer support",
                          "civil engineer", "mechanical engineer", "operations manager",
                          "content writer", "project manager"]:
        if ai_skill_count >= 6:
            # Non-tech title with many AI skills is suspicious
            reasons.append(f"Non-tech title '{current_title}' with {ai_skill_count} AI skills")
            suspicion_score += 0.3
    
    # ---- Check 6: Skill assessment contradicts proficiency ----
    assessment_scores = signals.get("skill_assessment_scores", {})
    for skill in skills:
        name = skill.get("name", "")
        prof = skill.get("proficiency", "")
        if name in assessment_scores:
            score = assessment_scores[name]
            # "Expert" with assessment score < 30 is suspicious
            if prof == "expert" and score < 30:
                reasons.append(f"Expert in '{name}' but scored {score}/100 on assessment")
                suspicion_score += 0.15
    
    # ---- Check 7: Impossible education timelines ----
    for edu in education:
        start_yr = edu.get("start_year", 0)
        end_yr = edu.get("end_year", 0)
        degree = (edu.get("degree", "") or "").lower()
        
        if start_yr and end_yr:
            dur = end_yr - start_yr
            # PhD in 1 year or B.Tech in 1 year
            if "ph.d" in degree or "phd" in degree:
                if dur < 2:
                    reasons.append(f"PhD completed in {dur} years")
                    suspicion_score += 0.2
            elif "b.tech" in degree or "b.e" in degree or "b.sc" in degree:
                if dur < 2:
                    reasons.append(f"Bachelor's completed in {dur} years")
                    suspicion_score += 0.2
    
    # ---- Determine verdict ----
    is_honeypot = suspicion_score >= 0.5
    confidence = min(suspicion_score, 1.0)
    
    return {
        "is_honeypot": is_honeypot,
        "confidence": confidence,
        "reasons": reasons,
    }


def _get_domain(text: str) -> str | None:
    """
    Heuristically categorize text into a professional domain.
    Returns a domain string or None if unclear.
    """
    text = text.lower()
    
    tech_keywords = {"software", "backend", "frontend", "full stack", "devops", 
                     "data engineer", "ml engineer", "ai engineer", "developer",
                     "programmer", "sre", "cloud engineer"}
    ai_keywords = {"ai", "ml", "machine learning", "deep learning", "nlp", 
                   "data scientist", "research engineer", "applied scientist"}
    marketing_keywords = {"marketing", "brand", "seo", "content", "social media",
                         "digital marketing", "advertising"}
    hr_keywords = {"hr", "human resources", "recruitment", "talent", "people ops"}
    finance_keywords = {"accountant", "accounting", "finance", "audit", "tax",
                       "financial"}
    engineering_keywords = {"mechanical", "civil", "electrical", "chemical",
                          "hardware", "manufacturing", "structural"}
    ops_keywords = {"operations", "logistics", "supply chain", "warehouse",
                   "fulfillment"}
    sales_keywords = {"sales", "business development", "account manager",
                     "revenue", "customer success"}
    design_keywords = {"graphic designer", "ui designer", "ux designer",
                      "visual design", "creative director", "art director"}
    support_keywords = {"customer support", "helpdesk", "support agent",
                       "technical support"}
    
    for domain, keywords in [
        ("tech", tech_keywords), ("ai", ai_keywords),
        ("marketing", marketing_keywords), ("hr", hr_keywords),
        ("finance", finance_keywords), ("engineering", engineering_keywords),
        ("ops", ops_keywords), ("sales", sales_keywords),
        ("design", design_keywords), ("support", support_keywords),
    ]:
        if any(kw in text for kw in keywords):
            return domain
    
    return None
