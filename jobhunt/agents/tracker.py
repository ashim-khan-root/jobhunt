"""Tracker & Reporter Agent — dashboard metrics, reports, reminders."""

import json
from datetime import datetime, timezone
from ..memory.database import (
    get_stats, get_applications, get_jobs, get_top_evaluations,
    get_sessions, save_daily_log, get_daily_log, save_session
)


class TrackerAgent:
    def __init__(self, llm_call=None):
        self.llm = llm_call

    def get_dashboard(self) -> dict:
        stats = get_stats()
        top_jobs = get_top_evaluations(5)
        pending_apps = get_applications("draft")
        submitted_apps = get_applications("submitted")

        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        today_log = get_daily_log(today)

        return {
            "summary": stats,
            "top_jobs": [{
                "title": j.get("title", ""),
                "company": j.get("company", ""),
                "score": j.get("composite_score", 0),
                "recommendation": j.get("recommendation", "")
            } for j in top_jobs],
            "pending_applications": len(pending_apps),
            "submitted_applications": len(submitted_apps),
            "today_log": today_log,
            "generated_at": datetime.now(timezone.utc).isoformat()
        }

    def daily_summary(self) -> str:
        stats = get_stats()
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        apps = get_applications()
        today_apps = [a for a in apps if a.get("created_at", "").startswith(today)]

        lines = [
            f"=== Daily Report — {today} ===",
            f"Total Jobs in DB: {stats['total_jobs']}",
            f"Total Applications: {stats['applications']} ({stats['submitted']} submitted)",
            f"Interviews: {stats['interviews']} | Offers: {stats['offers']}",
            f"Response Rate: {stats['submitted'] and (stats['interviews']/max(stats['submitted'],1)*100):.0f}%",
            f"Avg Match Score: {stats['avg_score']:.1f}",
            "",
            f"Today's Activity: {len(today_apps)} applications",
        ]
        return "\n".join(lines)

    def weekly_report(self) -> str:
        stats = get_stats()
        sessions = get_sessions(20)
        evaluations = get_top_evaluations(10)

        lines = [
            "=== Weekly Report ===",
            "",
            f"Jobs Scanned: {stats['total_jobs']}",
            f"Applications: {stats['applications']} | Submitted: {stats['submitted']}",
            f"Interviews: {stats['interviews']} | Offers: {stats['offers']}",
            f"Avg Match Score: {stats['avg_score']:.1f}",
            "",
            "Top Matched Jobs:",
        ]
        for e in evaluations[:5]:
            lines.append(f"  [{e.get('composite_score', 0):.1f}] {e.get('title', '')} @ {e.get('company', '')}")

        if sessions:
            lines.extend(["", "Recent Sessions:"])
            for s in sessions[:5]:
                lines.append(f"  [{s.get('agent', '')}] rating={s.get('rating', 0)}/5 — {s.get('notes', '')[:60]}")

        return "\n".join(lines)

    def save_session_entry(self, agent: str, duration: int, rating: int, notes: str = "") -> str:
        save_session({
            "agent": agent,
            "duration_min": duration,
            "rating": rating,
            "notes": notes
        })
        return f"Session logged: {agent}, {duration}min, rating={rating}/5"

    def alerts(self) -> list:
        alerts_list = []
        apps = get_applications("submitted")
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        for app in apps:
            if app.get("followup_date") and app["followup_date"] <= today:
                alerts_list.append(f"Followup due for application {app['id']}")
        if not alerts_list:
            alerts_list.append("No pending alerts.")
        return alerts_list

    def handle(self, action: str, args: dict = None) -> str:
        args = args or {}
        if action == "dashboard":
            return json.dumps(self.get_dashboard(), indent=2)
        elif action == "daily":
            return self.daily_summary()
        elif action == "weekly":
            return self.weekly_report()
        elif action == "session":
            return self.save_session_entry(
                args.get("agent", "general"),
                args.get("duration", 0),
                args.get("rating", 3),
                args.get("notes", "")
            )
        elif action == "alerts":
            return "\n".join(self.alerts())
        else:
            return "Available actions: dashboard, daily, weekly, session, alerts"
