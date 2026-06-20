"""Application Handler Agent — manages application submissions and tracking."""

import json
from datetime import datetime, timezone, timedelta
from ..memory.database import (
    save_application, get_applications, update_application_status,
    get_job_by_id, get_profile
)


class ApplicationHandlerAgent:
    def __init__(self, llm_call):
        self.llm = llm_call

    def generate_answers(self, job: dict, profile: dict = None) -> dict:
        profile = profile or get_profile() or {}
        common_questions = [
            "Why do you want to work here?",
            "What is your greatest strength?",
            "Describe a challenging project you worked on.",
            "Where do you see yourself in 5 years?",
            "Why should we hire you?"
        ]
        prompt = f"""Generate answers to common application questions for this job.

APPLICANT: {profile.get('name', 'N/A')} — {profile.get('headline', 'N/A')}
Skills: {', '.join(profile.get('skills', []))}
Experience: {json.dumps(profile.get('experience', [])[:3], indent=2)[:1500]}

JOB: {job.get('title', '')} at {job.get('company', '')}
Description: {job.get('description', '')[:1000]}

Return JSON: {{"answers": {{"question": "answer", ...}}}}"""

        result = self.llm("You write application answers. Be specific and authentic.", prompt)
        try:
            data = json.loads(result)
            return data.get("answers", {})
        except json.JSONDecodeError:
            return {q: "Please see resume for detailed response." for q in common_questions}

    def create_application(self, job_id: str, resume_path: str = "", cover_letter_path: str = "") -> dict:
        job = get_job_by_id(job_id)
        if not job:
            return {"error": f"Job {job_id} not found"}

        answers = self.generate_answers(job)
        followup_date = (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%d")

        app_data = {
            "job_id": job_id,
            "resume_version": resume_path,
            "cover_letter_path": cover_letter_path,
            "status": "draft",
            "answers": answers,
            "followup_date": followup_date,
            "notes": f"Application for {job.get('title', '')} at {job.get('company', '')}"
        }
        save_application(app_data)
        return app_data

    def get_pending_followups(self) -> list:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        apps = get_applications("submitted")
        followups = []
        for app in apps:
            if app.get("followup_date") and app["followup_date"] <= today:
                job = get_job_by_id(app["job_id"])
                followups.append({
                    "application_id": app["id"],
                    "company": job.get("company", "") if job else "",
                    "role": job.get("title", "") if job else "",
                    "followup_date": app["followup_date"],
                    "days_since": (datetime.now(timezone.utc) - datetime.fromisoformat(app["submitted_at"])).days if app.get("submitted_at") else 0
                })
        return followups

    def generate_followup_email(self, app_id: str) -> str:
        apps = get_applications()
        app = next((a for a in apps if a["id"] == app_id), None)
        if not app:
            return "Application not found."
        job = get_job_by_id(app["job_id"])
        profile = get_profile() or {}

        prompt = f"""Write a professional follow-up email for a job application.

Applicant: {profile.get('name', 'N/A')}
Applied to: {job.get('title', 'N/A')} at {job.get('company', 'N/A')}
Applied on: {app.get('submitted_at', 'unknown')}
Days since application: {(datetime.now(timezone.utc) - datetime.fromisoformat(app.get('submitted_at', datetime.now(timezone.utc).isoformat()))).days if app.get('submitted_at') else 7}

Write a concise, professional follow-up email. Under 150 words."""
        return self.llm("You write professional follow-up emails.", prompt)

    def handle(self, action: str, args: dict = None) -> str:
        args = args or {}
        if action == "create":
            result = self.create_application(
                args.get("job_id", ""),
                args.get("resume_path", ""),
                args.get("cover_letter_path", "")
            )
            if "error" in result:
                return result["error"]
            return f"Application created for {result['job_id']}.\nStatus: draft\nFollowup: {result['followup_date']}\nAnswers generated: {len(result.get('answers', {}))}"
        elif action == "list":
            status = args.get("status")
            apps = get_applications(status)
            return f"Applications ({len(apps)}):\n" + "\n".join(
                f"  {a['id']}: {a['status']} — job={a['job_id']}" for a in apps
            )
        elif action == "followups":
            followups = self.get_pending_followups()
            return f"Pending followups ({len(followups)}):\n" + "\n".join(
                f"  {f['company']} ({f['role']}) — {f['days_since']} days ago" for f in followups
            )
        elif action == "update_status":
            update_application_status(args.get("app_id", ""), args.get("status", "submitted"))
            return f"Application {args.get('app_id', '')} updated to {args.get('status', '')}"
        elif action == "followup_email":
            return self.generate_followup_email(args.get("app_id", ""))
        else:
            return "Available actions: create, list, followups, update_status, followup_email"
