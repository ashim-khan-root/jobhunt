"""Main orchestrator agent for JobHunt AI."""

import os
import json
import yaml
import re
import subprocess
from pathlib import Path
from datetime import datetime, timezone

from .prompts import (
    SUPERVISOR_PROMPT, PROFILE_MANAGER_PROMPT, JOB_SCANNER_PROMPT,
    JOB_EVALUATOR_PROMPT, RESUME_TAILOR_PROMPT, COVER_LETTER_PROMPT,
    APPLICATION_HANDLER_PROMPT, NETWORKER_PROMPT, INTERVIEW_COACH_PROMPT,
    TRACKER_PROMPT
)
from .memory.manager import MemoryManager
from .memory.database import save_profile, get_profile, save_session

BASE = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE / "jobhunt" / "config.yaml"


class JobHuntAgent:
    def __init__(self):
        self.config = self._load_config()
        self.memory = MemoryManager()
        self.model_type = self.config.get("model_type", "local")
        self.api_key = os.environ.get("OPENAI_API_KEY", "")
        self.api_url = self.config.get("api_url", "http://localhost:11434/v1/chat/completions")
        self.model_name = self.config.get("model_name", "llama3.2:3b")
        self.fallback_url = self.config.get("fallback_api_url", "")
        self.fallback_model = self.config.get("fallback_model", "gpt-4o-mini")
        self.temp = self.config.get("temperature", 0.3)
        self.max_tokens = self.config.get("max_tokens", 4096)

        self._agents = {}
        self._init_agents()

    def _load_config(self):
        if CONFIG_PATH.exists():
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        return {}

    def _init_agents(self):
        from .agents.profile_manager import ProfileManagerAgent
        from .agents.job_scanner import JobScannerAgent
        from .agents.job_evaluator import JobEvaluatorAgent
        from .agents.resume_tailor import ResumeTailorAgent
        from .agents.cover_letter_writer import CoverLetterWriterAgent
        from .agents.application_handler import ApplicationHandlerAgent
        from .agents.networker import NetworkerAgent
        from .agents.interview_coach import InterviewCoachAgent
        from .agents.tracker import TrackerAgent

        self._agents = {
            "profile_manager": ProfileManagerAgent(self.call_model),
            "job_scanner": JobScannerAgent(self.call_model),
            "job_evaluator": JobEvaluatorAgent(self.call_model),
            "resume_tailor": ResumeTailorAgent(self.call_model),
            "cover_letter_writer": CoverLetterWriterAgent(self.call_model),
            "application_handler": ApplicationHandlerAgent(self.call_model),
            "networker": NetworkerAgent(self.call_model),
            "interview_coach": InterviewCoachAgent(self.call_model),
            "tracker": TrackerAgent(self.call_model),
        }

    def call_model(self, system: str, user: str) -> str:
        import requests
        headers = {"Content-Type": "application/json"}
        if self.model_type != "local" and self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ],
            "temperature": self.temp,
            "max_tokens": self.max_tokens
        }

        try:
            resp = requests.post(self.api_url, headers=headers, json=payload, timeout=120)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
        except Exception:
            if self.fallback_url and self.api_key:
                try:
                    headers["Authorization"] = f"Bearer {self.api_key}"
                    payload["model"] = self.fallback_model
                    resp = requests.post(self.fallback_url, headers=headers, json=payload, timeout=120)
                    resp.raise_for_status()
                    return resp.json()["choices"][0]["message"]["content"]
                except Exception as e2:
                    return f"Error: Both local and API models failed. {e2}"
            return f"Error connecting to model: {e}"

    def dispatch(self, user_input: str) -> tuple:
        prompt = f"""Classify this user input and route to the correct agent.

User: "{user_input}"

Available agents and their triggers:
1. profile_manager — profile, resume, skills, preferences, setup, my info, writing style, narrative, superpowers
2. job_scanner — search, scan, find jobs, look for openings, job boards, verify posting
3. job_evaluator — evaluate, score, rank, compare jobs, best matches, archetype, A-F evaluation, legitimacy
4. resume_tailor — tailor resume, customize resume, optimize for job, ATS, generate PDF, cover letter draft
5. cover_letter_writer — cover letter, write letter, JD-mapped proof points
6. application_handler — apply, application, submit, track applications, followup, canonical states
7. networker — networking, linkedin, connection, referral, cold email, outreach
8. interview_coach — interview prep, mock interview, practice, questions, STAR+R, story bank, company research, red flags
9. tracker — dashboard, stats, report, summary, metrics, progress, funnel

Special workflows:
- auto_pipeline — user pastes a JD or URL, run full A-F + G evaluation + report + PDF + tracker
- batch — process multiple jobs at once

Output EXACTLY this format:
AGENT: <agent_name>
ACTION: <action>
ARGS: <json_args_or_empty>
REASON: <one line explanation>"""

        result = self.call_model("You are a strict text router. Output only the format specified.", prompt)

        agent_name = None
        action = ""
        args = {}
        for line in result.splitlines():
            line = line.strip()
            if line.startswith("AGENT:"):
                val = line.split(":", 1)[1].strip()
                if val.lower() not in ("none", "null", ""):
                    agent_name = val
            elif line.startswith("ACTION:"):
                action = line.split(":", 1)[1].strip()
            elif line.startswith("ARGS:"):
                val = line.split(":", 1)[1].strip()
                if val and val not in ("none", "null", "{}", ""):
                    try:
                        args = json.loads(val)
                    except json.JSONDecodeError:
                        args = {"raw": val}
            elif line.startswith("REASON:"):
                pass

        return agent_name, action, args

    def process(self, user_input: str) -> str:
        cmd_name, groups = self._parse_command(user_input)
        if cmd_name:
            return self._handle_command(cmd_name, groups)

        if self._is_jd_or_url(user_input):
            return self._auto_pipeline(user_input)

        agent_name, action, args = self.dispatch(user_input)

        if agent_name and agent_name in self._agents:
            agent = self._agents[agent_name]
            try:
                return agent.handle(action, args)
            except Exception as e:
                return f"Error in {agent_name}.{action}: {e}"

        context = self.memory.get_context_for_query(user_input)
        system = f"{SUPERVISOR_PROMPT}\n\nCONTEXT:\n{context}"
        return self.call_model(system, user_input)

    def _is_jd_or_url(self, text: str) -> bool:
        url_pattern = re.compile(r'https?://\S+')
        jd_signals = ["requirements", "qualifications", "responsibilities", "about the role",
                       "what you'll do", "we offer", "job description", "apply now",
                       "about us", "our team", "we are hiring"]
        if url_pattern.search(text):
            return True
        text_lower = text.lower()
        return sum(1 for sig in jd_signals if sig in text_lower) >= 2

    def _auto_pipeline(self, jd_input: str) -> str:
        steps = []
        steps.append("=== Auto-Pipeline: Full Evaluation ===\n")

        steps.append("Step 1: Saving job to database...")
        from .agents.job_scanner import JobScannerAgent
        scanner = JobScannerAgent(self.call_model)
        job_data = {
            "title": "Pasted JD",
            "company": "Unknown",
            "location": "",
            "remote": False,
            "salary_min": None,
            "salary_max": None,
            "url": jd_input if jd_input.startswith("http") else "",
            "source": "manual",
            "description": jd_input,
            "requirements": [],
        }
        from .memory.database import save_job
        import hashlib
        job_id = hashlib.md5(jd_input[:200].encode()).hexdigest()[:12]
        job_data["id"] = job_id
        save_job(job_data)
        steps.append(f"  Saved as job {job_id}\n")

        steps.append("Step 2: Detecting archetype...")
        evaluator = self._agents["job_evaluator"]
        archetype = evaluator.detect_archetype(job_data)
        steps.append(f"  Archetype: {archetype}\n")

        steps.append("Step 3: Running A-F + G evaluation...")
        profile = get_profile() or {}
        eval_result = evaluator.full_evaluation(job_data, profile, profile.get("preferences", {}))
        from .memory.database import save_evaluation
        save_evaluation(eval_result)
        score = eval_result.get("composite_score", 0)
        recommendation = eval_result.get("recommendation", "skip")
        legitimacy = eval_result.get("legitimacy_tier", "Unknown")
        steps.append(f"  Score: {score}/5 | Recommendation: {recommendation} | Legitimacy: {legitimacy}\n")

        steps.append("Step 4: Generating report...")
        report_content = self._generate_report_md(job_data, eval_result, archetype)
        from pathlib import Path
        reports_dir = BASE / "data" / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        report_path = reports_dir / f"{job_id}-report.md"
        report_path.write_text(report_content, encoding="utf-8")
        steps.append(f"  Report saved: {report_path}\n")

        if score >= 3.0:
            steps.append("Step 5: Generating tailored resume...")
            from .agents.resume_tailor import ResumeTailorAgent
            tailor = ResumeTailorAgent(self.call_model)
            resume_result = tailor.tailor(job_data, profile)
            steps.append(f"  ATS Score: {resume_result.get('ats_score', 'N/A')} | Saved: {resume_result.get('path', 'N/A')}\n")

            steps.append("Step 6: Generating cover letter draft...")
            from .agents.cover_letter_writer import CoverLetterWriterAgent
            cl_writer = CoverLetterWriterAgent(self.call_model)
            cl_result = cl_writer.write(job_data, profile)
            steps.append(f"  Cover letter saved: {cl_result.get('path', 'N/A')}\n")
        else:
            steps.append("Step 5-6: Skipped (score < 3.0 — low match)\n")

        steps.append("Step 7: Recording in tracker...")
        from .memory.database import save_application
        save_application({
            "job_id": job_id,
            "status": "evaluated",
            "notes": f"Auto-pipeline: {recommendation} | archetype={archetype} | legitimacy={legitimacy}"
        })
        steps.append("  Recorded.\n")

        steps.append("=== Pipeline Complete ===")
        steps.append(f"\nScore: {score}/5 — {recommendation.upper()}")
        steps.append(f"Archetype: {archetype}")
        steps.append(f"Legitimacy: {legitimacy}")
        if recommendation == "apply":
            steps.append("\nRecommendation: Apply! Generate PDF and submit.")
        elif recommendation == "maybe":
            steps.append("\nRecommendation: Decent match. Review before applying.")
        else:
            steps.append("\nRecommendation: Low fit. Consider skipping.")
        steps.append(f"\nReport: {report_path}")

        return "\n".join(steps)

    def _generate_report_md(self, job: dict, eval_result: dict, archetype: str) -> str:
        from datetime import datetime, timezone
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        blocks = eval_result.get("blocks", {})

        report = f"""# Evaluation: {job.get('company', 'Unknown')} — {job.get('title', 'Unknown')}

**Date:** {today}
**URL:** {job.get('url', 'N/A')}
**Archetype:** {archetype}
**Score:** {eval_result.get('composite_score', '?')}/5
**Recommendation:** {eval_result.get('recommendation', '?')}
**Legitimacy:** {eval_result.get('legitimacy_tier', 'Unknown')}

---

## A) Role Summary
{json.dumps(blocks.get('A_summary', {}), indent=2)}

## B) Match with CV
{json.dumps(blocks.get('B_match', {}), indent=2)}

## C) Level and Strategy
{json.dumps(blocks.get('C_level', {}), indent=2)}

## D) Compensation and Demand
{json.dumps(blocks.get('D_comp', {}), indent=2)}

## E) Customization Plan
{json.dumps(blocks.get('E_customization', {}), indent=2)}

## F) Interview Plan (STAR+R)
{json.dumps(blocks.get('F_interview', {}), indent=2)}

## G) Posting Legitimacy
{json.dumps(blocks.get('G_legitimacy', {}), indent=2)}

---
*Generated by JobHunt AI Agent System*
"""
        return report

    def _parse_command(self, text: str):
        patterns = {
            "session_complete": re.compile(
                r"^[Ss]ession\s+complete:\s*(.+?),\s*duration\s+(\d+),?\s*(?:self-)?rating\s+(\d+)(?:,\s*notes:\s*(.+))?$"
            ),
            "setup_profile": re.compile(r"^[Ss]etup\s+[Pp]rofile$", re.I),
        }
        for name, pat in patterns.items():
            m = pat.match(text)
            if m:
                return name, m.groups()
        return None, None

    def _handle_command(self, cmd: str, groups) -> str:
        if cmd == "session_complete":
            skill, duration, rating, notes = groups
            save_session({
                "agent": skill.strip(),
                "duration_min": int(duration),
                "rating": int(rating),
                "notes": notes.strip() if notes else ""
            })
            return f"Session logged: {skill.strip()}, {duration}min, rating={rating}/5"

        elif cmd == "setup_profile":
            return self._setup_profile_wizard()

        return "Command not recognized."

    def _setup_profile_wizard(self) -> str:
        print("\n=== Profile Setup Wizard ===\n")
        print("I'll ask a few questions to build your profile.\n")

        name = input("Full name: ").strip()
        email = input("Email: ").strip()
        phone = input("Phone (optional): ").strip()
        location = input("Location (City, Country): ").strip()
        headline = input("Professional headline (e.g., 'Senior Software Engineer'): ").strip()
        summary = input("Brief professional summary: ").strip()
        skills_input = input("Key skills (comma-separated): ").strip()
        skills = [s.strip() for s in skills_input.split(",") if s.strip()]

        print("\n--- Job Preferences ---")
        target_roles = input("Target roles (comma-separated): ").strip().split(",")
        target_roles = [r.strip() for r in target_roles if r.strip()]
        target_locations = input("Target locations (comma-separated): ").strip().split(",")
        target_locations = [l.strip() for l in target_locations if l.strip()]
        remote_pref = input("Remote preference (remote/hybrid/onsite/any): ").strip() or "any"
        salary_min = input("Minimum salary (number or press Enter to skip): ").strip()
        salary_max = input("Maximum salary (number or press Enter to skip): ").strip()

        profile = {
            "name": name,
            "email": email,
            "phone": phone,
            "location": location,
            "headline": headline,
            "summary": summary,
            "skills": skills,
            "experience": [],
            "education": [],
            "certifications": [],
            "preferences": {
                "target_roles": target_roles,
                "locations": target_locations,
                "remote": remote_pref,
                "salary_min": int(salary_min) if salary_min.isdigit() else 0,
                "salary_max": int(salary_max) if salary_max.isdigit() else 0,
            }
        }
        save_profile(profile)
        return f"\nProfile saved for {name}! You can now search for jobs, evaluate them, and generate tailored resumes."

    def greet(self) -> str:
        context = self.memory.get_context_for_query("morning")
        prompt = f"""You are the JobHunt AI assistant. Based on this context, greet the user
and propose what to work on next. Be warm but direct.

CONTEXT:
{context}

Start with a brief greeting and suggest the most valuable next action."""
        return self.call_model(SUPERVISOR_PROMPT, prompt)


def main_loop():
    agent = JobHuntAgent()
    print("\n=== JobHunt AI Agent System v1.0 ===")
    print("Type 'help' for commands, 'exit' to quit.\n")

    greeting = agent.greet()
    print(f"\n{greeting}\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "bye"):
            print("Goodbye! Good luck with your job search!")
            break
        if user_input.lower() == "help":
            print(_help_text())
            continue

        response = agent.process(user_input)
        print(f"\n--- JobHunt AI ---\n{response}\n------------------\n")


def _help_text():
    return """JobHunt AI Commands:
  setup profile              — Start the profile setup wizard (multi-step)
  search <query>             — Scan job boards for <query>
  evaluate                   — Score and rank pending jobs (A-F + G framework)
  rank                       — Show top matched jobs
  tailor <job_id>            — Generate tailored resume (HTML template → PDF)
  cover letter <job_id>      — Write a cover letter with JD-mapped proof points
  apply <job_id>             — Create application package
  applications               — List all applications
  interview questions <id>   — Generate STAR+R interview questions
  mock interview <job_id>    — Start mock interview
  story bank                 — View/manage STAR+R story bank
  red flags <job_id>         — Prepare answers for red-flag questions
  research <company>         — Research a company for interview prep
  network <action>           — Draft networking messages
  dashboard                  — Show stats dashboard
  daily                      — Daily summary
  weekly                     — Weekly report
  session complete: ...      — Log a session (structured command)

  PASTE A JD OR URL          — Auto-pipeline: full A-F + G eval + report + PDF + tracker

  help                       — Show this help
  exit                       — Quit"""


if __name__ == "__main__":
    main_loop()
