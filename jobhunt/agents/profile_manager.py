"""Profile Manager Agent — manages user resume, skills, preferences."""

import json
from pathlib import Path
from ..memory.database import save_profile, get_profile

BASE = Path(__file__).resolve().parent.parent.parent


class ProfileManagerAgent:
    def __init__(self, llm_call):
        self.llm = llm_call

    def extract_from_resume_text(self, resume_text: str) -> dict:
        prompt = f"""Extract structured profile data from this resume text.
Return JSON with: name, email, phone, location, headline, summary, skills (list),
experience (list of {{title, company, duration, description}}), education (list),
certifications (list).

RESUME:
{resume_text[:3000]}

Return ONLY valid JSON, no explanation."""
        result = self.llm("You are a resume parser. Output only valid JSON.", prompt)
        try:
            return json.loads(result)
        except json.JSONDecodeError:
            return {"raw_text": resume_text}

    def update_preferences(self, preferences: dict) -> str:
        profile = get_profile() or {}
        existing_prefs = profile.get("preferences", {})
        existing_prefs.update(preferences)
        profile["preferences"] = existing_prefs
        save_profile(profile)
        return f"Preferences updated: {json.dumps(existing_prefs, indent=2)}"

    def update_skills(self, skills: list) -> str:
        profile = get_profile() or {}
        existing = set(profile.get("skills", []))
        existing.update(skills)
        profile["skills"] = list(existing)
        save_profile(profile)
        return f"Skills updated. Total skills: {len(profile['skills'])}"

    def get_profile_summary(self) -> str:
        p = get_profile()
        if not p:
            return "No profile found. Run profile setup first."
        lines = [
            f"Name: {p.get('name', 'N/A')}",
            f"Headline: {p.get('headline', 'N/A')}",
            f"Location: {p.get('location', 'N/A')}",
            f"Skills: {', '.join(p.get('skills', []))}",
        ]
        prefs = p.get("preferences", {})
        if prefs:
            lines.append(f"Target: {prefs.get('target_roles', [])} in {prefs.get('locations', [])}")
            lines.append(f"Remote: {prefs.get('remote', 'any')}, Salary: {prefs.get('salary_min', '?')}-{prefs.get('salary_max', '?')}")
        return "\n".join(lines)

    def suggest_improvements(self) -> str:
        p = get_profile()
        if not p:
            return "No profile to analyze."
        prompt = f"""Analyze this professional profile and suggest improvements:
{json.dumps(p, indent=2)[:2000]}

Focus on: missing skills, weak summary, incomplete experience sections, preferences gaps.
Be specific and actionable."""
        return self.llm("You are a career advisor. Give concise, actionable advice.", prompt)

    def handle(self, action: str, args: dict = None) -> str:
        args = args or {}
        if action == "extract_from_resume":
            return json.dumps(self.extract_from_resume_text(args.get("text", "")), indent=2)
        elif action == "update_preferences":
            return self.update_preferences(args.get("preferences", {}))
        elif action == "update_skills":
            return self.update_skills(args.get("skills", []))
        elif action == "summary":
            return self.get_profile_summary()
        elif action == "suggest_improvements":
            return self.suggest_improvements()
        elif action == "save":
            save_profile(args)
            return "Profile saved."
        else:
            return self.get_profile_summary()
