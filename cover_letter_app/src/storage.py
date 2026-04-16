from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PROFILE_PATH = DATA_DIR / "profile.json"
RESUME_PATH = DATA_DIR / "master_resume.txt"
TEMPLATE_PATH = DATA_DIR / "template.txt"
LETTERS_PATH = DATA_DIR / "saved_letters.json"


def ensure_data_files() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not PROFILE_PATH.exists():
        default_profile = {
            "full_name": "Your Name",
            "email": "you@example.com",
            "linkedin": "https://linkedin.com/in/your-handle",
            "github": "https://github.com/your-handle",
            "address_line": "City, State",
            "phone": "",
        }
        _write_json(PROFILE_PATH, default_profile)
    if not RESUME_PATH.exists():
        RESUME_PATH.write_text(
            "Paste your master resume here.\n"
            "Include education, experience, projects, and skills.\n",
            encoding="utf-8",
        )
    if not TEMPLATE_PATH.exists():
        TEMPLATE_PATH.write_text(
            (
                "Dear {greeting_name},\n\n"
                "I am excited to apply for the {role} role at {company}. "
                "With my background in {highlights}, I can contribute to {company_need}.\n\n"
                "In previous work, I have {evidence}. I am especially drawn to this opportunity because "
                "{company_reason}.\n\n"
                "Thank you for your time and consideration. I would welcome the chance to discuss how my "
                "experience aligns with your needs.\n\n"
                "Sincerely,\n"
                "{full_name}\n"
                "{email} | {linkedin} | {github}"
            ),
            encoding="utf-8",
        )
    if not LETTERS_PATH.exists():
        _write_json(LETTERS_PATH, {"letters": []})


def load_profile() -> dict[str, Any]:
    return _read_json(PROFILE_PATH)


def save_profile(profile: dict[str, Any]) -> None:
    _write_json(PROFILE_PATH, profile)


def load_resume() -> str:
    return RESUME_PATH.read_text(encoding="utf-8")


def save_resume(resume_text: str) -> None:
    RESUME_PATH.write_text(resume_text, encoding="utf-8")


def load_template() -> str:
    return TEMPLATE_PATH.read_text(encoding="utf-8")


def save_template(template_text: str) -> None:
    TEMPLATE_PATH.write_text(template_text, encoding="utf-8")


def save_letter_record(
    company: str, role: str, tone: str, letter_text: str, job_description: str
) -> None:
    payload = _read_json(LETTERS_PATH)
    payload["letters"].append(
        {
            "company": company,
            "role": role,
            "tone": tone,
            "letter_text": letter_text,
            "job_description": job_description,
            "created_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        }
    )
    _write_json(LETTERS_PATH, payload)


def load_saved_letters() -> list[dict[str, Any]]:
    payload = _read_json(LETTERS_PATH)
    return payload.get("letters", [])


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, content: dict[str, Any]) -> None:
    path.write_text(json.dumps(content, indent=2), encoding="utf-8")
