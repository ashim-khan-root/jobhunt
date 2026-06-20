"""Job description parser and keyword extraction skill."""

import re
from collections import Counter


def parse_job_description(jd_text: str) -> dict:
    lines = jd_text.strip().split("\n")
    title = lines[0].strip() if lines else ""
    sections = {}
    current_section = "general"
    for line in lines[1:]:
        line = line.strip()
        if not line:
            continue
        if re.match(r"^(requirements|qualifications|skills|responsibilities|about|what you.?ll do|we offer|benefits)[:\s]*$", line, re.I):
            current_section = line.lower().rstrip(":")
            sections[current_section] = []
        elif current_section in sections:
            sections[current_section].append(line)
        else:
            if "general" not in sections:
                sections["general"] = []
            sections["general"].append(line)

    return {
        "title": title,
        "sections": sections,
        "raw_text": jd_text
    }


def extract_keywords(jd_text: str, top_n: int = 20) -> list:
    tech_keywords = [
        "python", "java", "javascript", "typescript", "react", "angular", "vue",
        "node", "express", "django", "flask", "fastapi", "spring", "springboot",
        "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ci/cd",
        "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
        "machine learning", "deep learning", "nlp", "data science", "ai",
        "rest", "graphql", "microservices", "agile", "scrum", "jira",
        "git", "linux", "bash", "html", "css", "sass", "tailwind",
        "pytorch", "tensorflow", "pandas", "numpy", "scikit-learn",
        "figma", "sketch", "photoshop", "illustrator", "ux", "ui",
        "swift", "kotlin", "flutter", "react native", " xamarin",
        "devops", "sre", "monitoring", "grafana", "prometheus",
        "security", "penetration testing", "owasp", "soc",
        "project management", "leadership", "communication", "teamwork"
    ]
    text_lower = jd_text.lower()
    found = []
    for kw in tech_keywords:
        if kw in text_lower:
            found.append(kw)

    words = re.findall(r"\b[A-Za-z+#]{2,20}\b", jd_text)
    freq = Counter(w.lower() for w in words)
    for word, count in freq.most_common(30):
        if word not in found and count >= 2 and word not in {"the", "and", "for", "with", "this", "that", "are", "you", "will", "our", "can", "has", "have", "from", "your"}:
            found.append(word)

    return found[:top_n]


def match_skills(jd_keywords: list, user_skills: list) -> dict:
    jd_set = set(k.lower() for k in jd_keywords)
    user_set = set(s.lower() for s in user_skills)
    matched = jd_set & user_set
    missing = jd_set - user_set
    extra = user_set - jd_set
    return {
        "matched": list(matched),
        "missing": list(missing),
        "extra": list(extra),
        "match_pct": round(len(matched) / max(len(jd_set), 1) * 100, 1)
    }
