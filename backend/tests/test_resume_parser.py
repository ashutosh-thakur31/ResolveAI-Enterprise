"""Unit tests for app.services.resume_parser."""
from app.services.resume_parser import parse_resume_text


SAMPLE_RESUME = """
Jordan Lee
Network Engineer

PROFILE SUMMARY
Network Engineer with 6 years of experience in networking, cisco, and firewall.

TECHNICAL SKILLS
networking, cisco, firewall, vpn, dns, python

CERTIFICATIONS
ccnp, comptia security+

EXPERIENCE
6 years of experience in IT infrastructure and support roles.
"""


def test_extracts_known_skills():
    parsed = parse_resume_text(SAMPLE_RESUME)
    assert "cisco" in parsed.skills
    assert "firewall" in parsed.skills
    assert "networking" in parsed.skills


def test_extracts_certifications():
    parsed = parse_resume_text(SAMPLE_RESUME)
    assert "ccnp" in parsed.certifications
    assert "comptia security+" in parsed.certifications


def test_extracts_experience_years():
    parsed = parse_resume_text(SAMPLE_RESUME)
    assert parsed.experience_years == 6.0


def test_expertise_score_is_positive_and_bounded():
    parsed = parse_resume_text(SAMPLE_RESUME)
    assert 0 < parsed.expertise_score <= 100


def test_empty_resume_yields_zero_experience():
    parsed = parse_resume_text("Just a name with no useful details.")
    assert parsed.experience_years == 0.0
