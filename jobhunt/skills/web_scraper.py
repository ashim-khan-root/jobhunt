"""Web scraping skill for job boards."""

try:
    import requests
    from bs4 import BeautifulSoup
    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False


def fetch_page(url: str, timeout: int = 15) -> dict:
    if not HAS_DEPS:
        return {"error": "requests/bs4 not installed"}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
        return {
            "status": resp.status_code,
            "text": resp.text[:50000],
            "url": resp.url
        }
    except Exception as e:
        return {"error": str(e)}


def extract_text(html: str) -> str:
    if not HAS_DEPS:
        return html[:5000]
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)[:10000]


def extract_job_description(url: str) -> dict:
    page = fetch_page(url)
    if "error" in page:
        return page
    text = extract_text(page["text"])
    return {
        "url": url,
        "text": text[:5000],
        "status": page["status"]
    }
