"""
Resume parsing service.

Extracts structured data (skills, experience years, certifications,
department/designation hints, expertise score) from raw resume text using
spaCy's PhraseMatcher for skill detection plus regex for experience-year
and certification extraction.

The spaCy model (`en_core_web_sm`) is loaded lazily and cached at module
level since loading it is the expensive part.
"""
import re
from dataclasses import dataclass
from typing import List

import spacy
from spacy.matcher import PhraseMatcher

SKILL_LIBRARY = [
    "windows server", "linux", "ubuntu", "active directory", "networking",
    "tcp/ip", "dns", "dhcp", "firewall", "vpn", "cisco", "routing", "switching",
    "python", "java", "sql", "postgresql", "mysql", "mongodb", "docker",
    "kubernetes", "aws", "azure", "gcp", "cloud computing", "powershell",
    "bash scripting", "sccm", "office 365", "exchange server", "sharepoint",
    "help desk", "itil", "hardware troubleshooting", "printer support",
    "network security", "penetration testing", "siem", "endpoint security",
    "backup and recovery", "virtualization", "vmware", "hyper-v",
    "database administration", "web development", "react", "javascript",
    "customer service", "ticketing systems", "servicenow", "jira",
    "remote desktop support", "malware removal", "antivirus management",
    "encryption", "iam", "load balancing", "monitoring", "nagios", "zabbix",
]

CERTIFICATION_LIBRARY = [
    "ccna", "ccnp", "comptia a+", "comptia network+", "comptia security+",
    "itil foundation", "mcsa", "mcse", "aws certified", "azure administrator",
    "azure fundamentals", "certified ethical hacker", "ceh", "pmp",
    "red hat certified engineer", "rhce", "vcp", "cissp",
]

DESIGNATION_LIBRARY = [
    "network engineer", "system administrator", "software engineer",
    "database administrator", "help desk technician", "it support specialist",
    "security analyst", "cloud engineer", "devops engineer", "team lead",
    "senior engineer", "junior engineer", "it manager",
]

_nlp = None
_matchers_built = False
_skill_matcher: PhraseMatcher | None = None
_cert_matcher: PhraseMatcher | None = None
_designation_matcher: PhraseMatcher | None = None


def _get_nlp():
    global _nlp, _matchers_built, _skill_matcher, _cert_matcher, _designation_matcher
    if _nlp is None:
        try:
            _nlp = spacy.load("en_core_web_sm")
        except OSError:
            # Model not downloaded in this environment — fall back to a blank
            # English pipeline (tokenizer only). Skill matching still works;
            # only NER-based extras are skipped.
            _nlp = spacy.blank("en")

    if not _matchers_built:
        _skill_matcher = PhraseMatcher(_nlp.vocab, attr="LOWER")
        _skill_matcher.add("SKILL", [_nlp.make_doc(s) for s in SKILL_LIBRARY])

        _cert_matcher = PhraseMatcher(_nlp.vocab, attr="LOWER")
        _cert_matcher.add("CERT", [_nlp.make_doc(c) for c in CERTIFICATION_LIBRARY])

        _designation_matcher = PhraseMatcher(_nlp.vocab, attr="LOWER")
        _designation_matcher.add("DESIGNATION", [_nlp.make_doc(d) for d in DESIGNATION_LIBRARY])

        _matchers_built = True

    return _nlp


@dataclass
class ParsedResume:
    skills: List[str]
    certifications: List[str]
    experience_years: float
    designation: str
    expertise_score: float


def _extract_experience_years(text: str) -> float:
    # Matches patterns like "5 years", "5+ years", "3.5 years of experience"
    matches = re.findall(r"(\d+(?:\.\d+)?)\+?\s*years?", text.lower())
    if not matches:
        return 0.0
    years = [float(m) for m in matches]
    # Use the maximum plausible figure mentioned (avoids picking up unrelated numbers)
    plausible = [y for y in years if 0 < y <= 40]
    return max(plausible) if plausible else 0.0


def _compute_expertise_score(skills: List[str], certifications: List[str], experience_years: float) -> float:
    skill_score = min(len(skills) * 4, 40)          # up to 40 pts
    cert_score = min(len(certifications) * 8, 30)   # up to 30 pts
    exp_score = min(experience_years * 3, 30)        # up to 30 pts
    return round(skill_score + cert_score + exp_score, 2)


def parse_resume_text(raw_text: str) -> ParsedResume:
    nlp = _get_nlp()
    doc = nlp(raw_text)

    skill_matches = _skill_matcher(doc)
    skills = sorted({doc[start:end].text.lower() for _, start, end in skill_matches})

    cert_matches = _cert_matcher(doc)
    certifications = sorted({doc[start:end].text.lower() for _, start, end in cert_matches})

    designation_matches = _designation_matcher(doc)
    designations = [doc[start:end].text.title() for _, start, end in designation_matches]
    designation = designations[0] if designations else "IT Support Engineer"

    experience_years = _extract_experience_years(raw_text)
    expertise_score = _compute_expertise_score(skills, certifications, experience_years)

    return ParsedResume(
        skills=skills,
        certifications=certifications,
        experience_years=experience_years,
        designation=designation,
        expertise_score=expertise_score,
    )
