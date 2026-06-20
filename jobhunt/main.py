"""JobHunt AI Agent System — entry point."""

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))


def main():
    from jobhunt.agent import main_loop
    main_loop()


def cli():
    """CLI entry point for direct tool execution."""
    if len(sys.argv) < 2:
        main()
        return

    cmd = sys.argv[1]

    if cmd == "setup":
        from jobhunt.agent import JobHuntAgent
        agent = JobHuntAgent()
        print(agent._setup_profile_wizard())

    elif cmd == "scan":
        query = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else "software engineer"
        from jobhunt.agents.job_scanner import JobScannerAgent
        scanner = JobScannerAgent(None)
        jobs = scanner.scan_all(query)
        print(f"Found {len(jobs)} jobs for '{query}'")
        for j in jobs[:10]:
            try:
                print(f"  [{j.get('source','')}] {j['title']} @ {j['company']}")
            except UnicodeEncodeError:
                print(f"  [{j.get('source','')}] (unicode title) @ {j['company']}")

    elif cmd == "evaluate":
        from jobhunt.agents.job_evaluator import JobEvaluatorAgent
        evaluator = JobEvaluatorAgent(None)
        results = evaluator.evaluate_pending()
        print(f"Evaluated {len(results)} jobs")
        for r in results:
            print(f"  [{r['composite_score']:.1f}] {r['recommendation']}")

    elif cmd == "dashboard":
        from jobhunt.agents.tracker import TrackerAgent
        tracker = TrackerAgent(None)
        print(tracker.daily_summary())

    elif cmd == "stats":
        from jobhunt.memory.database import get_stats
        from jobhunt.skills.chart_generator import generate_stats_summary_text
        stats = get_stats()
        try:
            print(generate_stats_summary_text(stats))
        except UnicodeEncodeError:
            print(f"Jobs: {stats['total_jobs']} | Applied: {stats['applications']} | Interviews: {stats['interviews']} | Offers: {stats['offers']}")

    elif cmd == "hooks":
        subcmd = sys.argv[2] if len(sys.argv) > 2 else "pre"
        from jobhunt.tools.session_hooks import pre_session, post_session
        if subcmd == "pre":
            pre_session()
        elif subcmd == "post":
            agent = sys.argv[3] if len(sys.argv) > 3 else "general"
            duration = int(sys.argv[4]) if len(sys.argv) > 4 else 0
            rating = int(sys.argv[5]) if len(sys.argv) > 5 else 3
            notes = sys.argv[6] if len(sys.argv) > 6 else ""
            post_session(agent, duration, rating, notes)

    elif cmd == "dashboard-ui":
        try:
            import subprocess
            ui_path = BASE / "jobhunt" / "ui" / "dashboard.py"
            subprocess.run([sys.executable, "-m", "streamlit", "run", str(ui_path)])
        except Exception as e:
            print(f"Failed to start dashboard: {e}")

    else:
        print(f"Unknown command: {cmd}")
        print("Usage: python -m jobhunt.main [setup|scan|evaluate|dashboard|stats|hooks|dashboard-ui]")


if __name__ == "__main__":
    cli()
