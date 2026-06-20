"""Job Scanner Agent — searches and scrapes job listings."""

import hashlib
import json
from datetime import datetime, timezone
from ..memory.database import save_jobs, get_jobs, get_profile
from ..memory.vector_store import VectorStore

try:
    from ddgs import DDGS
    HAS_DDGS = True
except ImportError:
    HAS_DDGS = False

try:
    import requests
    from bs4 import BeautifulSoup
    HAS_WEB = True
except ImportError:
    HAS_WEB = False


class JobScannerAgent:
    def __init__(self, llm_call=None):
        self.llm = llm_call
        self.vs = VectorStore()

    def _hash_job(self, title, company, location):
        raw = f"{title.lower().strip()}|{company.lower().strip()}|{location.lower().strip()}"
        return hashlib.md5(raw.encode()).hexdigest()[:12]

    def search_duckduckgo(self, query: str, max_results: int = 15) -> list:
        if not HAS_DDGS:
            return []
        jobs = []
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(f"{query} job", max_results=max_results))
                for r in results:
                    jobs.append({
                        "title": r.get("title", ""),
                        "company": "",
                        "location": "",
                        "url": r.get("href", ""),
                        "description": r.get("body", ""),
                        "source": "duckduckgo",
                        "requirements": []
                    })
        except Exception:
            pass
        return jobs

    def search_google_jobs(self, query: str, location: str = "", max_results: int = 10) -> list:
        if not HAS_WEB:
            return []
        jobs = []
        try:
            search_url = f"https://www.google.com/search?q={query}+jobs+{location}&ibp=htl;jobs"
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            resp = requests.get(search_url, headers=headers, timeout=15)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "lxml")
                cards = soup.select("div.iFjolb, div[jscontroller]")
                for card in cards[:max_results]:
                    title_el = card.select_one("div.BjJfJf, h3")
                    company_el = card.select_one("div.vNEEBe, div.nJlQNd")
                    loc_el = card.select_one("div.Qk80Jf, div.adddSd")
                    link_el = card.select_one("a")
                    if title_el:
                        jobs.append({
                            "title": title_el.get_text(strip=True),
                            "company": company_el.get_text(strip=True) if company_el else "",
                            "location": loc_el.get_text(strip=True) if loc_el else "",
                            "url": link_el["href"] if link_el and link_el.get("href") else "",
                            "description": "",
                            "source": "google_jobs",
                            "requirements": []
                        })
        except Exception:
            pass
        return jobs

    def search_linkedin(self, query: str, location: str = "", max_results: int = 10) -> list:
        if not HAS_WEB:
            return []
        jobs = []
        try:
            search_url = f"https://www.linkedin.com/jobs/search/?keywords={query}&location={location}"
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            resp = requests.get(search_url, headers=headers, timeout=15)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "lxml")
                cards = soup.select("div.base-card, li.react-job-card")
                for card in cards[:max_results]:
                    title_el = card.select_one("h3.base-search-card__title, a.job-card-container__link")
                    company_el = card.select_one("h4.base-search-card__subtitle, a.hidden-nested-link")
                    loc_el = card.select_one("span.job-search-card__location")
                    link_el = card.select_one("a.base-card__full-link, a.job-card-container__link")
                    if title_el:
                        jobs.append({
                            "title": title_el.get_text(strip=True),
                            "company": company_el.get_text(strip=True) if company_el else "",
                            "location": loc_el.get_text(strip=True) if loc_el else "",
                            "url": link_el["href"] if link_el and link_el.get("href") else "",
                            "description": "",
                            "source": "linkedin",
                            "requirements": []
                        })
        except Exception:
            pass
        return jobs

    def search_indeed(self, query: str, location: str = "", max_results: int = 10) -> list:
        if not HAS_WEB:
            return []
        jobs = []
        try:
            search_url = f"https://www.indeed.com/jobs?q={query}&l={location}"
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            resp = requests.get(search_url, headers=headers, timeout=15)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "lxml")
                cards = soup.select("div.job_seen_beacon, div.jobsearch-ResultsList div.result")
                for card in cards[:max_results]:
                    title_el = card.select_one("h2.jobTitle a, a.jcs-JobTitle")
                    company_el = card.select_one("span.companyName, span.dataHeaderCompany")
                    loc_el = card.select_one("div.companyLocation, span.location")
                    if title_el:
                        href = title_el.get("href", "")
                        full_url = f"https://www.indeed.com{href}" if href.startswith("/") else href
                        jobs.append({
                            "title": title_el.get_text(strip=True),
                            "company": company_el.get_text(strip=True) if company_el else "",
                            "location": loc_el.get_text(strip=True) if loc_el else "",
                            "url": full_url,
                            "description": "",
                            "source": "indeed",
                            "requirements": []
                        })
        except Exception:
            pass
        return jobs

    def extract_requirements(self, description: str) -> list:
        if not self.llm or not description:
            return []
        prompt = f"""Extract key skill requirements from this job description as a comma-separated list.
Only include specific skills, technologies, and qualifications mentioned.

JOB DESCRIPTION:
{description[:2000]}

Return ONLY the comma-separated list, nothing else."""
        result = self.llm("You extract job requirements.", prompt)
        return [s.strip() for s in result.split(",") if s.strip()]

    def scan_all(self, query: str, location: str = "", max_per_source: int = 10) -> list:
        all_jobs = []
        profile = get_profile()
        skills = profile.get("skills", []) if profile else []

        sources = [
            ("DuckDuckGo", lambda: self.search_duckduckgo(query, max_per_source)),
            ("Google Jobs", lambda: self.search_google_jobs(query, location, max_per_source)),
            ("LinkedIn", lambda: self.search_linkedin(query, location, max_per_source)),
            ("Indeed", lambda: self.search_indeed(query, location, max_per_source)),
        ]

        for name, search_fn in sources:
            try:
                results = search_fn()
                all_jobs.extend(results)
            except Exception:
                continue

        seen = set()
        unique = []
        for job in all_jobs:
            jid = self._hash_job(job["title"], job["company"], job["location"])
            if jid not in seen:
                seen.add(jid)
                job["id"] = jid
                job["scraped_at"] = datetime.now(timezone.utc).isoformat()
                job["posted_date"] = ""
                job["remote"] = False
                job["salary_min"] = None
                job["salary_max"] = None
                if not job.get("requirements") and job.get("description"):
                    job["requirements"] = self.extract_requirements(job["description"])
                unique.append(job)

        save_jobs(unique)

        for job in unique:
            text = f"{job['title']} {job['company']} {job['location']} {job.get('description', '')[:500]}"
            self.vs.add_job(job["id"], text, {"source": job.get("source", ""), "company": job.get("company", "")})

        return unique

    def handle(self, action: str, args: dict = None) -> str:
        args = args or {}
        if action == "scan":
            jobs = self.scan_all(
                args.get("query", "software engineer"),
                args.get("location", ""),
                args.get("max_per_source", 10)
            )
            return f"Found {len(jobs)} unique jobs:\n" + "\n".join(
                f"  [{j.get('source','?')}] {j['title']} @ {j['company']} — {j['url'][:60]}"
                for j in jobs[:15]
            )
        elif action == "list":
            jobs = get_jobs(args.get("limit", 20))
            return f"Jobs in database: {len(jobs)}\n" + "\n".join(
                f"  {j['id']}: {j['title']} @ {j['company']}" for j in jobs
            )
        else:
            return "Available actions: scan, list"
