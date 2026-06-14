"""
Signal Processor — Normalize and score Redrob behavioral signals.

Behavioral signals are critical because they tell us whether a candidate
is actually reachable and hirable, beyond what their profile says.
The JD explicitly says: "A perfect-on-paper candidate who hasn't logged in 
for 6 months and has a 5% recruiter response rate is, for hiring purposes, 
not actually available."
"""

from datetime import datetime, date


# Reference date for recency calculations
REFERENCE_DATE = datetime(2026, 6, 1)


def score_behavioral_signals(signals: dict) -> dict:
    """
    Score all behavioral signals into a composite engagement/hirability score.
    
    Returns:
        dict with:
        - total_score: float (0-1) — composite behavioral score
        - availability_score: float — how reachable/available they are
        - engagement_score: float — how active/engaged they are
        - credibility_score: float — how trustworthy their profile is
        - components: dict — individual signal scores for reasoning
    """
    components = {}
    
    # ---- AVAILABILITY SIGNALS (is this person actually hirable?) ----
    
    # Open to work (strong positive signal)
    open_to_work = signals.get("open_to_work_flag", False)
    components["open_to_work"] = 1.0 if open_to_work else 0.3
    
    # Recency of activity
    last_active = signals.get("last_active_date", "")
    if last_active:
        try:
            last_dt = datetime.strptime(last_active, "%Y-%m-%d")
            days_since = (REFERENCE_DATE - last_dt).days
            if days_since <= 7:
                components["recency"] = 1.0
            elif days_since <= 30:
                components["recency"] = 0.9
            elif days_since <= 90:
                components["recency"] = 0.6
            elif days_since <= 180:
                components["recency"] = 0.3
            else:
                components["recency"] = 0.1  # "hasn't logged in for 6 months"
        except ValueError:
            components["recency"] = 0.5
    else:
        components["recency"] = 0.3
    
    # Recruiter response rate (critical — JD mentions "5% response rate")
    response_rate = signals.get("recruiter_response_rate", 0)
    if response_rate >= 0.7:
        components["response_rate"] = 1.0
    elif response_rate >= 0.5:
        components["response_rate"] = 0.8
    elif response_rate >= 0.3:
        components["response_rate"] = 0.5
    elif response_rate >= 0.1:
        components["response_rate"] = 0.3
    else:
        components["response_rate"] = 0.1  # Ghost risk
    
    # Average response time
    avg_response = signals.get("avg_response_time_hours", 999)
    if avg_response <= 12:
        components["response_speed"] = 1.0
    elif avg_response <= 24:
        components["response_speed"] = 0.9
    elif avg_response <= 48:
        components["response_speed"] = 0.7
    elif avg_response <= 96:
        components["response_speed"] = 0.4
    else:
        components["response_speed"] = 0.2
    
    # Notice period (JD says "We'd love sub-30-day notice")
    notice = signals.get("notice_period_days", 90)
    if notice <= 15:
        components["notice_period"] = 1.0
    elif notice <= 30:
        components["notice_period"] = 0.9  # Ideal per JD
    elif notice <= 60:
        components["notice_period"] = 0.6
    elif notice <= 90:
        components["notice_period"] = 0.4
    else:
        components["notice_period"] = 0.2  # 120-180 days = hard to hire
    
    # Willing to relocate (JD prefers Pune/Noida)
    relocate = signals.get("willing_to_relocate", False)
    components["relocate"] = 0.8 if relocate else 0.5
    
    # Work mode preference alignment
    pref_mode = signals.get("preferred_work_mode", "")
    if pref_mode in ("hybrid", "flexible"):
        components["work_mode"] = 1.0  # Perfect match
    elif pref_mode == "onsite":
        components["work_mode"] = 0.8  # Fine, we have offices
    elif pref_mode == "remote":
        components["work_mode"] = 0.6  # Acceptable but not ideal
    else:
        components["work_mode"] = 0.5
    
    # ---- ENGAGEMENT SIGNALS (is this person active and serious?) ----
    
    # Interview completion rate
    interview_rate = signals.get("interview_completion_rate", 0)
    if interview_rate >= 0.8:
        components["interview_completion"] = 1.0
    elif interview_rate >= 0.6:
        components["interview_completion"] = 0.7
    elif interview_rate >= 0.4:
        components["interview_completion"] = 0.4
    else:
        components["interview_completion"] = 0.2
    
    # Offer acceptance rate
    offer_rate = signals.get("offer_acceptance_rate", -1)
    if offer_rate < 0:
        components["offer_acceptance"] = 0.5  # No history, neutral
    elif offer_rate >= 0.7:
        components["offer_acceptance"] = 1.0
    elif offer_rate >= 0.4:
        components["offer_acceptance"] = 0.6
    else:
        components["offer_acceptance"] = 0.3  # Serial rejector
    
    # Applications submitted (shows active job seeking)
    apps = signals.get("applications_submitted_30d", 0)
    if 1 <= apps <= 5:
        components["applications"] = 0.9  # Active but selective
    elif apps == 0:
        components["applications"] = 0.4  # Passive
    elif apps <= 10:
        components["applications"] = 0.7
    else:
        components["applications"] = 0.5  # Spray and pray
    
    # Saved by recruiters (market validation)
    saved = signals.get("saved_by_recruiters_30d", 0)
    components["recruiter_interest"] = min(saved / 15.0, 1.0)
    
    # Profile views (market visibility)
    views = signals.get("profile_views_received_30d", 0)
    components["market_visibility"] = min(views / 30.0, 1.0)
    
    # GitHub activity (JD values production code)
    github = signals.get("github_activity_score", -1)
    if github < 0:
        components["github"] = 0.3  # No GitHub linked — neutral-low
    elif github >= 60:
        components["github"] = 1.0
    elif github >= 30:
        components["github"] = 0.7
    elif github >= 10:
        components["github"] = 0.4
    else:
        components["github"] = 0.2
    
    # ---- CREDIBILITY SIGNALS ----
    
    # Profile completeness
    completeness = signals.get("profile_completeness_score", 0)
    components["completeness"] = completeness / 100.0
    
    # Verification signals
    verified_email = signals.get("verified_email", False)
    verified_phone = signals.get("verified_phone", False)
    linkedin = signals.get("linkedin_connected", False)
    verification_score = sum([
        0.4 if verified_email else 0,
        0.3 if verified_phone else 0,
        0.3 if linkedin else 0,
    ])
    components["verification"] = verification_score
    
    # ---- COMPOSITE SCORES ----
    availability_score = (
        components["open_to_work"] * 0.2 +
        components["recency"] * 0.25 +
        components["response_rate"] * 0.25 +
        components["notice_period"] * 0.15 +
        components["response_speed"] * 0.15
    )
    
    engagement_score = (
        components["interview_completion"] * 0.25 +
        components["offer_acceptance"] * 0.15 +
        components["applications"] * 0.15 +
        components["recruiter_interest"] * 0.15 +
        components["market_visibility"] * 0.1 +
        components["github"] * 0.2
    )
    
    credibility_score = (
        components["completeness"] * 0.5 +
        components["verification"] * 0.5
    )
    
    # Final composite behavioral score
    total_score = (
        availability_score * 0.45 +
        engagement_score * 0.35 +
        credibility_score * 0.20
    )
    
    return {
        "total_score": total_score,
        "availability_score": availability_score,
        "engagement_score": engagement_score,
        "credibility_score": credibility_score,
        "components": components,
    }
