"""Email and LinkedIn message generation skill."""


def generate_application_answer(question: str, job_title: str, company: str,
                                 applicant_name: str, skills: list) -> str:
    prompt = f"""Answer this job application question concisely and authentically.

Question: {question}
Role: {job_title} at {company}
Applicant: {applicant_name}
Key Skills: {', '.join(skills[:8])}

Write a specific, authentic answer. Under 200 words. Use concrete examples."""
    return prompt


def generate_rejection_response(company: str, role: str) -> str:
    return f"""Dear Hiring Team at {company},

Thank you for considering my application for the {role} position. While I'm disappointed by the outcome, I appreciate the opportunity and the time you invested in the process.

I remain very interested in {company}'s mission and would welcome the chance to be considered for future roles that align with my skills. Please don't hesitate to reach out if a suitable position opens up.

Wishing you and the team continued success.

Best regards"""


def generate_salary_negotiation(company: str, role: str, offer_amount: int,
                                 market_rate: int, justification: str) -> str:
    return f"""Dear [Hiring Manager],

Thank you for the offer for the {role} position at {company}. I'm excited about the opportunity.

After researching market rates for this role and considering my experience, I'd like to discuss the compensation. Based on my findings, the market rate for this position is approximately ${market_rate:,}, and my qualifications include {justification}.

Would it be possible to discuss an adjusted compensation package? I'm confident we can find a number that reflects both the value I'll bring and aligns with the team's budget.

I look forward to your thoughts.

Best regards"""
