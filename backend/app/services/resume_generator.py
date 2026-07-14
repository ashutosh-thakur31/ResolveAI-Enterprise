"""
Generates a realistic (fictional) resume for an engineer/employee who doesn't
have one on file yet, renders it to a PDF on disk, and returns the raw resume
text so it can be run straight through `resume_parser.parse_resume_text` —
exactly like a real uploaded resume would be.
"""
import os
import random
from dataclasses import dataclass

from faker import Faker
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from app.services.resume_parser import SKILL_LIBRARY, CERTIFICATION_LIBRARY, DESIGNATION_LIBRARY

fake = Faker()

SOFT_SKILLS = [
    "communication", "teamwork", "problem solving", "time management",
    "adaptability", "critical thinking", "customer focus", "attention to detail",
]

LANGUAGES = ["English", "Hindi", "Spanish", "French", "German"]


@dataclass
class GeneratedResume:
    text: str
    pdf_path: str


def _pick_skills(n=8):
    return random.sample(SKILL_LIBRARY, k=min(n, len(SKILL_LIBRARY)))


def _pick_certifications(n=2):
    return random.sample(CERTIFICATION_LIBRARY, k=min(n, len(CERTIFICATION_LIBRARY)))


def generate_resume_text(full_name: str, designation: str = None) -> str:
    designation = designation or random.choice(DESIGNATION_LIBRARY).title()
    experience_years = random.randint(1, 15)
    skills = _pick_skills(random.randint(6, 10))
    certifications = _pick_certifications(random.randint(1, 3))
    soft_skills = random.sample(SOFT_SKILLS, 4)
    languages = random.sample(LANGUAGES, 2)

    email = f"{full_name.lower().replace(' ', '.')}@resolveai-corp.com"
    phone = fake.phone_number()
    city = fake.city()

    projects = [
        f"Led migration of {random.choice(['on-prem servers', 'legacy database', 'internal ticketing system'])} "
        f"to a {random.choice(['cloud', 'containerized', 'high-availability'])} environment.",
        f"Automated {random.choice(['patch management', 'backup verification', 'user onboarding'])} "
        f"reducing manual effort by {random.randint(20, 60)}%.",
    ]

    summary = (
        f"{designation} with {experience_years} years of experience in "
        f"{skills[0]}, {skills[1]}, and {skills[2]}. Known for resolving "
        f"complex technical issues efficiently and mentoring junior staff."
    )

    text = f"""
{full_name}
{designation}
Email: {email} | Phone: {phone} | Location: {city} (fictional)

PROFILE SUMMARY
{summary}

TECHNICAL SKILLS
{", ".join(skills)}

SOFT SKILLS
{", ".join(soft_skills)}

CERTIFICATIONS
{", ".join(certifications)}

EXPERIENCE
{experience_years} years of experience in IT infrastructure and support roles.

PROJECTS
- {projects[0]}
- {projects[1]}

EDUCATION
B.Tech in Computer Science / Information Technology (fictional institution)

LANGUAGES
{", ".join(languages)}
""".strip()

    return text


def render_resume_pdf(resume_text: str, output_dir: str, filename: str) -> str:
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, filename)

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font("Helvetica", size=11)

    for line in resume_text.split("\n"):
        if line.strip() == "" :
            pdf.ln(3)
            continue
        is_header = line.isupper() and len(line) < 40
        pdf.set_font("Helvetica", style="B" if is_header else "", size=12 if is_header else 11)
        pdf.multi_cell(0, 7, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.output(path)
    return path


def generate_and_render(full_name: str, upload_dir: str, designation: str = None) -> GeneratedResume:
    text = generate_resume_text(full_name, designation)
    safe_name = full_name.lower().replace(" ", "_")
    filename = f"resume_{safe_name}_{random.randint(1000, 9999)}.pdf"
    path = render_resume_pdf(text, os.path.join(upload_dir, "resumes"), filename)
    return GeneratedResume(text=text, pdf_path=path)
