from __future__ import annotations

import os
import re
from typing import Any

import requests


def generate_cover_letter(
    *,
    profile: dict[str, Any],
    resume_text: str,
    template_text: str,
    job_description: str,
    company: str,
    role: str,
    tone: str,
    hiring_manager: str,
    internship_mode: bool,
) -> str:
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1").strip()
    if ollama_model:
        letter = _ollama_letter(
            model=ollama_model,
            profile=profile,
            resume_text=resume_text,
            template_text=template_text,
            job_description=job_description,
            company=company,
            role=role,
            tone=tone,
            hiring_manager=hiring_manager,
            internship_mode=internship_mode,
        )
        if letter:
            return letter

    return _template_fallback(
        profile=profile,
        resume_text=resume_text,
        template_text=template_text,
        job_description=job_description,
        company=company,
        role=role,
        hiring_manager=hiring_manager,
        internship_mode=internship_mode,
    )


def _ollama_letter(
    *,
    model: str,
    profile: dict[str, Any],
    resume_text: str,
    template_text: str,
    job_description: str,
    company: str,
    role: str,
    tone: str,
    hiring_manager: str,
    internship_mode: bool,
) -> str | None:
    mode = "internship" if internship_mode else "full-time"
    greeting = hiring_manager if hiring_manager.strip() else "Hiring Manager"
    prompt = f"""
You are writing one high-quality cover letter.
Keep facts consistent with the base profile and resume. Do not invent employers, years, or technologies.
Use a {tone} tone.
Target: {mode}.

Profile:
{profile}

Master resume:
{resume_text}

Job description:
{job_description}

Template style:
{template_text}

Constraints:
- Company: {company}
- Role: {role}
- Greeting name: {greeting}
- 250-380 words
- Professional but human
- Include clear fit to role and company
- End with concise call to action
- Return only the final letter text
""".strip()

    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    try:
        response = requests.post(
            f"{base_url}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.4},
            },
            timeout=90,
        )
        response.raise_for_status()
        data = response.json()
        output = (data.get("response") or "").strip()
        return output or None
    except requests.RequestException:
        return None


def _template_fallback(
    *,
    profile: dict[str, Any],
    resume_text: str,
    template_text: str,
    job_description: str,
    company: str,
    role: str,
    hiring_manager: str,
    internship_mode: bool,
) -> str:
    skills = _extract_keywords(resume_text, limit=4)
    jd_keywords = _extract_keywords(job_description, limit=6)
    mode_hint = (
        "I am especially interested in learning quickly and contributing to real product impact."
        if internship_mode
        else "I am ready to contribute from day one and grow with your team."
    )
    greeting_name = hiring_manager.strip() or "Hiring Manager"

    replacements = {
        "greeting_name": greeting_name,
        "role": role or "the role",
        "company": company or "your company",
        "highlights": ", ".join(skills) or "relevant technical and project experience",
        "company_need": ", ".join(jd_keywords[:3]) or "the priorities in this role",
        "evidence": "delivered projects with measurable results and collaborated effectively with teams",
        "company_reason": mode_hint,
        "full_name": profile.get("full_name", ""),
        "email": profile.get("email", ""),
        "linkedin": profile.get("linkedin", ""),
        "github": profile.get("github", ""),
    }
    return _safe_format(template_text, replacements)


def _extract_keywords(text: str, limit: int) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z0-9+#.-]{2,}", text)
    stop = {
        "with",
        "that",
        "have",
        "this",
        "will",
        "from",
        "your",
        "their",
        "experience",
        "years",
        "team",
        "role",
        "work",
    }
    seen = []
    for w in words:
        lw = w.lower()
        if lw in stop:
            continue
        if lw not in [s.lower() for s in seen]:
            seen.append(w)
        if len(seen) >= limit:
            break
    return seen


def _safe_format(template_text: str, values: dict[str, str]) -> str:
    output = template_text
    for key, value in values.items():
        output = output.replace(f"{{{key}}}", value)
    return output
