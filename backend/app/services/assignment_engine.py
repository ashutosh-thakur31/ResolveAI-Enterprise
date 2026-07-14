"""
Smart engineer assignment engine.

Scores every *available* engineer for a given ticket using a weighted mix of:
  - skill match      : overlap between the ticket's category-relevant skill
                        keywords and the engineer's resume/profile skills
  - workload          : inverse of current active ticket count vs capacity
  - performance       : historical avg rating + avg resolution speed
  - experience         : years of experience (diminishing returns)

If no engineer is available, the ticket is queued (status=QUEUED, no engineer
assigned) and will be picked up by `assign_from_queue` the next time an
engineer frees up capacity (called from the ticket status-update endpoint).

Critical tickets bypass the normal workload weighting to strongly prefer the
single highest-skilled available engineer, per spec ("always assign
highest-skilled available engineer" for critical tickets).
"""
from dataclasses import dataclass
from typing import List, Optional

from app.models.enums import TicketCategory, TicketPriority

# Keywords considered relevant per category when scoring skill overlap.
CATEGORY_SKILL_KEYWORDS = {
    "network": ["networking", "tcp/ip", "dns", "dhcp", "firewall", "vpn", "cisco", "routing", "switching"],
    "hardware": ["hardware troubleshooting", "printer support", "backup and recovery", "virtualization"],
    "software": ["windows server", "office 365", "powershell", "help desk", "ticketing systems", "servicenow"],
    "printer": ["printer support", "hardware troubleshooting", "help desk"],
    "security": ["network security", "penetration testing", "siem", "endpoint security", "encryption", "iam", "malware removal", "antivirus management"],
    "email": ["exchange server", "office 365", "help desk"],
    "cloud": ["aws", "azure", "gcp", "cloud computing", "docker", "kubernetes", "virtualization"],
    "database": ["sql", "postgresql", "mysql", "mongodb", "database administration"],
    "server": ["windows server", "linux", "ubuntu", "virtualization", "vmware", "hyper-v", "monitoring"],
}


@dataclass
class EngineerCandidate:
    """Minimal view of an engineer, decoupled from the ORM so this module is unit-testable."""
    user_id: int
    skills: List[str]
    experience_years: float
    current_workload: int
    max_capacity: int
    is_available: bool
    is_online: bool
    avg_resolution_time_hours: float
    avg_rating: float  # 0-5


@dataclass
class AssignmentDecision:
    engineer_id: Optional[int]
    score: float
    queued: bool
    reason: str


def _skill_match_ratio(engineer_skills: List[str], category: str) -> float:
    relevant = CATEGORY_SKILL_KEYWORDS.get(category, [])
    if not relevant:
        return 0.3  # neutral baseline if category has no defined skill map
    engineer_skills_lower = {s.lower() for s in engineer_skills}
    matched = sum(1 for s in relevant if s in engineer_skills_lower)
    return matched / len(relevant)


def _score_engineer(engineer: EngineerCandidate, category: str, priority: TicketPriority) -> float:
    skill_score = _skill_match_ratio(engineer.skills, category)  # 0-1

    workload_ratio = engineer.current_workload / max(engineer.max_capacity, 1)
    workload_score = max(0.0, 1 - workload_ratio)  # 0-1, higher = more free capacity

    rating_score = engineer.avg_rating / 5 if engineer.avg_rating else 0.6  # default neutral for new engineers

    # Faster average resolution = higher score. Normalize against a 24h reference window.
    speed_score = max(0.0, 1 - min(engineer.avg_resolution_time_hours, 24) / 24) if engineer.avg_resolution_time_hours else 0.6

    experience_score = min(engineer.experience_years / 10, 1.0)  # caps out around 10 years

    online_bonus = 0.05 if engineer.is_online else 0

    if priority == TicketPriority.CRITICAL:
        # For critical tickets, skill + rating dominate; workload matters far less
        # because we want the *best* engineer even if they're moderately busy.
        composite = (skill_score * 0.45) + (rating_score * 0.25) + (experience_score * 0.15) + (speed_score * 0.1) + (workload_score * 0.05)
    else:
        composite = (skill_score * 0.35) + (workload_score * 0.25) + (rating_score * 0.2) + (speed_score * 0.1) + (experience_score * 0.1)

    return round(composite + online_bonus, 4)


def assign_engineer(
    category: TicketCategory,
    priority: TicketPriority,
    candidates: List[EngineerCandidate],
) -> AssignmentDecision:
    """
    candidates should already be filtered to engineers belonging to the
    relevant department/branch (or all engineers, per your org's policy) —
    this function only handles scoring + availability logic.
    """
    available = [c for c in candidates if c.is_available and c.current_workload < c.max_capacity]

    if not available:
        return AssignmentDecision(
            engineer_id=None,
            score=0.0,
            queued=True,
            reason="No engineers currently available or all at max capacity — ticket queued.",
        )

    scored = [(c, _score_engineer(c, category.value, priority)) for c in available]
    scored.sort(key=lambda x: x[1], reverse=True)

    best_engineer, best_score = scored[0]
    return AssignmentDecision(
        engineer_id=best_engineer.user_id,
        score=best_score,
        queued=False,
        reason=f"Highest composite match score ({best_score}) among {len(available)} available engineer(s).",
    )


def assign_from_queue(
    queued_tickets: List[tuple],  # (ticket_id, category, priority)
    candidates: List[EngineerCandidate],
) -> List[tuple]:
    """
    Attempts to assign each queued ticket (oldest first, caller should sort)
    to freed-up engineers. Returns list of (ticket_id, engineer_id) for
    tickets that could be assigned this pass; remaining tickets stay queued.
    """
    assignments = []
    remaining_candidates = list(candidates)

    for ticket_id, category, priority in queued_tickets:
        decision = assign_engineer(category, priority, remaining_candidates)
        if decision.engineer_id is not None:
            assignments.append((ticket_id, decision.engineer_id))
            # simulate the workload bump so the next queued ticket in this
            # pass doesn't pile onto the same engineer
            for c in remaining_candidates:
                if c.user_id == decision.engineer_id:
                    c.current_workload += 1
                    break

    return assignments
