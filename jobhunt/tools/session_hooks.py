"""Session hooks — pre/post session context management."""

import json
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent


def pre_session():
    sys.path.insert(0, str(BASE / "jobhunt"))
    from memory.database import get_profile, get_stats, get_sessions, get_top_evaluations

    print("=== JobHunt AI — Session Start ===\n")

    profile = get_profile()
    if profile:
        print(f"Profile: {profile.get('name', 'N/A')} — {profile.get('headline', 'N/A')}")
        prefs = profile.get("preferences", {})
        if prefs:
            print(f"Target: {prefs.get('target_roles', [])} in {prefs.get('locations', [])}")
    else:
        print("No profile found. Run 'setup profile' to begin.")

    stats = get_stats()
    print(f"\nStats: {stats['total_jobs']} jobs scanned, {stats['applications']} applications, {stats['interviews']} interviews")

    top = get_top_evaluations(3)
    if top:
        print("\nTop Matches:")
        for j in top:
            print(f"  [{j['composite_score']:.1f}] {j.get('title','')} @ {j.get('company','')}")

    sessions = get_sessions(3)
    if sessions:
        print("\nRecent Sessions:")
        for s in sessions:
            print(f"  [{s.get('agent','')}] rating={s.get('rating',0)}/5 — {s.get('notes','')[:60]}")

    print("\n=== Ready ===")


def post_session(agent: str, duration: int, rating: int, notes: str = ""):
    sys.path.insert(0, str(BASE / "jobhunt"))
    from memory.database import save_session

    save_session({
        "agent": agent,
        "duration_min": duration,
        "rating": rating,
        "notes": notes
    })
    print(f"Session saved: {agent}, {duration}min, rating={rating}/5")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python session_hooks.py pre|post [args...]")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "pre":
        pre_session()
    elif cmd == "post":
        agent = sys.argv[2] if len(sys.argv) > 2 else "general"
        duration = int(sys.argv[3]) if len(sys.argv) > 3 else 0
        rating = int(sys.argv[4]) if len(sys.argv) > 4 else 3
        notes = sys.argv[5] if len(sys.argv) > 5 else ""
        post_session(agent, duration, rating, notes)
