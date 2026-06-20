"""Cover Letter Writer Agent — crafts personalized cover letters."""

import json
from pathlib import Path
from ..memory.database import get_profile, get_job_by_id
from ..prompts import COVER_LETTER_PROMPT

BASE = Path(__file__).resolve().parent.parent.parent
RESUMES_DIR = BASE / "data" / "resumes"


class CoverLetterWriterAgent:
    def __init__(self, llm_call):
        self.llm = llm_call

    def write(self, job: dict, profile: dict = None) -> dict:
        profile = profile or get_profile() or {}
        experience = profile.get("experience", [])

        prompt = f"""{COVER_LETTER_PROMPT}

APPLICANT:
Name: {profile.get('name', 'N/A')}
Headline: {profile.get('headline', 'N/A')}
Key Experience: {json.dumps(experience[:3], indent=2)[:1500]}
Skills: {', '.join(profile.get('skills', []))}

TARGET JOB:
Title: {job.get('title', 'N/A')}
Company: {job.get('company', 'N/A')}
Location: {job.get('location', 'N/A')}
Description: {job.get('description', 'N/A')[:1500]}
Requirements: {', '.join(job.get('requirements', []))}

Write a personalized cover letter. Return JSON with:
{{
  "cover_letter": "full cover letter text",
  "tone": "professional|casual|enthusiastic",
  "key_points": ["point1", "point2"],
  "word_count": 250
}}"""

        result = self.llm(COVER_LETTER_PROMPT, prompt)
        try:
            data = json.loads(result)
        except json.JSONDecodeError:
            data = {
                "cover_letter": result,
                "tone": "professional",
                "key_points": [],
                "word_count": len(result.split())
            }

        job_id = job.get("id", "unknown")
        cl_path = RESUMES_DIR / f"cover_letter_{job_id}.txt"
        cl_path.write_text(data.get("cover_letter", ""), encoding="utf-8")
        data["path"] = str(cl_path)

        return data

    def handle(self, action: str, args: dict = None) -> str:
        args = args or {}
        if action == "write":
            job_id = args.get("job_id", "")
            job = get_job_by_id(job_id)
            if not job:
                return f"Job {job_id} not found."
            result = self.write(job)
            return f"Cover letter written for {job['title']} @ {job['company']}\nTone: {result.get('tone', 'N/A')}\nWord Count: {result.get('word_count', 'N/A')}\nSaved to: {result.get('path', 'N/A')}"
        else:
            return "Available actions: write"
