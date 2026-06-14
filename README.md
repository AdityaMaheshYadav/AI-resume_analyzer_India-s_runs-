# 🧠 Redrob AI Ranker — Intelligent Candidate Discovery & Ranking Engine

[![Python Version](https://img.shields.io/badge/python-3.8%20%7C%203.9%20%7C%203.10%20%7C%203.11-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Hackathon](https://img.shields.io/badge/hackathon-India%20Runs%202026-orange.svg)](https://indiaruns.dev/)

> **A multi-signal candidate ranking engine that goes beyond keyword matching to semantically understand job requirements, detect gaming patterns, and produce a fully explainable, high-relevance ranked shortlist of candidates.**

Developed for **India Runs 2026 — Track 01: Data & AI Challenge**, this project scores and ranks a pool of **100,000 candidates** for the role of **Senior AI Engineer** at Redrob AI, producing a precise, rule-compliant top-100 `submission.csv` in **under 40 seconds on CPU**.

---

## 🎯 Core Philosophy & Strategy

The Job Description (JD) explicitly warns: 
> *"The right answer is not to find candidates whose skills section contains the most AI keywords. A candidate who has all the AI keywords but whose title is 'Marketing Manager' is not a fit."*

Our engine addresses this requirement through a **multi-signal, trust-weighted ranking model**:

1. **Anti-Keyword-Stuffing Trust Scoring:** Skills are not taken at face value. Each skill's weight is scaled by a trust score derived from endorsements, experience duration, and verified skill assessment scores. "Expert" skills with zero months and zero endorsements are penalized.
2. **Career Description Analysis:** The engine parses the candidate's career history descriptions to search for concrete evidence of AI/ML work rather than relying solely on resume titles or keyword checklists.
3. **Behavioral Signal Integration:** Incorporates 23 independent recruiter-activity signals (e.g., recruiter response rate, interview completion history, profile recency) to evaluate candidate availability and intent.
4. **7-Stage Honeypot Filtering:** Detects and heavily penalizes synthetic or impossible profiles (e.g., candidate with 25 years of experience but a graduation date of 2020, or expert-level skills with zero duration/endorsements).

---

## 🏗️ Scoring Architecture & Weights

The final ranking score is computed via a weighted aggregation of six independent component scores:

$$\text{Final Score} = \left( \sum_{i} w_i \times S_i \right) \times \text{Honeypot Penalty}$$

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           SCORING COMPONENTS                            │
├──────────────────────────────┬────────┬─────────────────────────────────┤
│ Component                    │ Weight │ Description                     │
├──────────────────────────────┼────────┼─────────────────────────────────┤
│ 1. Skills Match              │  35%   │ Fuzzy & group match, trust wt.  │
│ 2. Career & Title Alignment  │  25%   │ Title relevance, description AI │
│ 3. Behavioral Signals        │  20%   │ Intent, response, credibility   │
│ 4. Experience Fit            │  10%   │ Years of experience sweet-spot  │
│ 5. Education Relevance       │   5%   │ Tier, field of study, degree    │
│ 6. Extras (Location/Salary)  │   5%   │ Location, certs, compensation   │
└──────────────────────────────┴────────┴─────────────────────────────────┘
```

### 🛡️ Honeypot & Integrity Checks
Candidates must pass **7 strict integrity checks** implemented in [honeypot_detector.py](file:///c:/Users/Harshwardhan%20Sharma/Desktop/india%20runs/ranker/honeypot_detector.py):
1. **Impossible Durations:** Total career duration exceeds age or physical limits.
2. **Title-Description Mismatch:** Resume description contains no overlap with the title domain.
3. **Expert Skills without Proof:** Skills marked as expert with zero endorsements, duration, and assessment history.
4. **Headline/Title Contradictions:** Profiling flags inconsistent current roles.
5. **Timeline Anomalies:** Graduation date overlapping with full-time senior roles.
6. **Assessment Contradictions:** Standard test scores that conflict with self-proclaimed expertise.
7. **Impossible Education Timelines:** Degrees completed in unrealistic durations.

---

## ⚡ Performance Optimizations

Processing **100,000 candidates** using standard string comparisons and nested loops can take up to **10+ minutes**. We optimized this engine to complete in **~37 seconds** (a **16x speedup**) while maintaining 100% CPU utilization and 0% network reliance:

- **LRU Cache Indexing:** Used `@lru_cache` for skill matching ([skill_matcher.py](file:///c:/Users/Harshwardhan%20Sharma/Desktop/india%20runs/ranker/skill_matcher.py)) and title matching ([scorer.py](file:///c:/Users/Harshwardhan%20Sharma/Desktop/india%20runs/ranker/scorer.py)). Since the same skills and titles repeat across thousands of candidates, caching hits exceed 95%, bypassing expensive fuzzy matching.
- **Multiprocessing with Batched Workers:** Utilized a worker pool (`multiprocessing.Pool`) to score candidates in parallel across available CPU cores. Instead of sending individual candidates to workers (high IPC overhead), candidates are chunked into large batches (~3125 candidates per batch) and processed in a single IPC cycle.
- **Pre-computed Hash Lookups:** Flattened core skill groups and requirements into set-based lookup maps for $O(1)$ exact matches before falling back to fuzzy matching algorithms.

---

## 📁 Repository Structure

```
├── rank.py                      # Main entrypoint CLI — runs parallel ranking
├── app.py                       # Interactive Streamlit Demo UI & Sandbox
├── requirements.txt             # Project dependencies
├── submission_metadata.yaml     # Hackathon team & submission metadata
├── validate_submission.py       # Official verification script
├── candidates.jsonl             # Full candidate dataset (ignored in git)
├── sample_candidates.json       # 50-candidate sample for rapid testing
├── candidate_schema.json        # Data schema definitions
├── ranker/                      # Modular ranking library
│   ├── __init__.py
│   ├── jd_config.py             # Target JD definitions and parameters
│   ├── skill_matcher.py         # Trust-weighted skill matching
│   ├── signal_processor.py      # 23-signal behavioral scorer
│   ├── honeypot_detector.py     # 7-check integrity and honeypot filter
│   ├── scorer.py                # Multi-component scoring aggregator
│   └── reasoning.py             # Human-readable reasoning generator
└── README.md                    # This file
```

---

## 🚀 Local Offline Setup Guide

This project is built to run fully local and **offline** without internet access once dependencies are installed.

### 1. Prerequisites
Ensure you have **Python 3.8+** installed.

### 2. Install Dependencies
Install all required libraries locally:
```bash
pip install -r requirements.txt
```

### 3. Generate Submission CSV
Run the optimized candidate discovery engine on the full candidate dataset:
```bash
# Formats output as submission.csv
python rank.py --candidates candidates.jsonl --out submission.csv
```
*Expected execution time: ~35–45 seconds on 8-core CPU.*

### 4. Run Verification
Verify that the generated `submission.csv` is fully compliant with the hackathon submission specifications (checks row count, column names, sorting, non-increasing scores, format, and tie-breakers):
```bash
python validate_submission.py submission.csv
```
*Expected Output: `Submission is valid.`*

### 5. Launch the Sandbox Interface (Streamlit UI)
Visualize and analyze ranking results interactively. You can browse individual score breakdowns, inspect skill match confidence levels, see why honeypots were flagged, and review generated candidate reasoning:
```bash
streamlit run app.py
```
Open the local URL (usually `http://localhost:8501`) in your browser to interact with the UI.

---

## 📝 Generated Reasoning Example
For each ranked candidate, the engine generates unique, data-backed reasoning explaining their score:
> *“Lead AI Engineer at Razorpay with 6.7 yrs exp; 8 must-have and 5 nice-to-have skills matched with high trust (0.92); strong behavioral signals (89% response rate, 30 days notice); tier-1 college education; local in Bangalore.”*

---

## 🤖 AI Tools & Data Declaration
* **AI Tool Usage:** Claude and GitHub Copilot were utilized during development for code structure suggestions, refactoring helper methods, and writing documentation.
* **Data Confidentiality:** No candidate data was transmitted to external servers, API endpoints, or LLM backends. All scoring, fuzzy matching, and reasoning generation are executed strictly locally on the user's host machine.

---

## 📄 License
This repository is licensed under the MIT License - see the LICENSE file for details.
