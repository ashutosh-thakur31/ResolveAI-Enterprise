"""Unit tests for app.services.assignment_engine."""
from app.services.assignment_engine import assign_engineer, EngineerCandidate
from app.models.enums import TicketCategory, TicketPriority


def make_engineer(user_id, skills, workload=0, capacity=5, available=True, rating=4.0, exp=5, speed=4.0):
    return EngineerCandidate(
        user_id=user_id,
        skills=skills,
        experience_years=exp,
        current_workload=workload,
        max_capacity=capacity,
        is_available=available,
        is_online=True,
        avg_resolution_time_hours=speed,
        avg_rating=rating,
    )


def test_assigns_best_skill_match():
    candidates = [
        make_engineer(1, ["printer support"], rating=5.0),
        make_engineer(2, ["networking", "tcp/ip", "dns", "firewall"], rating=3.5),
    ]
    decision = assign_engineer(TicketCategory.NETWORK, TicketPriority.MEDIUM, candidates)
    assert decision.queued is False
    assert decision.engineer_id == 2  # much stronger network skill match


def test_queues_when_all_engineers_busy():
    candidates = [make_engineer(1, ["networking"], workload=5, capacity=5)]
    decision = assign_engineer(TicketCategory.NETWORK, TicketPriority.MEDIUM, candidates)
    assert decision.queued is True
    assert decision.engineer_id is None


def test_queues_when_no_engineers_available():
    candidates = [make_engineer(1, ["networking"], available=False)]
    decision = assign_engineer(TicketCategory.NETWORK, TicketPriority.HIGH, candidates)
    assert decision.queued is True


def test_critical_ticket_prefers_highest_rated_over_least_busy():
    # Engineer 1 has more free capacity but weaker skill/rating; engineer 2 is
    # busier but far better matched and rated — critical tickets should favor 2.
    candidates = [
        make_engineer(1, ["hardware troubleshooting"], workload=0, rating=3.0, exp=1),
        make_engineer(2, ["network security", "siem", "endpoint security"], workload=3, capacity=5, rating=4.9, exp=9),
    ]
    decision = assign_engineer(TicketCategory.SECURITY, TicketPriority.CRITICAL, candidates)
    assert decision.engineer_id == 2


def test_scores_are_between_zero_and_roughly_one():
    candidates = [make_engineer(1, ["sql", "postgresql", "database administration"])]
    decision = assign_engineer(TicketCategory.DATABASE, TicketPriority.LOW, candidates)
    assert 0 <= decision.score <= 1.2  # small headroom for the online bonus
