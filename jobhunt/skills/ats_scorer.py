"""ATS scoring simulator skill."""

import re


def score_ats(resume_text: str, job_keywords: list) -> dict:
    resume_lower = resume_text.lower()
    matched = []
    missing = []

    for kw in job_keywords:
        if kw.lower() in resume_lower:
            matched.append(kw)
        else:
            missing.append(kw)

    keyword_score = len(matched) / max(len(job_keywords), 1) * 100

    format_issues = []
    if len(resume_text) > 6000:
        format_issues.append("Resume may be too long (>3 pages)")
    if re.search(r"\t", resume_text):
        format_issues.append("Contains tabs — ATS may not parse correctly")
    if re.search(r"[\u2022\u25cf\u25cb\u2023]", resume_text):
        format_issues.append("Contains special bullet characters — use simple dashes")
    if not re.search(r"(experience|education|skills)", resume_lower):
        format_issues.append("Missing standard section headings")

    section_headings = ["experience", "education", "skills", "projects", "summary", "objective"]
    found_headings = [h for h in section_headings if h in resume_lower]
    format_score = max(0, 100 - len(format_issues) * 15)

    sections_present = len(found_headings) / len(section_headings) * 100

    action_verbs = ["led", "managed", "developed", "implemented", "designed", "created",
                     "improved", "increased", "reduced", "delivered", "built", "launched"]
    verb_count = sum(1 for v in action_verbs if v in resume_lower)
    verb_score = min(verb_count / 6 * 100, 100)

    numbers = re.findall(r"\b\d+[%KMB]?\b", resume_text)
    quant_score = min(len(numbers) / 5 * 100, 100)

    overall = (keyword_score * 0.40 +
               format_score * 0.20 +
               sections_present * 0.15 +
               verb_score * 0.15 +
               quant_score * 0.10)

    return {
        "overall_score": round(overall, 1),
        "keyword_score": round(keyword_score, 1),
        "format_score": round(format_score, 1),
        "sections_score": round(sections_present, 1),
        "action_verb_score": round(verb_score, 1),
        "quantification_score": round(quant_score, 1),
        "keywords_matched": matched,
        "keywords_missing": missing,
        "format_issues": format_issues,
        "recommendations": _generate_recommendations(overall, keyword_score, format_issues, missing)
    }


def _generate_recommendations(overall, keyword_score, format_issues, missing):
    recs = []
    if keyword_score < 60:
        recs.append("Add more keywords from the job description to your resume")
    if format_issues:
        recs.append("Fix formatting issues for better ATS parsing")
    if missing:
        recs.append(f"Consider adding these missing skills: {', '.join(missing[:5])}")
    if overall < 70:
        recs.append("Resume needs significant optimization for this role")
    elif overall < 85:
        recs.append("Good base — minor improvements needed")
    else:
        recs.append("Strong ATS score — resume is well-optimized")
    return recs
