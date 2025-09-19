# app.py
import streamlit as st
import json, io
from transformers import pipeline
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm

st.set_page_config(page_title="AI Resume Builder (HuggingFace)", layout="wide")
st.title("Resume & Portfolio Builder — HuggingFace + Streamlit")

# Load Hugging Face summarizer
@st.cache_resource
def load_summarizer():
    return pipeline("summarization", model="facebook/bart-large-cnn")

summarizer = load_summarizer()

# --- Form for user input ---
with st.form("profile_form"):
    st.header("Personal Info")
    name = st.text_input("Full name")
    title = st.text_input("Job title")
    location = st.text_input("Location (City, Country)")
    email = st.text_input("Email")
    phone = st.text_input("Phone (optional)")
    linkedin = st.text_input("LinkedIn URL")
    github = st.text_input("GitHub URL")
    website = st.text_input("Portfolio URL")

    st.header("Skills")
    skills = st.text_area("Skills (comma separated)", "Python, PyTorch, Transformers, Docker")

    st.header("Projects (one per line)")
    projects_text = st.text_area(
        "Format: Title | short description | tech stack | repo link",
        height=120
    )

    st.header("Experience")
    experience = st.text_area("Work experience details (bullet points preferred)", height=200)

    st.header("Full Resume Text (optional)")
    resume_text = st.text_area("Paste your detailed resume text here", height=250)

    submitted = st.form_submit_button("Save Profile")

if submitted:
    profile = {
        "name": name,
        "title": title,
        "location": location,
        "email": email,
        "phone": phone,
        "linkedin": linkedin,
        "github": github,
        "website": website,
        "skills": skills,
        "projects": projects_text,
        "experience": experience,
        "resume_text": resume_text
    }
    st.session_state["profile"] = profile
    st.success("Profile saved in session!")

profile = st.session_state.get("profile", None)

# --- Hugging Face Summary ---
if profile and resume_text:
    st.subheader("AI-Generated Professional Summary (Hugging Face)")
    if st.button("Generate Summary"):
        with st.spinner("Generating summary..."):
            try:
                summary = summarizer(resume_text, max_length=100, min_length=30, do_sample=False)
                st.write(summary[0]['summary_text'])
                st.session_state["ai_summary"] = summary[0]['summary_text']
            except Exception as e:
                st.error(f"Error: {e}")

# --- Export JSON ---
if profile:
    st.subheader("Export Options")
    profile_json = json.dumps(profile, indent=2)
    st.download_button("Download JSON", profile_json, file_name="profile.json", mime="application/json")

    # --- Export PDF ---
    def make_pdf(profile, summary=None):
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        x, y = 20*mm, height - 30*mm

        c.setFont("Helvetica-Bold", 16)
        c.drawString(x, y, profile["name"])
        c.setFont("Helvetica", 12)
        y -= 10*mm
        c.drawString(x, y, f"{profile['title']} — {profile['location']}")

        y -= 12*mm
        c.setFont("Helvetica", 10)
        c.drawString(x, y, f"Email: {profile['email']} | LinkedIn: {profile['linkedin']}")
        y -= 6*mm
        c.drawString(x, y, f"GitHub: {profile['github']} | Website: {profile['website']}")

        if summary:
            y -= 12*mm
            c.setFont("Helvetica-Bold", 12)
            c.drawString(x, y, "Professional Summary:")
            y -= 8*mm
            c.setFont("Helvetica", 10)
            for line in summary.split(". "):
                c.drawString(x, y, line.strip())
                y -= 6*mm

        y -= 12*mm
        c.setFont("Helvetica-Bold", 12)
        c.drawString(x, y, "Skills:")
        y -= 8*mm
        c.setFont("Helvetica", 10)
        c.drawString(x, y, profile["skills"])

        y -= 12*mm
        c.setFont("Helvetica-Bold", 12)
        c.drawString(x, y, "Projects:")
        y -= 8*mm
        for line in profile["projects"].splitlines():
            if line.strip():
                c.drawString(x, y, "- " + line)
                y -= 6*mm

        y -= 12*mm
        c.setFont("Helvetica-Bold", 12)
        c.drawString(x, y, "Experience:")
        y -= 8*mm
        for line in profile["experience"].splitlines():
            if line.strip():
                c.drawString(x, y, "- " + line)
                y -= 6*mm

        c.showPage()
        c.save()
        buffer.seek(0)
        return buffer.getvalue()

    if st.button("Generate PDF"):
        pdf_bytes = make_pdf(profile, st.session_state.get("ai_summary"))
        st.download_button(
            "Download Resume PDF", data=pdf_bytes,
            file_name="resume.pdf", mime="application/pdf"
        )
