"""Interview Coach Agent — STAR+R prep, mock interviews, company research, story bank."""

import json
from pathlib import Path
from ..memory.database import get_profile, save_interview, get_job_by_id
from ..prompts import INTERVIEW_COACH_PROMPT

BASE = Path(__file__).resolve().parent.parent.parent
INTERVIEW_DIR = BASE / "data" / "interview-prep"
INTERVIEW_DIR.mkdir(parents=True, exist_ok=True)


class InterviewCoachAgent:
    def __init__(self, llm_call):
        self.llm = llm_call

    def _load_story_bank(self) -> list:
        bank_path = INTERVIEW_DIR / "story-bank.md"
        if bank_path.exists():
            return bank_path.read_text(encoding="utf-8").split("\n---\n")
        return []

    def _save_to_story_bank(self, stories: list):
        bank_path = INTERVIEW_DIR / "story-bank.md"
        existing = self._load_story_bank()
        existing.extend(stories)
        bank_path.write_text("\n---\n".join(existing), encoding="utf-8")

    def generate_star_r_questions(self, job: dict, num_questions: int = 6) -> list:
        profile = get_profile() or {}
        story_bank = self._load_story_bank()

        prompt = f"""Generate {num_questions} interview questions using STAR+R format preparation.

Role: {job.get('title', 'N/A')} at {job.get('company', 'N/A')}
Description: {job.get('description', 'N/A')[:1200]}
Requirements: {', '.join(job.get('requirements', []))}
Applicant Skills: {', '.join(profile.get('skills', []))}

Existing stories in bank: {len(story_bank)} stories

Include a mix of:
- Behavioral (STAR+R format)
- Technical/domain-specific
- Culture fit
- Role-specific scenario questions

For each question, provide:
- The question
- Type (behavioral/technical/culture/scenario)
- Tips for a good answer
- Which existing story from the bank could be adapted (if any)

Return JSON: {{"questions": [{{"question": "...", "type": "...", "tips": "...", "adapts_story": "story index or null"}}]}}"""

        result = self.llm(INTERVIEW_COACH_PROMPT, prompt)
        try:
            data = json.loads(result)
            return data.get("questions", [])
        except json.JSONDecodeError:
            return [{"question": q, "type": "general", "tips": "", "adapts_story": None}
                    for q in result.split("\n") if q.strip()]

    def evaluate_star_r_answer(self, question: str, answer: str, job_context: str = "") -> dict:
        prompt = f"""Evaluate this interview answer using STAR+R format assessment.

Question: {question}
Answer: {answer}
Context: {job_context[:500]}

Score (1-10) on:
- Clarity (clear, concise)
- Specificity (concrete examples, not vague)
- STAR Structure (situation, task, action, result)
- Reflection (lessons learned, what would change)
- Relevance (directly addresses the question)
- Impact (quantifiable results)

The Reflection column is what separates senior from junior candidates.
Junior: describes what happened.
Senior: extracts lessons and shows growth.

Return JSON: {{"scores": {{"clarity": N, "specificity": N, "star_structure": N, "reflection": N, "relevance": N, "impact": N}}, "overall": N, "feedback": "...", "seniority_signal": "junior|mid|senior", "strengths": ["..."], "improvements": ["..."]}}"""

        result = self.llm("You are an interview coach. Score honestly and give actionable feedback.", prompt)
        try:
            return json.loads(result)
        except json.JSONDecodeError:
            return {"overall": 6, "feedback": result, "seniority_signal": "mid", "strengths": [], "improvements": []}

    def add_to_story_bank(self, question: str, answer: str, job_role: str = "") -> str:
        prompt = f"""Convert this Q&A into a STAR+R story for the story bank.

Question: {question}
Answer: {answer}
Role context: {job_role}

Extract:
- S (Situation): 1-2 sentences
- T (Task): 1 sentence
- A (Action): 2-3 bullet points of what YOU did
- R (Result): Quantifiable outcome
- Reflection: What was learned

Format as markdown with clear S/T/A/R/Reflection sections."""
        story = self.llm("You extract STAR+R stories from interview answers.", prompt)
        self._save_to_story_bank([story])
        return f"Story added to bank. Total stories: {len(self._load_story_bank())}"

    def start_mock_interview(self, job_id: str) -> dict:
        job = get_job_by_id(job_id)
        if not job:
            return {"error": "Job not found"}
        questions = self.generate_star_r_questions(job)
        return {
            "company": job.get("company", ""),
            "role": job.get("title", ""),
            "questions": questions,
            "total": len(questions),
            "instructions": "Answer each question using STAR+R format. I'll evaluate your response including the Reflection component."
        }

    def company_research(self, company: str) -> str:
        prompt = f"""Research {company} for interview preparation. Include:
1. Company mission/values
2. Recent news or achievements
3. Product/service overview
4. Company culture signals
5. Recent funding/hiring trends
6. Key talking points for an interview
7. Red flags to be aware of

Be concise but thorough."""
        return self.llm("You are a company research analyst. Be factual and concise.", prompt)

    def prepare_red_flag_answers(self, job: dict) -> list:
        profile = get_profile() or {}
        prompt = f"""Generate answers for common red-flag interview questions for this role.

Role: {job.get('title', '')} at {job.get('company', '')}
Applicant background: {profile.get('headline', '')}

Common red-flag questions:
1. Why did you leave your last job?
2. What's your biggest weakness?
3. Why employment gap?
4. Why are you switching careers?
5. Can you handle pressure?

For each, provide a concise, honest, strategic answer.
Return JSON: {{"red_flags": [{{"question": "...", "answer": "...", "strategy": "..."}}]}}"""

        result = self.llm("You prepare answers for difficult interview questions.", prompt)
        try:
            return json.loads(result).get("red_flags", [])
        except json.JSONDecodeError:
            return []

    def handle(self, action: str, args: dict = None) -> str:
        args = args or {}
        if action == "questions":
            job_id = args.get("job_id", "")
            job = get_job_by_id(job_id)
            if not job:
                return "Job not found."
            questions = self.generate_star_r_questions(job, args.get("num", 6))
            return f"STAR+R Interview Questions for {job['title']} @ {job['company']}:\n\n" + "\n\n".join(
                f"{i+1}. [{q.get('type','?')}] {q['question']}\n   Tips: {q.get('tips', '')}\n   Adapts story: {q.get('adapts_story', 'new')}"
                for i, q in enumerate(questions)
            )
        elif action == "evaluate":
            result = self.evaluate_star_r_answer(
                args.get("question", ""), args.get("answer", ""),
                args.get("context", "")
            )
            if result.get("seniority_signal"):
                result["note"] = f"Seniority signal: {result['seniority_signal']}. {'Good reflection component.' if result.get('scores', {}).get('reflection', 0) >= 7 else 'Add more reflection to signal seniority.'}"
            return json.dumps(result, indent=2)
        elif action == "add_story":
            return self.add_to_story_bank(
                args.get("question", ""), args.get("answer", ""),
                args.get("role", "")
            )
        elif action == "story_bank":
            stories = self._load_story_bank()
            return f"Story bank: {len(stories)} stories\n" + "\n---\n".join(s[:200] for s in stories[:5])
        elif action == "mock":
            result = self.start_mock_interview(args.get("job_id", ""))
            if "error" in result:
                return result["error"]
            return f"Mock Interview (STAR+R): {result['role']} @ {result['company']}\n{result['total']} questions prepared.\n\n" + "\n".join(
                f"Q{i+1}: {q['question']}" for i, q in enumerate(result['questions'])
            )
        elif action == "research":
            return self.company_research(args.get("company", ""))
        elif action == "red_flags":
            job_id = args.get("job_id", "")
            job = get_job_by_id(job_id) if job_id else {}
            flags = self.prepare_red_flag_answers(job or {})
            return "Red Flag Answers:\n" + "\n".join(
                f"Q: {f['question']}\nA: {f['answer']}\nStrategy: {f['strategy']}\n"
                for f in flags
            )
        else:
            return "Available actions: questions, evaluate, add_story, story_bank, mock, research, red_flags"
