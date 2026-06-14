"""
Scorer — Multi-component candidate scoring engine.

This is the core ranking logic. It combines six scoring components:
1. Skills match (35%) — fuzzy + semantic + trust-weighted
2. Title & career alignment (25%) — role fit, industry, trajectory
3. Experience fit (10%) — years, sweet spot, recency
4. Behavioral signals (20%) — availability, engagement, credibility
5. Education (5%) — tier, field relevance, degree level
6. Extras (5%) — certs, location, salary alignment

The JD explicitly warns against pure keyword matching.
The "right answer" is about understanding the gap between what the JD says
and what the JD means.
"""

from functools import lru_cache
from rapidfuzz import fuzz
from ranker.jd_config import (
    EXPERIENCE_RANGE, EXPERIENCE_SOFT_MIN, EXPERIENCE_SOFT_MAX,
    PREFERRED_LOCATIONS, PREFERRED_COUNTRIES,
    HIGHLY_RELEVANT_TITLES, MODERATELY_RELEVANT_TITLES, IRRELEVANT_TITLES,
    CONSULTING_COMPANIES, HIGHLY_RELEVANT_INDUSTRIES, MODERATELY_RELEVANT_INDUSTRIES,
    RELEVANT_FIELDS, TIER_SCORES, DEGREE_SCORES,
    NOTICE_IDEAL_MAX, NOTICE_ACCEPTABLE_MAX,
    CORE_SKILL_GROUPS,
)
from ranker.skill_matcher import score_candidate_skills
from ranker.signal_processor import score_behavioral_signals
from ranker.honeypot_detector import detect_honeypot

# Pre-convert to tuples for LRU cache hashability
_HIGHLY_RELEVANT_TITLES = tuple(HIGHLY_RELEVANT_TITLES)
_MODERATELY_RELEVANT_TITLES = tuple(MODERATELY_RELEVANT_TITLES)
_IRRELEVANT_TITLES = tuple(IRRELEVANT_TITLES)


def _normalize(text: str) -> str:
    return (text or "").strip().lower()


@lru_cache(maxsize=4096)
def _match_title(title: str, title_list: tuple) -> float:
    """Match a title against a list using fuzzy matching. Returns best score 0-100. Cached."""
    title = _normalize(title)
    if not title:
        return 0.0
    best = 0.0
    for ref in title_list:
        score = fuzz.token_sort_ratio(title, ref)
        if score > best:
            best = score
    return best


def score_title_career(candidate: dict) -> dict:
    """
    Score the candidate's title and career trajectory against JD expectations.
    
    Key insights from JD:
    - "A candidate who has all the AI keywords but whose title is 'Marketing Manager' 
       is not a fit" — title matters!
    - Product company experience >> consulting-only experience
    - Relevant career history descriptions reveal actual work done
    - Title-chasing (switching every 1.5 years) is penalized
    """
    profile = candidate.get("profile", {})
    career = candidate.get("career_history", [])
    
    current_title = _normalize(profile.get("current_title", ""))
    current_industry = _normalize(profile.get("current_industry", ""))
    current_company = _normalize(profile.get("current_company", ""))
    
    # ---- Current title relevance ----
    high_match = _match_title(current_title, _HIGHLY_RELEVANT_TITLES)
    mod_match = _match_title(current_title, _MODERATELY_RELEVANT_TITLES)
    irr_match = _match_title(current_title, _IRRELEVANT_TITLES)
    
    if high_match >= 80:
        title_score = 1.0
    elif high_match >= 60:
        title_score = 0.8
    elif mod_match >= 80:
        title_score = 0.5
    elif mod_match >= 60:
        title_score = 0.4
    elif irr_match >= 80:
        title_score = 0.05  # Strong penalty for irrelevant titles
    else:
        title_score = 0.2  # Unknown title
    
    # ---- Career trajectory analysis ----
    has_product_company = False
    consulting_only = True
    relevant_career_months = 0
    total_career_months = 0
    job_hop_count = 0
    has_ai_work_in_description = False
    
    ai_desc_keywords = [
        "ml", "machine learning", "ai", "deep learning", "nlp",
        "embedding", "ranking", "search", "retrieval", "recommendation",
        "neural", "model", "training", "inference", "pipeline",
        "data science", "feature engineering", "bert", "transformer",
        "pytorch", "tensorflow", "vector", "semantic",
    ]
    
    for i, job in enumerate(career):
        company = _normalize(job.get("company", ""))
        title = _normalize(job.get("title", ""))
        industry = _normalize(job.get("industry", ""))
        desc = _normalize(job.get("description", ""))
        duration = job.get("duration_months", 0)
        company_size = job.get("company_size", "")
        
        total_career_months += duration
        
        # Check if any non-consulting company exists
        if company not in CONSULTING_COMPANIES:
            has_product_company = True
            consulting_only = False
        
        # Check for AI/ML work in descriptions (the REAL signal)
        desc_ai_hits = sum(1 for kw in ai_desc_keywords if kw in desc)
        if desc_ai_hits >= 3:
            has_ai_work_in_description = True
            relevant_career_months += duration
        
        # Check title relevance in career history
        if _match_title(title, _HIGHLY_RELEVANT_TITLES) >= 70:
            relevant_career_months += duration
        
        # Job hopping detection (< 18 months per role)
        if duration > 0 and duration < 18 and not job.get("is_current", False):
            job_hop_count += 1
    
    # Career relevance score
    if total_career_months > 0:
        career_relevance = min(relevant_career_months / total_career_months, 1.0)
    else:
        career_relevance = 0.0
    
    # Industry relevance
    if current_industry in HIGHLY_RELEVANT_INDUSTRIES:
        industry_score = 1.0
    elif current_industry in MODERATELY_RELEVANT_INDUSTRIES:
        industry_score = 0.6
    else:
        industry_score = 0.2
    
    # Consulting-only penalty
    consulting_penalty = 0.0
    if consulting_only and len(career) > 1:
        consulting_penalty = -0.25  # JD explicitly penalizes this
    
    # Job hopping penalty
    hop_penalty = 0.0
    if len(career) >= 3 and job_hop_count >= 2:
        hop_penalty = -0.1  # "Title-chasers" penalty
    
    # AI work in descriptions bonus
    desc_bonus = 0.3 if has_ai_work_in_description else 0.0
    
    # Composite career score
    career_score = (
        title_score * 0.35 +
        career_relevance * 0.25 +
        industry_score * 0.15 +
        desc_bonus * 0.25 +
        consulting_penalty +
        hop_penalty
    )
    career_score = max(0.0, min(1.0, career_score))
    
    return {
        "total_score": career_score,
        "title_score": title_score,
        "career_relevance": career_relevance,
        "industry_score": industry_score,
        "consulting_only": consulting_only,
        "has_ai_work": has_ai_work_in_description,
        "job_hop_count": job_hop_count,
    }


def score_experience(candidate: dict) -> dict:
    """
    Score the candidate's experience level against JD requirements (5-9 years).
    """
    yoe = candidate.get("profile", {}).get("years_of_experience", 0)
    
    min_ideal, max_ideal = EXPERIENCE_RANGE
    
    if min_ideal <= yoe <= max_ideal:
        # Perfect range
        exp_score = 1.0
    elif EXPERIENCE_SOFT_MIN <= yoe < min_ideal:
        # Below ideal but acceptable
        exp_score = 0.7 + 0.3 * ((yoe - EXPERIENCE_SOFT_MIN) / (min_ideal - EXPERIENCE_SOFT_MIN))
    elif max_ideal < yoe <= EXPERIENCE_SOFT_MAX:
        # Above ideal but acceptable
        exp_score = 1.0 - 0.3 * ((yoe - max_ideal) / (EXPERIENCE_SOFT_MAX - max_ideal))
    elif yoe < EXPERIENCE_SOFT_MIN:
        # Too junior
        exp_score = max(0.1, yoe / EXPERIENCE_SOFT_MIN * 0.5)
    else:
        # Too senior
        exp_score = max(0.2, 0.7 - 0.05 * (yoe - EXPERIENCE_SOFT_MAX))
    
    return {
        "total_score": max(0.0, min(1.0, exp_score)),
        "years": yoe,
    }


def score_education(candidate: dict) -> dict:
    """
    Score education based on institution tier, field relevance, and degree level.
    Weight is low (5%) because the JD cares more about what you've built.
    """
    education = candidate.get("education", [])
    
    if not education:
        return {"total_score": 0.3, "best_tier": "unknown", "field_match": False}
    
    best_score = 0.0
    best_tier = "unknown"
    field_match = False
    
    for edu in education:
        tier = edu.get("tier", "unknown")
        field = _normalize(edu.get("field_of_study", ""))
        degree = _normalize(edu.get("degree", ""))
        
        tier_score = TIER_SCORES.get(tier, 0.3)
        
        # Field relevance
        field_relevant = any(rf in field for rf in RELEVANT_FIELDS)
        field_bonus = 0.3 if field_relevant else 0.0
        if field_relevant:
            field_match = True
        
        # Degree level
        degree_score = 0.5  # Default
        for deg_key, deg_val in DEGREE_SCORES.items():
            if deg_key in degree:
                degree_score = deg_val
                break
        
        edu_score = tier_score * 0.4 + field_bonus + degree_score * 0.3
        
        if edu_score > best_score:
            best_score = edu_score
            best_tier = tier
    
    return {
        "total_score": min(1.0, best_score),
        "best_tier": best_tier,
        "field_match": field_match,
    }


def score_extras(candidate: dict) -> dict:
    """
    Score additional signals: location, certifications, salary alignment.
    """
    profile = candidate.get("profile", {})
    signals = candidate.get("redrob_signals", {})
    certs = candidate.get("certifications", [])
    
    # Location match
    location = _normalize(profile.get("location", ""))
    country = _normalize(profile.get("country", ""))
    
    location_score = 0.3  # Default
    if country in PREFERRED_COUNTRIES:
        location_score = 0.6
        for loc in PREFERRED_LOCATIONS:
            if loc in location:
                location_score = 1.0
                break
    elif country in ("usa", "uk", "canada", "australia", "germany"):
        location_score = 0.2  # Outside India, JD says "case-by-case"
    
    # Willingness to relocate boosts non-preferred locations
    if signals.get("willing_to_relocate", False) and location_score < 0.8:
        location_score = min(location_score + 0.2, 0.9)
    
    # Relevant certifications
    cert_score = 0.0
    relevant_cert_keywords = [
        "aws", "gcp", "azure", "ml", "machine learning", "ai",
        "tensorflow", "pytorch", "deep learning", "data science",
        "nlp", "cloud", "kubernetes",
    ]
    for cert in certs:
        cert_name = _normalize(cert.get("name", ""))
        if any(kw in cert_name for kw in relevant_cert_keywords):
            cert_score += 0.2
    cert_score = min(cert_score, 0.5)
    
    # Salary alignment (crude check — JD doesn't specify exact range)
    # For a Senior AI Engineer in India, expected: 25-60 LPA
    salary = signals.get("expected_salary_range_inr_lpa", {})
    salary_min = salary.get("min", 0)
    salary_max = salary.get("max", 0)
    
    if 20 <= salary_min <= 80 and salary_max <= 100:
        salary_score = 0.8
    elif salary_min > 0:
        salary_score = 0.5
    else:
        salary_score = 0.4
    
    total = (
        location_score * 0.4 +
        cert_score * 0.3 +
        salary_score * 0.3
    )
    
    return {
        "total_score": min(1.0, total),
        "location_score": location_score,
        "cert_score": cert_score,
        "salary_score": salary_score,
    }


def score_candidate(candidate: dict) -> dict:
    """
    Compute the full composite score for a single candidate.
    
    Architecture:
    - Skills (35%): What the candidate actually knows, trust-weighted
    - Title/Career (25%): Role fit, trajectory, industry
    - Behavioral (20%): Availability, engagement, credibility
    - Experience (10%): Years of experience sweet spot
    - Education (5%): Tier, field, degree
    - Extras (5%): Location, certs, salary
    
    The final score is further modified by:
    - Honeypot detection penalty (can reduce to 0)
    - Consulting-only career penalty (already in career score)
    """
    signals = candidate.get("redrob_signals", {})
    assessment_scores = signals.get("skill_assessment_scores", {})
    
    # Score each component
    skill_result = score_candidate_skills(
        candidate.get("skills", []), assessment_scores
    )
    career_result = score_title_career(candidate)
    experience_result = score_experience(candidate)
    behavioral_result = score_behavioral_signals(signals)
    education_result = score_education(candidate)
    extras_result = score_extras(candidate)
    
    # Honeypot detection
    honeypot_result = detect_honeypot(candidate)
    
    # Weighted composite
    raw_score = (
        skill_result["total_score"] * 0.35 +
        career_result["total_score"] * 0.25 +
        behavioral_result["total_score"] * 0.20 +
        experience_result["total_score"] * 0.10 +
        education_result["total_score"] * 0.05 +
        extras_result["total_score"] * 0.05
    )
    
    # Apply honeypot penalty
    if honeypot_result["is_honeypot"]:
        raw_score *= (1.0 - honeypot_result["confidence"])
        # Hard floor for strong honeypots
        if honeypot_result["confidence"] >= 0.7:
            raw_score = min(raw_score, 0.05)
    
    return {
        "candidate_id": candidate.get("candidate_id", ""),
        "final_score": round(raw_score, 6),
        "skills": skill_result,
        "career": career_result,
        "experience": experience_result,
        "behavioral": behavioral_result,
        "education": education_result,
        "extras": extras_result,
        "honeypot": honeypot_result,
    }
