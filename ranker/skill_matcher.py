"""
Skill Matcher — Optimized fuzzy + semantic skill matching.

Performance-critical module. Key optimizations:
1. LRU cache on match_skill_to_jd() — same skills repeat across 100K candidates
2. Pre-built exact-match sets for O(1) lookups before expensive fuzzy
3. Pre-flattened keyword lists to reduce iteration
4. Tuple returns from cached function (hashable)
"""

from functools import lru_cache
from rapidfuzz import fuzz, process
from ranker.jd_config import (
    MUST_HAVE_SKILLS, NICE_TO_HAVE_SKILLS, CORE_SKILL_GROUPS,
)

# ============================================================================
# Pre-compute lookup structures at module load (once)
# ============================================================================
_MUST_HAVE_SET = frozenset(MUST_HAVE_SKILLS)
_NICE_TO_HAVE_SET = frozenset(NICE_TO_HAVE_SKILLS)

# Pre-flatten all group keywords into a single lookup: keyword -> (group_name, weight)
_KEYWORD_TO_GROUP = {}
for _gname, _ginfo in CORE_SKILL_GROUPS.items():
    for _kw in _ginfo["keywords"]:
        _KEYWORD_TO_GROUP[_kw] = (_gname, _ginfo["weight"])

# All group keywords as a flat list for fuzzy matching
_ALL_GROUP_KEYWORDS = list(_KEYWORD_TO_GROUP.keys())

# Proficiency trust lookup
_PROF_TRUST = {"expert": 0.4, "advanced": 0.3, "intermediate": 0.2, "beginner": 0.1}


def compute_skill_trust(skill: dict, assessment_scores: dict) -> float:
    """
    Compute trust multiplier (0.05-1.0) for a skill.
    Penalizes keyword stuffing (expert + 0 endorsements + 0 duration).
    """
    name = skill.get("name", "")
    proficiency = skill.get("proficiency", "beginner")
    endorsements = skill.get("endorsements", 0)
    duration_months = skill.get("duration_months", 0)

    prof_trust = _PROF_TRUST.get(proficiency, 0.1)
    endorse_trust = min(endorsements / 50.0, 1.0) * 0.2
    duration_trust = min(duration_months / 48.0, 1.0) * 0.2

    assessment_score = assessment_scores.get(name, -1)
    assess_trust = (assessment_score / 100.0) * 0.3 if assessment_score >= 0 else 0.0

    stuffing_penalty = -0.2 if (proficiency in ("expert", "advanced") and endorsements == 0 and duration_months <= 3) else 0.0

    return max(0.05, min(1.0, prof_trust + endorse_trust + duration_trust + assess_trust + stuffing_penalty))


@lru_cache(maxsize=8192)
def match_skill_to_jd(skill_name: str) -> tuple:
    """
    Match a skill name against JD requirements. Cached for performance.

    Returns tuple: (matched, match_type, group_name, group_weight, match_score)
    Using tuple instead of dict for hashability and speed.
    """
    name_lower = skill_name.strip().lower()
    if not name_lower:
        return (False, None, None, 0.0, 0.0)

    # --- 1. Must-have: exact/substring check (O(n), but set-backed) ---
    if name_lower in _MUST_HAVE_SET:
        return (True, "must_have", None, 1.0, 100.0)

    for mh in MUST_HAVE_SKILLS:
        if name_lower in mh or mh in name_lower:
            return (True, "must_have", None, 1.0, 100.0)

    # --- 2. Nice-to-have: exact/substring ---
    if name_lower in _NICE_TO_HAVE_SET:
        return (True, "nice_to_have", None, 0.5, 100.0)

    for nth in NICE_TO_HAVE_SKILLS:
        if name_lower in nth or nth in name_lower:
            return (True, "nice_to_have", None, 0.5, 100.0)

    # --- 3. Core group: exact/substring via flat lookup ---
    if name_lower in _KEYWORD_TO_GROUP:
        gname, gweight = _KEYWORD_TO_GROUP[name_lower]
        return (True, "core_group", gname, gweight, 95.0)

    for kw, (gname, gweight) in _KEYWORD_TO_GROUP.items():
        if name_lower in kw or kw in name_lower:
            return (True, "core_group", gname, gweight, 95.0)

    # --- 4. Fuzzy matching (expensive — only for cache misses) ---
    threshold = 75.0

    # Fuzzy against must-haves
    result = process.extractOne(name_lower, MUST_HAVE_SKILLS, scorer=fuzz.token_sort_ratio)
    if result and result[1] >= threshold:
        return (True, "must_have", None, 1.0, result[1])

    # Fuzzy against nice-to-haves
    result = process.extractOne(name_lower, NICE_TO_HAVE_SKILLS, scorer=fuzz.token_sort_ratio)
    if result and result[1] >= threshold:
        return (True, "nice_to_have", None, 0.5, result[1])

    # Fuzzy against ALL group keywords at once (single call instead of 6)
    result = process.extractOne(name_lower, _ALL_GROUP_KEYWORDS, scorer=fuzz.token_sort_ratio)
    if result and result[1] >= threshold:
        matched_kw = result[0]
        gname, gweight = _KEYWORD_TO_GROUP[matched_kw]
        return (True, "core_group", gname, gweight, result[1])

    return (False, None, None, 0.0, 0.0)


def score_candidate_skills(skills: list, assessment_scores: dict) -> dict:
    """
    Score a candidate's entire skill set against the JD.
    """
    if not skills:
        return {
            "total_score": 0.0, "must_have_count": 0,
            "nice_to_have_count": 0, "core_groups_covered": set(),
            "matched_skills": [], "avg_trust": 0.0,
        }

    matched_skills = []
    must_have_count = 0
    nice_to_have_count = 0
    core_groups_covered = set()
    total_weighted_score = 0.0
    total_trust = 0.0

    for skill in skills:
        name = skill.get("name", "")
        trust = compute_skill_trust(skill, assessment_scores)
        # Cached tuple return
        matched, match_type, group_name, group_weight, match_score = match_skill_to_jd(name)

        if matched:
            weighted = (match_score / 100.0) * group_weight * trust
            total_weighted_score += weighted
            total_trust += trust

            if match_type == "must_have":
                must_have_count += 1
            elif match_type == "nice_to_have":
                nice_to_have_count += 1

            if group_name:
                core_groups_covered.add(group_name)

            matched_skills.append({
                "name": name, "trust": trust,
                "match_type": match_type,
                "group": group_name,
                "weighted_score": weighted,
            })

    max_possible = max(len(matched_skills), 1)
    normalized_score = min(total_weighted_score / max_possible, 1.0)
    group_bonus = len(core_groups_covered) / len(CORE_SKILL_GROUPS) * 0.2
    must_have_bonus = min(must_have_count / 4.0, 1.0) * 0.3
    final_score = min(normalized_score + group_bonus + must_have_bonus, 1.0)
    avg_trust = total_trust / max(len(matched_skills), 1)

    return {
        "total_score": final_score,
        "must_have_count": must_have_count,
        "nice_to_have_count": nice_to_have_count,
        "core_groups_covered": core_groups_covered,
        "matched_skills": matched_skills,
        "avg_trust": avg_trust,
    }
