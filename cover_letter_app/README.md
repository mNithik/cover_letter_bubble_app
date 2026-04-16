# Cover Letter Generator MVP

Lightweight app to generate tailored cover letters and export both `.docx` and `.pdf`.

## Features

- Stores one base profile in `data/profile.json`
- Stores one master resume in `data/master_resume.txt`
- Stores one editable template in `data/template.txt`
- Generates a custom cover letter from job description + role + company
- Supports tone choices: formal, confident, simple
- Supports internship/full-time mode
- Exports `.docx` and `.pdf`
- Saves previous letters in `data/saved_letters.json`

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Local AI setup (no per-call billing)

Install and run Ollama, then pull a model:

```bash
ollama pull llama3.1
```

By default, the app uses:

- `OLLAMA_BASE_URL=http://localhost:11434`
- `OLLAMA_MODEL=llama3.1`

Optional overrides:

```bash
set OLLAMA_BASE_URL=http://localhost:11434
set OLLAMA_MODEL=llama3.1
```

If Ollama is unavailable, the app automatically uses a template-based fallback generator.

## Run

```bash
streamlit run app.py
```

## Floating bubble desktop app

For a Grammarly-style floating launcher with quick export:

```bash
python bubble_app.py
```

Features:

- Always-on-top draggable bubble
- Click bubble to open/close panel
- Global hotkey: `Ctrl+Shift+L`
- Minimize back to bubble
- Export naming format: `company_cover_letter.pdf` (and `.docx`)

For native drag-and-drop from the in-app library, use the Qt version:

```bash
python bubble_qt.py
```
