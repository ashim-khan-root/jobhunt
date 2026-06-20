"""Streamlit dashboard for JobHunt AI Agent System."""

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE))

try:
    import streamlit as st
    import plotly.graph_objects as go
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False

if HAS_STREAMLIT:
    from jobhunt.memory.database import (
        get_stats, get_applications, get_jobs, get_top_evaluations,
        get_sessions
    )
    from jobhunt.memory.database import get_profile

    st.set_page_config(page_title="JobHunt AI Dashboard", layout="wide")

    st.title("JobHunt AI Dashboard")

    tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Jobs", "Applications", "Sessions", "Profile"])

    with tab1:
        st.header("Overview")
        stats = get_stats()

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Jobs Scanned", stats["total_jobs"])
        col2.metric("Applications", stats["applications"])
        col3.metric("Interviews", stats["interviews"])
        col4.metric("Offers", stats["offers"])

        col5, col6, col7 = st.columns(3)
        col5.metric("Submitted", stats["submitted"])
        col6.metric("Rejected", stats["rejected"])
        col7.metric("Avg Match Score", f"{stats['avg_score']:.1f}")

        if stats["total_jobs"] > 0:
            stages = ["Scanned", "Evaluated", "Applied", "Interviews", "Offers"]
            values = [stats["total_jobs"], stats["evaluated_jobs"],
                      stats["applications"], stats["interviews"], stats["offers"]]
            fig = go.Figure(go.Funnel(y=stages, x=values, textinfo="value+percent initial"))
            fig.update_layout(title="Application Funnel", height=400)
            st.plotly_chart(fig, use_container_width=True)

        top = get_top_evaluations(5)
        if top:
            st.subheader("Top Matched Jobs")
            for j in top:
                score = j.get("composite_score", 0)
                color = "green" if score >= 7 else ("orange" if score >= 5 else "red")
                st.markdown(f"**{j.get('title', '')}** @ {j.get('company', '')} — Score: :{color}[{score:.1f}] — {j.get('reasoning', '')[:100]}")

    with tab2:
        st.header("Jobs in Database")
        jobs = get_jobs(50)
        if jobs:
            for j in jobs:
                with st.expander(f"{j.get('title', 'N/A')} @ {j.get('company', 'N/A')}"):
                    st.write(f"**Location:** {j.get('location', 'N/A')}")
                    st.write(f"**Source:** {j.get('source', 'N/A')}")
                    st.write(f"**URL:** {j.get('url', 'N/A')}")
                    st.write(f"**Description:** {j.get('description', 'N/A')[:500]}")
        else:
            st.info("No jobs scanned yet. Run a search first.")

    with tab3:
        st.header("Applications")
        apps = get_applications()
        if apps:
            for a in apps:
                status = a.get("status", "draft")
                emoji = {"draft": "📝", "submitted": "📤", "interview": "🎤",
                         "offer": "🎉", "rejected": "❌"}.get(status, "📋")
                st.markdown(f"{emoji} **{status.upper()}** — Job: {a.get('job_id', 'N/A')} — {a.get('notes', '')[:60]}")
        else:
            st.info("No applications yet.")

    with tab4:
        st.header("Sessions")
        sessions = get_sessions(20)
        if sessions:
            for s in sessions:
                rating = s.get("rating", 0)
                stars = "⭐" * rating
                st.markdown(f"**{s.get('agent', 'N/A')}** — {s.get('duration_min', 0)}min — {stars} — {s.get('notes', '')[:80]}")
        else:
            st.info("No sessions logged yet.")

    with tab5:
        st.header("Profile")
        profile = get_profile()
        if profile:
            st.write(f"**Name:** {profile.get('name', 'N/A')}")
            st.write(f"**Email:** {profile.get('email', 'N/A')}")
            st.write(f"**Headline:** {profile.get('headline', 'N/A')}")
            st.write(f"**Location:** {profile.get('location', 'N/A')}")
            st.write(f"**Skills:** {', '.join(profile.get('skills', []))}")
            prefs = profile.get("preferences", {})
            if prefs:
                st.write(f"**Target Roles:** {prefs.get('target_roles', [])}")
                st.write(f"**Locations:** {prefs.get('locations', [])}")
                st.write(f"**Remote:** {prefs.get('remote', 'any')}")
        else:
            st.warning("No profile found. Run 'setup profile' in the CLI first.")

    st.sidebar.title("JobHunt AI")
    st.sidebar.markdown("---")
    if st.sidebar.button("Refresh"):
        st.rerun()
    st.sidebar.markdown("---")
    st.sidebar.write("v1.0.0")
else:
    print("Streamlit not installed. Run: pip install streamlit")
