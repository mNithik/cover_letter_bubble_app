from __future__ import annotations

import re

import streamlit as st

from src.exporter import build_docx_bytes, build_pdf_bytes
from src.generator import generate_cover_letter
from src.storage import (
    ensure_data_files,
    load_profile,
    load_resume,
    load_saved_letters,
    load_template,
    save_letter_record,
    save_profile,
    save_resume,
    save_template,
)

st.set_page_config(page_title="Cover Letter Generator", page_icon="✉️", layout="wide")
ensure_data_files()

st.title("Cover Letter Export Tool")
st.caption("Paste your final content and export clean files in one click.")

tab_quick_export, tab_generate, tab_profile, tab_history = st.tabs(
    ["Quick PDF Export", "Generate Letter", "Profile + Resume Setup", "Saved Letters"]
)

with tab_quick_export:
    st.subheader("Paste content from ChatGPT and export")
    company_name = st.text_input(
        "Company name",
        key="quick_company",
        placeholder="Example: Microsoft",
    )
    pasted_letter = st.text_area(
        "Cover letter content",
        key="quick_letter",
        height=360,
        placeholder="Paste your final cover letter text here...",
    )
    if pasted_letter.strip():
        file_base = _slugify(company_name or "company") + "_cover_letter"
        pdf_bytes = build_pdf_bytes(pasted_letter)
        docx_bytes = build_docx_bytes(pasted_letter, load_profile().get("full_name", ""))
        c1, c2 = st.columns(2)
        with c1:
            st.download_button(
                "Download PDF",
                data=pdf_bytes,
                file_name=f"{file_base}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        with c2:
            st.download_button(
                "Download DOCX",
                data=docx_bytes,
                file_name=f"{file_base}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
    else:
        st.info("Paste a cover letter to enable export buttons.")

with tab_profile:
    st.subheader("Base Profile")
    profile = load_profile()
    col1, col2 = st.columns(2)
    with col1:
        full_name = st.text_input("Full name", value=profile.get("full_name", ""))
        email = st.text_input("Email", value=profile.get("email", ""))
        phone = st.text_input("Phone (optional)", value=profile.get("phone", ""))
    with col2:
        linkedin = st.text_input("LinkedIn", value=profile.get("linkedin", ""))
        github = st.text_input("GitHub", value=profile.get("github", ""))
        address_line = st.text_input(
            "Address format (single line)", value=profile.get("address_line", "")
        )

    if st.button("Save Profile", use_container_width=True):
        save_profile(
            {
                "full_name": full_name,
                "email": email,
                "phone": phone,
                "linkedin": linkedin,
                "github": github,
                "address_line": address_line,
            }
        )
        st.success("Profile saved.")

    st.subheader("Master Resume")
    resume_text = st.text_area("Paste your master resume", value=load_resume(), height=220)
    if st.button("Save Master Resume", use_container_width=True):
        save_resume(resume_text)
        st.success("Master resume saved.")

    st.subheader("Editable Cover Letter Template")
    template_text = st.text_area(
        "Template with placeholders",
        value=load_template(),
        height=220,
        help="Placeholders: {greeting_name}, {role}, {company}, {highlights}, {company_need}, {evidence}, {company_reason}, {full_name}, {email}, {linkedin}, {github}",
    )
    if st.button("Save Template", use_container_width=True):
        save_template(template_text)
        st.success("Template saved.")

with tab_generate:
    st.subheader("Job Input")
    col1, col2 = st.columns([2, 1])
    with col1:
        company = st.text_input("Company name", placeholder="Example: Microsoft")
        role = st.text_input("Role title", placeholder="Example: Software Engineer Intern")
    with col2:
        tone = st.selectbox("Tone", ["formal", "confident", "simple"], index=1)
        version = st.selectbox("Version", ["full-time", "internship"], index=0)

    hiring_manager = st.text_input(
        "Hiring manager name (optional)", placeholder="Example: Priya Sharma"
    )
    job_link = st.text_input("Job link (optional)")
    job_description = st.text_area("Job description", height=260)

    if "generated_letter" not in st.session_state:
        st.session_state.generated_letter = ""

    if st.button("Generate", type="primary", use_container_width=True):
        if not job_description.strip():
            st.error("Please paste a job description before generating.")
        else:
            if job_link.strip():
                job_description = f"Job link: {job_link.strip()}\n\n{job_description}"
            letter = generate_cover_letter(
                profile=load_profile(),
                resume_text=load_resume(),
                template_text=load_template(),
                job_description=job_description,
                company=company,
                role=role,
                tone=tone,
                hiring_manager=hiring_manager,
                internship_mode=version == "internship",
            )
            st.session_state.generated_letter = letter
            save_letter_record(
                company=company or "Unknown Company",
                role=role or "Unknown Role",
                tone=tone,
                letter_text=letter,
                job_description=job_description,
            )
            st.success("Letter generated and saved.")

    if st.session_state.generated_letter:
        st.subheader("Preview")
        preview = st.text_area(
            "Generated cover letter",
            value=st.session_state.generated_letter,
            height=360,
        )
        st.session_state.generated_letter = preview

        profile = load_profile()
        filename_base = _slugify(f"{company or 'company'}-{role or 'role'}-cover-letter")
        docx_bytes = build_docx_bytes(preview, profile.get("full_name", ""))
        pdf_bytes = build_pdf_bytes(preview)

        dcol1, dcol2 = st.columns(2)
        with dcol1:
            st.download_button(
                "Download .docx",
                data=docx_bytes,
                file_name=f"{filename_base}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        with dcol2:
            st.download_button(
                "Download .pdf",
                data=pdf_bytes,
                file_name=f"{filename_base}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

with tab_history:
    st.subheader("Saved Letters by Company")
    letters = list(reversed(load_saved_letters()))
    if not letters:
        st.info("No saved letters yet.")
    else:
        for idx, item in enumerate(letters, start=1):
            label = f"{idx}. {item.get('company', '')} - {item.get('role', '')} ({item.get('tone', '')})"
            with st.expander(label):
                st.caption(item.get("created_at", ""))
                st.text_area(
                    "Letter",
                    value=item.get("letter_text", ""),
                    height=220,
                    key=f"history_{idx}",
                )


def _slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value or "cover-letter"
