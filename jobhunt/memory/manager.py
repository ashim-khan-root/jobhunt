"""Memory manager with RAG context assembly for JobHunt AI."""

import json
from pathlib import Path
from .database import (
    get_profile, get_jobs, get_top_evaluations, get_applications,
    get_sessions, get_stats, get_daily_log
)

BASE = Path(__file__).resolve().parent.parent


class MemoryManager:
    def __init__(self, max_items=5):
        self.max_items = max_items

    def get_context_for_query(self, query: str) -> str:
        parts = []

        profile = get_profile()
        if profile:
            parts.append("USER PROFILE:")
            parts.append(f"  Name: {profile.get('name', 'N/A')}")
            parts.append(f"  Headline: {profile.get('headline', 'N/A')}")
            parts.append(f"  Skills: {', '.join(profile.get('skills', []))}")
            prefs = profile.get("preferences", {})
            if prefs:
                parts.append(f"  Target Roles: {prefs.get('target_roles', [])}")
                parts.append(f"  Locations: {prefs.get('locations', [])}")
                parts.append(f"  Remote: {prefs.get('remote', 'any')}")
                parts.append(f"  Salary Range: {prefs.get('salary_min', '?')} - {prefs.get('salary_max', '?')}")

        stats = get_stats()
        if any(stats.values()):
            parts.append("\nJOB SEARCH STATS:")
            parts.append(f"  Jobs Scanned: {stats['total_jobs']}")
            parts.append(f"  Applied: {stats['applications']} ({stats['submitted']} submitted)")
            parts.append(f"  Interviews: {stats['interviews']}")
            parts.append(f"  Offers: {stats['offers']}")
            parts.append(f"  Avg Match Score: {stats['avg_score']:.1f}")

        top_jobs = get_top_evaluations(3)
        if top_jobs:
            parts.append("\nTOP MATCHED JOBS:")
            for j in top_jobs:
                parts.append(f"  [{j['composite_score']:.1f}] {j['title']} @ {j['company']} — {j['reasoning'][:100]}")

        recent_apps = get_applications(limit=3)
        if recent_apps:
            parts.append("\nRECENT APPLICATIONS:")
            for a in recent_apps:
                parts.append(f"  {a['status']}: job_id={a['job_id']} ({a.get('notes', '')[:60]})")

        recent_sessions = get_sessions(self.max_items)
        if recent_sessions:
            parts.append("\nRECENT SESSIONS:")
            for s in recent_sessions:
                parts.append(f"  [{s['agent']}] rating={s['rating']}/5 — {s['notes'][:80]}")

        return "\n".join(parts)[:4000]

    def get_full_profile_json(self) -> dict:
        return get_profile() or {}
