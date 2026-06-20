"""Networker Agent — drafts LinkedIn/referral/outreach messages."""

import json
from ..memory.database import get_profile, save_message, get_job_by_id
from ..prompts import NETWORKER_PROMPT


class NetworkerAgent:
    def __init__(self, llm_call):
        self.llm = llm_call

    def draft_connection_request(self, contact_name: str, company: str, context: str = "") -> str:
        profile = get_profile() or {}
        prompt = f"""Draft a LinkedIn connection request (max 300 characters).

From: {profile.get('name', 'N/A')} — {profile.get('headline', 'N/A')}
To: {contact_name} at {company}
Context: {context or 'Interested in opportunities at the company'}

Rules:
- Under 300 characters
- Personalized, not generic
- Reference something specific if context provided
- No hard sell

Return ONLY the message text, nothing else."""
        result = self.llm(NETWORKER_PROMPT, prompt)
        msg = result.strip()[:300]
        save_message({"type": "linkedin_connection", "to_name": contact_name, "to_company": company, "content": msg})
        return msg

    def draft_referral_request(self, contact_name: str, company: str, role: str) -> str:
        profile = get_profile() or {}
        prompt = f"""Draft a referral request message.

From: {profile.get('name', 'N/A')} — {profile.get('headline', 'N/A')}
To: {contact_name} (works at {company})
Role: {role}
Key Skills: {', '.join(profile.get('skills', [])[:8])}

Write a polite, concise referral request. Under 150 words.
Include: why interested in the role, quick value prop, soft CTA."""
        result = self.llm(NETWORKER_PROMPT, prompt)
        save_message({"type": "referral_request", "to_name": contact_name, "to_company": company, "content": result})
        return result

    def draft_cold_email(self, hiring_manager: str, company: str, role: str, job_id: str = "") -> str:
        profile = get_profile() or {}
        job = get_job_by_id(job_id) if job_id else {}
        prompt = f"""Draft a cold email to a hiring manager.

From: {profile.get('name', 'N/A')} — {profile.get('headline', 'N/A')}
To: {hiring_manager} (Hiring Manager at {company})
Role: {role}
Job Description: {job.get('description', 'N/A')[:800] if job else 'N/A'}
My Skills: {', '.join(profile.get('skills', [])[:8])}

Write a value-first cold email. Under 150 words.
Include: specific company detail, relevant achievement, soft CTA."""
        result = self.llm(NETWORKER_PROMPT, prompt)
        save_message({"type": "cold_email", "to_name": hiring_manager, "to_company": company, "content": result})
        return result

    def draft_thank_you(self, interviewer_name: str, company: str, role: str, key_discussion: str = "") -> str:
        profile = get_profile() or {}
        prompt = f"""Draft a post-interview thank you note.

From: {profile.get('name', 'N/A')}
To: {interviewer_name} at {company}
Role: {role}
Key discussion points: {key_discussion or 'general interview'}

Write a genuine thank you. Under 100 words. Reference something specific from the interview."""
        result = self.llm(NETWORKER_PROMPT, prompt)
        save_message({"type": "thank_you", "to_name": interviewer_name, "to_company": company, "content": result})
        return result

    def handle(self, action: str, args: dict = None) -> str:
        args = args or {}
        if action == "connection":
            return self.draft_connection_request(
                args.get("name", ""), args.get("company", ""), args.get("context", "")
            )
        elif action == "referral":
            return self.draft_referral_request(
                args.get("name", ""), args.get("company", ""), args.get("role", "")
            )
        elif action == "cold_email":
            return self.draft_cold_email(
                args.get("manager", ""), args.get("company", ""),
                args.get("role", ""), args.get("job_id", "")
            )
        elif action == "thank_you":
            return self.draft_thank_you(
                args.get("name", ""), args.get("company", ""),
                args.get("role", ""), args.get("key_discussion", "")
            )
        else:
            return "Available actions: connection, referral, cold_email, thank_you"
