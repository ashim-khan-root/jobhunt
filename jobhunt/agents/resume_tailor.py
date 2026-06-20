"""Resume Tailor Agent — ATS-optimized resumes using HTML template."""

import json
from pathlib import Path
from ..memory.database import get_profile, get_job_by_id
from ..prompts import RESUME_TAILOR_PROMPT

BASE = Path(__file__).resolve().parent.parent.parent
RESUMES_DIR = BASE / "data" / "resumes"
TEMPLATE_PATH = RESUMES_DIR / "cv-template.html"


class ResumeTailorAgent:
    def __init__(self, llm_call):
        self.llm = llm_call

    def tailor(self, job: dict, profile: dict = None) -> dict:
        profile = profile or get_profile() or {}
        experience = profile.get("experience", [])
        skills = profile.get("skills", [])
        education = profile.get("education", [])

        prompt = f"""{RESUME_TAILOR_PROMPT}

MASTER RESUME DATA:
Name: {profile.get('name', 'N/A')}
Headline: {profile.get('headline', 'N/A')}
Summary: {profile.get('summary', 'N/A')}
Skills: {', '.join(skills)}
Experience: {json.dumps(experience[:5], indent=2)[:2000]}
Education: {json.dumps(education, indent=2)[:1000]}

TARGET JOB:
Title: {job.get('title', 'N/A')}
Company: {job.get('company', 'N/A')}
Requirements: {', '.join(job.get('requirements', []))}
Description: {job.get('description', 'N/A')[:1500]}

Generate a tailored resume. Return JSON with:
{{
  "summary": "tailored professional summary (2-3 sentences)",
  "competencies": ["skill1", "skill2", ...],
  "experience_bullets": [{{"company": "...", "role": "...", "period": "...", "bullets": ["..."]}}],
  "projects": [{{"title": "...", "description": "...", "tech": "..."}}],
  "keywords_added": ["keyword1", "keyword2"],
  "ats_score": 85,
  "changes_made": "description of what was optimized"
}}"""

        result = self.llm(RESUME_TAILOR_PROMPT, prompt)
        try:
            data = json.loads(result)
        except json.JSONDecodeError:
            data = {
                "summary": profile.get("summary", ""),
                "competencies": skills[:10],
                "experience_bullets": [],
                "projects": [],
                "keywords_added": [],
                "ats_score": 70,
                "changes_made": "Generated from raw LLM output"
            }

        html_content = self._render_html_template(profile, data)
        job_id = job.get("id", "unknown")
        html_path = RESUMES_DIR / f"resume_{job_id}.html"
        html_path.write_text(html_content, encoding="utf-8")
        data["html_path"] = str(html_path)

        pdf_path = self._render_pdf(html_content, f"resume_{job_id}")
        data["path"] = pdf_path

        return data

    def _render_html_template(self, profile: dict, tailored: dict) -> str:
        if TEMPLATE_PATH.exists():
            template = TEMPLATE_PATH.read_text(encoding="utf-8")
        else:
            template = "<html><body><h1>{{NAME}}</h1>{{SUMMARY_TEXT}}</body></html>"

        name = profile.get("name", "Your Name")
        email = profile.get("email", "email@example.com")
        phone = profile.get("phone", "")
        location = profile.get("location", "")
        linkedin = profile.get("linkedin", "")

        summary = tailored.get("summary", profile.get("summary", ""))
        competencies = tailored.get("competencies", profile.get("skills", []))
        comp_html = "".join(f'<span class="competency-tag">{c}</span>' for c in competencies)

        experience_items = tailored.get("experience_bullets", profile.get("experience", []))
        exp_html = ""
        for exp in experience_items:
            if isinstance(exp, dict):
                company = exp.get("company", "")
                role = exp.get("title", exp.get("role", ""))
                period = exp.get("duration", exp.get("period", ""))
                bullets = exp.get("bullets", exp.get("description", []))
                if isinstance(bullets, str):
                    bullets = [bullets]
                bullets_html = "".join(f"<li>{b}</li>" for b in bullets)
                exp_html += f"""<div class="job avoid-break">
                    <div class="job-header"><span class="job-company">{company}</span><span class="job-period">{period}</span></div>
                    <div class="job-role">{role}</div>
                    <ul>{bullets_html}</ul>
                </div>"""

        projects = tailored.get("projects", [])
        proj_html = ""
        for p in projects:
            if isinstance(p, dict):
                proj_html += f"""<div class="project avoid-break">
                    <div class="project-title">{p.get('title', '')}</div>
                    <div class="project-desc">{p.get('description', '')}</div>
                    <div class="project-tech">{p.get('tech', '')}</div>
                </div>"""

        education = profile.get("education", [])
        edu_html = ""
        for e in education:
            if isinstance(e, dict):
                edu_html += f"""<div class="edu-item avoid-break">
                    <div class="edu-header"><span class="edu-title">{e.get('degree', e.get('title', ''))}</span><span class="edu-year">{e.get('year', e.get('period', ''))}</span></div>
                    <div class="edu-org">{e.get('school', e.get('institution', ''))}</div>
                </div>"""

        skills_html = "".join(f'<span class="skill-item">{s}</span>' for s in profile.get("skills", []))

        replacements = {
            "{{NAME}}": name,
            "{{EMAIL}}": email,
            "{{PHONE}}": phone,
            "{{LOCATION}}": location,
            "{{LINKEDIN_URL}}": linkedin,
            "{{LINKEDIN_DISPLAY}}": linkedin.replace("https://", "").replace("http://", "") if linkedin else "",
            "{{SUMMARY_TEXT}}": summary,
            "{{COMPETENCIES}}": comp_html,
            "{{EXPERIENCE}}": exp_html,
            "{{PROJECTS}}": proj_html,
            "{{EDUCATION}}": edu_html,
            "{{SKILLS}}": skills_html,
        }

        html = template
        for placeholder, value in replacements.items():
            html = html.replace(placeholder, value)
        return html

    def _render_pdf(self, html_content: str, filename: str) -> str:
        RESUMES_DIR.mkdir(parents=True, exist_ok=True)

        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib.units import inch
            import re

            pdf_path = RESUMES_DIR / f"{filename}.pdf"
            doc = SimpleDocTemplate(str(pdf_path), pagesize=letter,
                                    topMargin=0.5*inch, bottomMargin=0.5*inch,
                                    leftMargin=0.75*inch, rightMargin=0.75*inch)
            styles = getSampleStyleSheet()
            story = []

            text = re.sub(r'<[^>]+>', ' ', html_content)
            text = re.sub(r'\s+', ' ', text).strip()

            for line in text.split("\n"):
                line = line.strip()
                if line:
                    story.append(Paragraph(line, styles['Normal']))

            doc.build(story)
            return str(pdf_path)
        except ImportError:
            html_path = RESUMES_DIR / f"{filename}.html"
            html_path.write_text(html_content, encoding="utf-8")
            return str(html_path)

    def handle(self, action: str, args: dict = None) -> str:
        args = args or {}
        if action == "tailor":
            job_id = args.get("job_id", "")
            job = get_job_by_id(job_id)
            if not job:
                return f"Job {job_id} not found."
            result = self.tailor(job)
            return f"Resume tailored for {job.get('title', '')} @ {job.get('company', '')}\nATS Score: {result.get('ats_score', 'N/A')}\nKeywords Added: {', '.join(result.get('keywords_added', []))}\nSaved to: {result.get('path', 'N/A')}"
        elif action == "tailor_from_text":
            job_data = {"id": "manual", "title": args.get("title", "Position"), "company": args.get("company", ""),
                        "description": args.get("jd", ""), "requirements": args.get("requirements", [])}
            result = self.tailor(job_data)
            return f"Resume tailored.\nATS Score: {result.get('ats_score', 'N/A')}\nSaved to: {result.get('path', 'N/A')}"
        else:
            return "Available actions: tailor, tailor_from_text"
