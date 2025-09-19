# app.py
# Requirements: pip install streamlit openai reportlab
import streamlit as st
import os, io, json
from openai import OpenAI
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm

st.set_page_config(page_title="AI Resume & Portfolio Builder", layout="wide")
st.title("AI Resume & Portfolio Builder — Streamlit + OpenAI")

# Sidebar: check for API key
with st.sidebar:
    st.header("API key & tips")
    st.markdown(
        "Add your OpenAI key as `OPENAI_API_KEY` in either:\n\n"
        "- `.streamlit/secrets.toml` (recommended for Streamlit Cloud)\n"
        "- or as an environment variable locally\n\n"
        "Do **not** commit keys to git."
    )
    if "OPENAI_API_KEY" in os.environ:
        st.success("Found OPENAI_API_KEY in environment")
    elif st.secrets.get("OPENAI_API_KEY", None):
        st.success("Found OPENAI_API_KEY in Streamlit secrets")
    else:
        st.warning("No OPENAI_API_KEY found — AI generation is disabled until you add it.")

def get_openai_client():
    key = os.getenv("OPENAI_API_KEY") or st.secrets.get("OPENAI_API_KEY")
    if not key:
        return None
    # ensure client's default env var exists
    os.environ["OPENAI_API_KEY"] = key
    return OpenAI()

client = get_openai_client()

# --- PROFILE FORM ---
with st.form("profile_form"):
    st.header("Personal & contact")
    name = st.text_input("Full name")
    title = st.text_input("Current title (e.g., ML Engineer / Researcher)")
    location = st.text_input("Location (City, Country)")
    email = st.text_input("Email")
    phone = st.text_input("Phone (optional)")
    linkedin = st.text_input("LinkedIn URL")
    github = st.text_input("GitHub / GitLab URL")
    website = st.text_input("Personal website / portfolio URL")
    visa = st.selectbox("Work authorization / visa status", [
        "EU/EEA citizen", "UK citizen", "Open to sponsorship", "Student visa", "Other / specify"
    ])

    st.header("Experience & skills")
    years = st.number_input("Years of experience", min_value=0, max_value=50, value=3)
    domains = st.text_input("Primary domains (comma-separated) e.g., NLP, Computer Vision, MLOps")
    skills = st.text_area("Top skills (comma-separated)", value="Python, PyTorch, Transformers, Docker, AWS")

    st.header("Projects (one per line; format: Title | short desc | stack | repo/url)")
    projects_text = st.text_area("", height=150)

    st.header("Paste full resume text (optional)")
    resume_text = st.text_area("")

    submitted = st.form_submit_button("Save profile")

if submitted:
    st.success("Saved to session state.")
    st.session_state['profile'] = {
        "name": name, "title": title, "location": location, "email": email,
        "phone": phone, "linkedin": linkedin, "github": github, "website": website,
        "visa": visa, "years": years, "domains": domains, "skills": skills,
        "projects_text": projects_text, "resume_text": resume_text
    }

profile = st.session_state.get('profile', None)

# --- AI Professional Summary ---
st.header("Professional Summary (AI-generated)")
prompt_instructions = (
    "You are a professional resume writer for AI/ML candidates targeting roles in Europe. "
    "Write a concise 2-3 sentence professional summary (one first-person, one third-person), "
    "emphasize measurable impact, main tech stack, and suitability for mid/senior roles."
)

if not profile:
    st.info("Fill and save the profile form to unlock AI summary + exports.")
else:
    st.json(profile)
    if client:
        if st.button("Generate professional summary (AI)"):
            with st.spinner("Generating..."):
                prompt = prompt_instructions + "\n\nCandidate data:\n" + json.dumps(profile, indent=2)
                resp = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role":"system","content":"You are an expert resume writer."},
                        {"role":"user","content": prompt}
                    ],
                    temperature=0.2,
                )
                # Extract generated content robustly
                try:
                    summary = resp.choices[0].message['content']
                except Exception:
                    try:
                        summary = resp.choices[0].message.content
                    except Exception:
                        summary = str(resp)
                st.subheader("AI Professional Summary (pasteable)")
                st.write(summary)
                st.session_state['ai_summary'] = summary
    else:
        st.warning("No OpenAI key available. Add OPENAI_API_KEY to environment or Streamlit secrets to use generation.")

# --- EXPORTS ---
if profile:
    st.header("Export / download")
    profile_json = json.dumps(profile, indent=2)
    st.download_button("Download profile JSON", data=profile_json, file_name="profile.json", mime="application/json")

    # Simple PDF generator
    def create_pdf_bytes(profile: dict, summary: str | None = None):
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        x = 20 * mm
        y = height - 30*mm
        c.setFont("Helvetica-Bold", 18)
        c.drawString(x, y, profile.get("name", ""))
        c.setFont("Helvetica", 12)
        c.drawString(x+250, y, profile.get("title", ""))
        y -= 12*mm
        c.setFont("Helvetica", 10)
        c.drawString(x, y, f"Email: {profile.get('email','')}")
        c.drawString(x+250, y, f"Phone: {profile.get('phone','')}")
        y -= 8*mm
        c.drawString(x, y, f"LinkedIn: {profile.get('linkedin','')}")
        c.drawString(x+250, y, f"GitHub: {profile.get('github','')}")
        y -= 12*mm

        if summary:
            c.setFont("Helvetica-Bold", 11)
            c.drawString(x, y, "Professional summary:")
            y -= 7*mm
            c.setFont("Helvetica", 10)
            for line in summary.splitlines():
                c.drawString(x, y, line)
                y -= 6*mm
            y -= 4*mm

        c.setFont("Helvetica-Bold", 11)
        c.drawString(x, y, "Skills:")
        y -= 6*mm
        c.setFont("Helvetica", 10)
        c.drawString(x, y, profile.get("skills",""))
        y -= 10*mm

        c.setFont("Helvetica-Bold", 11)
        c.drawString(x, y, "Projects:")
        y -= 6*mm
        c.setFont("Helvetica", 10)
        for p in profile.get("projects_text","").splitlines():
            if not p.strip(): continue
            if y < 30*mm:
                c.showPage()
                y = height - 30*mm
            c.drawString(x, y, "- " + p.strip())
            y -= 6*mm

        c.showPage()
        c.save()
        buffer.seek(0)
        return buffer.getvalue()

    if st.button("Generate & prepare PDF download"):
        pdf_bytes = create_pdf_bytes(profile, st.session_state.get('ai_summary'))
        st.download_button("Download resume PDF", data=pdf_bytes, file_name="resume.pdf", mime="application/pdf")
