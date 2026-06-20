"""Weekly synthesis tool — 7-day pattern analysis."""

import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE / "jobhunt"))


def weekly_synthesis():
    from memory.database import get_stats, get_sessions, get_top_evaluations, get_applications

    print("=== Weekly Synthesis ===\n")

    stats = get_stats()
    sessions = get_sessions(20)
    evaluations = get_top_evaluations(10)
    apps = get_applications()

    print(f"Jobs in DB: {stats['total_jobs']}")
    print(f"Applications: {stats['applications']} ({stats['submitted']} submitted)")
    print(f"Interviews: {stats['interviews']} | Offers: {stats['offers']}")
    print(f"Avg Match Score: {stats['avg_score']:.1f}")

    if stats['submitted'] > 0:
        rate = stats['interviews'] / stats['submitted'] * 100
        print(f"Response Rate: {rate:.0f}%")

    if evaluations:
        print("\nTop Matches:")
        for e in evaluations[:5]:
            print(f"  [{e.get('composite_score', 0):.1f}] {e.get('title','')} @ {e.get('company','')}")

    if sessions:
        agents = {}
        for s in sessions:
            a = s.get('agent', 'unknown')
            agents[a] = agents.get(a, 0) + 1
        print("\nAgent Usage:")
        for a, c in sorted(agents.items(), key=lambda x: -x[1]):
            print(f"  {a}: {c} sessions")

    print("\n=== End Weekly Synthesis ===")


if __name__ == "__main__":
    weekly_synthesis()
