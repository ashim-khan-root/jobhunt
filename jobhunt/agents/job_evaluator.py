"""Job Evaluator Agent — A-F + G evaluation with archetype detection and legitimacy check."""

import json
from ..memory.database import get_jobs, get_profile, save_evaluation, get_top_evaluations, get_job_by_id
from ..prompts import JOB_EVALUATOR_PROMPT


ARCHETYPES = {
    "ai_ml": ["model", "training", "inference", "ml pipeline", "data science", "deep learning", "nlp", "llm", "fine-tun"],
    "backend": ["api", "microservices", "distributed", "infrastructure", "database", "server", "scalab"],
    "frontend": ["react", "vue", "angular", "css", "responsive", "component", "ui ", "ux"],
    "devops_sre": ["ci/cd", "kubernetes", "docker", "monitoring", "incident", "terraform", "aws", "gcp", "azure"],
    "product_manager": ["prd", "roadmap", "discovery", "stakeholder", "product manager", "user story"],
    "solutions_architect": ["architecture", "enterprise", "integration", "design", "systems architect"],
    "data_engineer": ["etl", "pipeline", "warehouse", "spark", "sql", "data engineer", "airflow"],
    "security": ["penetration", "owasp", "compliance", "audit", "security engineer", "soc"],
}


class JobEvaluatorAgent:
    def __init__(self, llm_call):
        self.llm = llm_call

    def detect_archetype(self, job: dict) -> str:
        text = f"{job.get('title', '')} {job.get('description', '')} {' '.join(job.get('requirements', []))}".lower()
        scores = {}
        for arch, keywords in ARCHETYPES.items():
            scores[arch] = sum(1 for kw in keywords if kw in text)
        best = max(scores, key=scores.get)
        return best if scores[best] > 0 else "general"

    def full_evaluation(self, job: dict, profile: dict = None) -> dict:
        profile = profile or get_profile() or {}
        prefs = profile.get("preferences", {})
        skills = profile.get("skills", [])
        experience = profile.get("experience", [])
        archetype = self.detect_archetype(job)

        if self.llm:
            prompt = f"""{JOB_EVALUATOR_PROMPT}

USER PROFILE:
Name: {profile.get('name', 'N/A')}
Headline: {profile.get('headline', 'N/A')}
Skills: {', '.join(skills)}
Experience: {json.dumps(experience[:5], indent=2)[:2000]}
Target Roles: {prefs.get('target_roles', [])}
Salary Range: {prefs.get('salary_min', '?')} - {prefs.get('salary_max', '?')}
Location: {prefs.get('locations', [])}
Remote: {prefs.get('remote', 'any')}

DETECTED ARCHETYPE: {archetype}

JOB:
Title: {job.get('title', 'N/A')}
Company: {job.get('company', 'N/A')}
Location: {job.get('location', 'N/A')}
Remote: {job.get('remote', False)}
Salary: {job.get('salary_min', 'N/A')} - {job.get('salary_max', 'N/A')}
Description: {job.get('description', 'N/A')[:2000]}
Requirements: {', '.join(job.get('requirements', []))}

Perform the full A-F + G evaluation. Return ONLY valid JSON matching the output format."""

            result = self.llm(JOB_EVALUATOR_PROMPT, prompt)
            try:
                data = json.loads(result)
            except json.JSONDecodeError:
                data = self._heuristic_full_eval(job, profile, prefs, archetype)
        else:
            data = self._heuristic_full_eval(job, profile, prefs, archetype)

        if "archetype" not in data:
            data["archetype"] = archetype

        global_score = data.get("global_score", data.get("composite_score", 5))
        if isinstance(global_score, (int, float)) and global_score > 5:
            global_score = global_score / 2
        data["global_score"] = round(global_score, 1)

        recommendation = "apply" if global_score >= 4.0 else ("maybe" if global_score >= 3.0 else "skip")
        data["recommendation"] = recommendation
        data["auto_rejected"] = global_score < 3.0

        eval_result = {
            "job_id": job.get("id", ""),
            "archetype": archetype,
            "scores": {
                "role_fit": data.get("blocks", {}).get("B_match", {}).get("match_score", 5) if isinstance(data.get("blocks", {}).get("B_match"), dict) else 5,
                "skills_match": 5,
                "compensation": data.get("blocks", {}).get("D_comp", {}).get("comp_score", 5) if isinstance(data.get("blocks", {}).get("D_comp"), dict) else 5,
                "company_stability": 5,
                "growth": 5,
                "location": 5,
                "culture": data.get("blocks", {}).get("A_summary", {}).get("culture_score", 5) if isinstance(data.get("blocks", {}).get("A_summary"), dict) else 5,
                "urgency": 5
            },
            "composite_score": data["global_score"],
            "reasoning": self._extract_reasoning(data),
            "recommendation": recommendation,
            "auto_rejected": data["auto_rejected"],
            "legitimacy_tier": data.get("legitimacy_tier", "Unknown"),
            "blocks": data.get("blocks", {})
        }
        return eval_result

    def _heuristic_full_eval(self, job: dict, profile: dict, prefs: dict, archetype: str) -> dict:
        skills = set(profile.get("skills", []))
        reqs = set(job.get("requirements", []))
        overlap = len(skills & reqs) / max(len(reqs), 1)

        title = job.get("title", "").lower()
        target_roles = [r.lower() for r in prefs.get("target_roles", [])]
        role_fit = 0.8 if any(r in title for r in target_roles) else 0.5

        loc = job.get("location", "").lower()
        target_locs = [l.lower() for l in prefs.get("locations", [])]
        remote = job.get("remote", False)
        loc_score = 0.9 if remote else (0.8 if any(l in loc for l in target_locs) else 0.4)

        global_score = (role_fit * 0.3 + overlap * 0.3 + loc_score * 0.2 + 0.5 * 0.2) * 5

        return {
            "archetype": archetype,
            "blocks": {
                "A_summary": {"archetype": archetype, "tl_dr": f"{job.get('title', '')} at {job.get('company', '')}"},
                "B_match": {"match_score": round(overlap * 10, 1), "gaps": []},
                "C_level": {"detected_level": "mid-senior", "strategy": "Standard positioning"},
                "D_comp": {"comp_score": 5, "note": "No salary data available"},
                "E_customization": {"changes": []},
                "F_interview": {"stories": []},
                "G_legitimacy": {"tier": "Unknown", "signals": []}
            },
            "global_score": round(min(global_score, 5), 1),
            "legitimacy_tier": "Unknown"
        }

    def _extract_reasoning(self, data: dict) -> str:
        blocks = data.get("blocks", {})
        parts = []
        if blocks.get("A_summary", {}).get("tl_dr"):
            parts.append(blocks["A_summary"]["tl_dr"])
        if blocks.get("B_match", {}).get("gaps"):
            parts.append(f"Gaps: {', '.join(str(g) for g in blocks['B_match']['gaps'][:3])}")
        if blocks.get("G_legitimacy", {}).get("tier"):
            parts.append(f"Legitimacy: {blocks['G_legitimacy']['tier']}")
        return " | ".join(parts) if parts else f"Score: {data.get('global_score', '?')}/5"

    def evaluate_pending(self, threshold: float = 3.0) -> list:
        profile = get_profile() or {}
        unevaluated = [j for j in get_jobs(50) if not j.get("evaluated")]
        results = []
        for job in unevaluated:
            eval_result = self.full_evaluation(job, profile)
            save_evaluation(eval_result)
            results.append(eval_result)
        return results

    def get_ranked(self, limit: int = 10) -> list:
        return get_top_evaluations(limit)

    def handle(self, action: str, args: dict = None) -> str:
        args = args or {}
        if action == "evaluate":
            results = self.evaluate_pending(args.get("threshold", 3.0))
            return f"Evaluated {len(results)} jobs (A-F + G framework).\n" + "\n".join(
                f"  [{r['composite_score']}/5] {r['recommendation']} | archetype={r.get('archetype','?')} | legitimacy={r.get('legitimacy_tier','?')}"
                for r in results
            )
        elif action == "ranked":
            ranked = self.get_ranked(args.get("limit", 10))
            return f"Top {len(ranked)} jobs:\n" + "\n".join(
                f"  [{r['composite_score']}/5] {r.get('title','')} @ {r.get('company','')} — {r.get('reasoning','')[:80]}"
                for r in ranked
            )
        elif action == "score_one":
            job = get_job_by_id(args.get("job_id", ""))
            if not job:
                return "Job not found."
            profile = get_profile() or {}
            eval_result = self.full_evaluation(job, profile, profile.get("preferences", {}))
            save_evaluation(eval_result)
            return json.dumps(eval_result, indent=2)
        elif action == "archetype":
            job = get_job_by_id(args.get("job_id", ""))
            if not job:
                return "Job not found."
            return f"Archetype: {self.detect_archetype(job)}"
        else:
            return "Available actions: evaluate, ranked, score_one, archetype"
