"""
Redrob Intelligent Candidate Ranking — Demo UI

A Streamlit-based demo that lets users:
1. Upload or use the bundled candidate dataset
2. View the ranking results with detailed score breakdowns
3. Explore individual candidate profiles and why they ranked where they did

This serves as the required "sandbox" for the hackathon submission.
"""

import streamlit as st
import json
import csv
import io
import time
from pathlib import Path

from ranker.scorer import score_candidate
from ranker.reasoning import generate_reasoning

# ============================================================================
# Page config
# ============================================================================
st.set_page_config(
    page_title="Redrob AI Ranker — Intelligent Candidate Discovery",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================================
# Custom CSS for premium look
# ============================================================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem 2rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 2rem;
    }
    
    .main-header h1 {
        margin: 0;
        font-size: 2rem;
        font-weight: 700;
    }
    
    .main-header p {
        margin: 0.5rem 0 0 0;
        opacity: 0.9;
        font-size: 1.1rem;
    }
    
    .score-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 1.2rem;
        border-radius: 12px;
        text-align: center;
        border: 1px solid rgba(0,0,0,0.05);
    }
    
    .score-card.top {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    }
    
    .score-value {
        font-size: 2rem;
        font-weight: 700;
    }
    
    .score-label {
        font-size: 0.85rem;
        opacity: 0.8;
        margin-top: 0.3rem;
    }
    
    .candidate-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        transition: all 0.2s ease;
    }
    
    .candidate-card:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        border-color: #667eea;
    }
    
    .rank-badge {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
        display: inline-block;
    }
    
    .honeypot-badge {
        background: #ef4444;
        color: white;
        padding: 0.2rem 0.6rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.8rem;
    }
    
    .tag {
        display: inline-block;
        background: #eef2ff;
        color: #4f46e5;
        padding: 0.2rem 0.6rem;
        border-radius: 6px;
        font-size: 0.8rem;
        margin: 0.1rem;
    }
    
    .divider {
        border: none;
        height: 1px;
        background: linear-gradient(to right, transparent, #e5e7eb, transparent);
        margin: 1.5rem 0;
    }
    
    div[data-testid="stMetric"] {
        background: #f8fafc;
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        padding: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# Header
# ============================================================================
st.markdown("""
<div class="main-header">
    <h1>🧠 Redrob AI Ranker</h1>
    <p>Intelligent Candidate Discovery & Ranking Engine — Beyond Keywords</p>
</div>
""", unsafe_allow_html=True)

# ============================================================================
# Sidebar
# ============================================================================
with st.sidebar:
    st.markdown("### 📂 Data Source")
    
    data_source = st.radio(
        "Choose candidate data:",
        ["Sample candidates (50)", "Upload custom JSON/JSONL"],
        index=0,
    )
    
    candidates = None
    
    if data_source == "Sample candidates (50)":
        sample_path = Path("sample_candidates.json")
        if sample_path.exists():
            with open(sample_path, "r", encoding="utf-8") as f:
                candidates = json.load(f)
            st.success(f"Loaded {len(candidates)} candidates")
        else:
            st.error("sample_candidates.json not found in current directory")
    else:
        uploaded = st.file_uploader("Upload candidates file", type=["json", "jsonl"])
        if uploaded:
            content = uploaded.read().decode("utf-8")
            if uploaded.name.endswith(".jsonl"):
                candidates = [json.loads(line) for line in content.splitlines() if line.strip()]
            else:
                candidates = json.loads(content)
            st.success(f"Loaded {len(candidates)} candidates")
    
    st.markdown("---")
    st.markdown("### ⚙️ Settings")
    top_n = st.slider("Top N candidates to rank", 10, 100, 50)
    
    st.markdown("---")
    st.markdown("### 📊 Scoring Weights")
    st.markdown("""
    | Component | Weight |
    |-----------|--------|
    | Skills | 35% |
    | Career/Title | 25% |
    | Behavioral | 20% |
    | Experience | 10% |
    | Education | 5% |
    | Extras | 5% |
    """)
    
    st.markdown("---")
    st.markdown("### ℹ️ About")
    st.markdown("""
    This system ranks candidates for the **Senior AI Engineer** role at Redrob AI.
    
    It combines **6 scoring components** with:
    - 🔍 Fuzzy + semantic skill matching
    - 🛡️ Anti-keyword-stuffing trust scoring
    - 🍯 Honeypot detection (7 checks)
    - 📊 23 behavioral signal integration
    - 📝 Human-readable reasoning
    """)

# ============================================================================
# Main content
# ============================================================================
if candidates:
    if st.button("🚀 Run Ranking", type="primary", use_container_width=True):
        
        # Score all candidates
        progress = st.progress(0, text="Scoring candidates...")
        scored = []
        
        for i, cand in enumerate(candidates):
            result = score_candidate(cand)
            reasoning = generate_reasoning(cand, result)
            scored.append((cand, result, reasoning))
            progress.progress((i + 1) / len(candidates), text=f"Scoring {i+1}/{len(candidates)}...")
        
        # Sort
        scored.sort(key=lambda x: (-x[1]["final_score"], x[0]["candidate_id"]))
        scored = scored[:top_n]
        
        progress.empty()
        st.success(f"✅ Ranked {len(scored)} candidates successfully!")
        
        # Store in session state
        st.session_state["scored"] = scored
    
    if "scored" in st.session_state:
        scored = st.session_state["scored"]
        
        # ---- Summary metrics ----
        st.markdown("### 📊 Ranking Overview")
        
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("Total Ranked", len(scored))
        with col2:
            st.metric("Top Score", f"{scored[0][1]['final_score']:.4f}")
        with col3:
            st.metric("Bottom Score", f"{scored[-1][1]['final_score']:.4f}")
        with col4:
            honeypots = sum(1 for _, r, _ in scored if r["honeypot"]["is_honeypot"])
            st.metric("Honeypots Flagged", honeypots)
        with col5:
            avg_score = sum(r["final_score"] for _, r, _ in scored) / len(scored)
            st.metric("Avg Score", f"{avg_score:.4f}")
        
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        
        # ---- Tabs ----
        tab1, tab2, tab3 = st.tabs(["📋 Ranked List", "🔍 Candidate Detail", "📥 Export"])
        
        with tab1:
            # Build display table
            table_data = []
            for i, (cand, result, reasoning) in enumerate(scored):
                profile = cand.get("profile", {})
                signals = cand.get("redrob_signals", {})
                
                table_data.append({
                    "Rank": i + 1,
                    "Score": f"{result['final_score']:.4f}",
                    "ID": cand["candidate_id"],
                    "Title": profile.get("current_title", ""),
                    "Company": profile.get("current_company", ""),
                    "YoE": profile.get("years_of_experience", 0),
                    "Location": f"{profile.get('location', '')}, {profile.get('country', '')}",
                    "Skills Match": f"{result['skills']['total_score']:.2f}",
                    "Career": f"{result['career']['total_score']:.2f}",
                    "Behavioral": f"{result['behavioral']['total_score']:.2f}",
                    "🍯": "⚠️" if result["honeypot"]["is_honeypot"] else "✅",
                    "Reasoning": reasoning[:80] + "..." if len(reasoning) > 80 else reasoning,
                })
            
            st.dataframe(
                table_data,
                use_container_width=True,
                height=500,
            )
        
        with tab2:
            selected_rank = st.selectbox(
                "Select candidate by rank:",
                range(1, len(scored) + 1),
                format_func=lambda x: f"Rank #{x} — {scored[x-1][0]['candidate_id']} ({scored[x-1][0]['profile']['current_title']})"
            )
            
            if selected_rank:
                cand, result, reasoning = scored[selected_rank - 1]
                profile = cand.get("profile", {})
                signals = cand.get("redrob_signals", {})
                
                st.markdown(f"### Rank #{selected_rank}: {profile.get('anonymized_name', 'N/A')}")
                
                # Score breakdown
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Final Score", f"{result['final_score']:.4f}")
                with col2:
                    st.metric("Skills", f"{result['skills']['total_score']:.3f}")
                with col3:
                    st.metric("Career", f"{result['career']['total_score']:.3f}")
                with col4:
                    st.metric("Behavioral", f"{result['behavioral']['total_score']:.3f}")
                
                # Profile info
                st.markdown("#### 👤 Profile")
                pcol1, pcol2 = st.columns(2)
                with pcol1:
                    st.markdown(f"**Title:** {profile.get('current_title', 'N/A')}")
                    st.markdown(f"**Company:** {profile.get('current_company', 'N/A')}")
                    st.markdown(f"**Industry:** {profile.get('current_industry', 'N/A')}")
                    st.markdown(f"**Experience:** {profile.get('years_of_experience', 0):.1f} years")
                with pcol2:
                    st.markdown(f"**Location:** {profile.get('location', 'N/A')}, {profile.get('country', 'N/A')}")
                    st.markdown(f"**Open to Work:** {'✅' if signals.get('open_to_work_flag') else '❌'}")
                    st.markdown(f"**Notice Period:** {signals.get('notice_period_days', 'N/A')} days")
                    st.markdown(f"**Response Rate:** {signals.get('recruiter_response_rate', 0):.0%}")
                
                st.markdown(f"**Headline:** {profile.get('headline', 'N/A')}")
                st.markdown(f"**Summary:** {profile.get('summary', 'N/A')[:300]}...")
                
                # Reasoning
                st.markdown("#### 💡 Ranking Reasoning")
                st.info(reasoning)
                
                # Honeypot check
                if result["honeypot"]["is_honeypot"]:
                    st.error(f"🍯 **Honeypot Detected** (confidence: {result['honeypot']['confidence']:.0%})")
                    for r in result["honeypot"]["reasons"]:
                        st.markdown(f"- {r}")
                
                # Skills detail
                st.markdown("#### 🛠️ Skills Analysis")
                matched = result["skills"]["matched_skills"]
                if matched:
                    for sk in matched[:10]:
                        trust_bar = "🟩" * int(sk["trust"] * 5) + "⬜" * (5 - int(sk["trust"] * 5))
                        st.markdown(f"- **{sk['name']}** — {sk['match_type']} | Trust: {trust_bar} ({sk['trust']:.2f})")
                else:
                    st.markdown("_No JD-relevant skills matched._")
                
                # Career history
                st.markdown("#### 📈 Career History")
                for job in cand.get("career_history", []):
                    current = " 🟢 (current)" if job.get("is_current") else ""
                    st.markdown(f"- **{job['title']}** at {job['company']} ({job['duration_months']}mo){current}")
        
        with tab3:
            st.markdown("### 📥 Download Submission CSV")
            
            # Generate CSV
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["candidate_id", "rank", "score", "reasoning"])
            
            for i, (cand, result, reasoning) in enumerate(scored):
                score_val = result["final_score"]
                # Ensure non-increasing scores
                if i > 0:
                    prev_score = scored[i-1][1]["final_score"]
                    if score_val > prev_score:
                        score_val = prev_score
                
                writer.writerow([
                    cand["candidate_id"],
                    i + 1,
                    f"{score_val:.4f}",
                    reasoning,
                ])
            
            csv_content = output.getvalue()
            
            st.download_button(
                "⬇️ Download submission.csv",
                data=csv_content,
                file_name="submission.csv",
                mime="text/csv",
                use_container_width=True,
            )
            
            st.code(csv_content[:500] + "\n...", language="csv")

else:
    st.markdown("""
    ### 👋 Welcome!
    
    Select a data source from the sidebar to get started.
    
    This demo showcases the **Redrob Intelligent Candidate Ranking Engine**, which:
    
    1. **Parses the JD** to understand what the role actually needs
    2. **Scores candidates** across 6 weighted components
    3. **Detects honeypots** with 7 anti-gaming checks
    4. **Generates reasoning** specific to each candidate
    5. **Ranks the top 100** candidates with non-increasing scores
    
    ---
    
    Built for the **India Runs Hackathon 2026** — Track 01: Intelligent Candidate Discovery
    """)
