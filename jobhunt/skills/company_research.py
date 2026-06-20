"""Company research skill for interview prep and evaluation."""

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


def research_company(company_name: str) -> dict:
    info = {
        "company": company_name,
        "overview": "",
        "recent_news": [],
        "glassdoor_signals": "",
        "funding": "",
        "tech_stack": "",
        "culture_signals": ""
    }

    if HAS_DDGS:
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(f"{company_name} company overview about", max_results=5))
                if results:
                    info["overview"] = "\n".join(r.get("body", "")[:200] for r in results[:3])

                news = list(ddgs.text(f"{company_name} news 2024 2025", max_results=5))
                info["recent_news"] = [n.get("body", "")[:200] for n in news[:3]]

                funding = list(ddgs.text(f"{company_name} funding series investment", max_results=3))
                if funding:
                    info["funding"] = funding[0].get("body", "")[:300]

                tech = list(ddgs.text(f"{company_name} tech stack technology engineering", max_results=3))
                if tech:
                    info["tech_stack"] = tech[0].get("body", "")[:300]
        except Exception:
            pass

    if HAS_WEB:
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            resp = requests.get(f"https://www.google.com/search?q={company_name}+glassdoor+reviews", headers=headers, timeout=10)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "lxml")
                snippets = soup.select("div.BNeawe, span.st")
                if snippets:
                    info["glassdoor_signals"] = snippets[0].get_text(strip=True)[:300]
        except Exception:
            pass

    return info


def estimate_company_sizeSignals(company_name: str) -> str:
    if not HAS_DDGS:
        return "Research unavailable"
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(f"{company_name} employees team size", max_results=3))
            if results:
                return results[0].get("body", "")[:200]
    except Exception:
        pass
    return "Could not determine company size"
