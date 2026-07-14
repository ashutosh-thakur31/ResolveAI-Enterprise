"""Unit tests for app.services.ai_engine (classification, priority, similarity/duplicate detection)."""
from app.services.ai_engine import analyze_ticket, find_similar_tickets
from app.models.enums import TicketPriority


def test_classifies_obvious_network_issue():
    result = analyze_ticket(
        "WiFi not working",
        "My wifi keeps disconnecting every few minutes and I cannot connect to the vpn.",
    )
    assert result.category.value == "network"
    assert 0 <= result.confidence_score <= 1


def test_classifies_obvious_printer_issue():
    result = analyze_ticket(
        "Printer paper jam",
        "The printer on the 2nd floor keeps showing a paper jam error and won't print anything.",
    )
    assert result.category.value == "printer"


def test_critical_keywords_raise_priority():
    low_signal = analyze_ticket("Minor issue", "The application is a little slow sometimes, not a big deal.")
    high_signal = analyze_ticket(
        "Production down",
        "The production server is completely down, all users are affected, this is urgent and critical.",
    )
    priority_rank = {TicketPriority.LOW: 0, TicketPriority.MEDIUM: 1, TicketPriority.HIGH: 2, TicketPriority.CRITICAL: 3}
    assert priority_rank[high_signal.priority] > priority_rank[low_signal.priority]


def test_estimated_resolution_hours_is_positive():
    result = analyze_ticket("Email issue", "I am not receiving any emails since this morning.")
    assert result.estimated_resolution_hours > 0


def test_similar_tickets_finds_near_duplicate():
    # NOTE: similarity here is lexical (TF-IDF), not semantic — it rewards
    # shared words/phrases, not paraphrases with different wording. This
    # phrasing deliberately reuses much of the same wording as a real near-
    # duplicate report would; a heavier paraphrase might legitimately score
    # below the threshold with this lightweight approach (a known, documented
    # trade-off — see README "Honest notes on scope decisions").
    corpus = [
        (1, "My wifi keeps disconnecting every few minutes on my laptop"),
        (2, "Printer is out of toner on the 3rd floor"),
    ]
    matches = find_similar_tickets("My wifi keeps disconnecting every few minutes, its very annoying", corpus)
    assert len(matches) >= 1
    assert matches[0].ticket_id == 1  # the wifi ticket should rank above the unrelated printer one


def test_similar_tickets_empty_corpus_returns_empty():
    assert find_similar_tickets("anything", []) == []


def test_duplicate_detection_flags_near_identical_text():
    corpus = [(1, "Cannot access the shared network drive from my laptop since this morning")]
    result = analyze_ticket(
        "Cannot access shared drive",
        "Cannot access the shared network drive from my laptop since this morning",
        recent_tickets_corpus=corpus,
    )
    assert result.is_possible_duplicate is True
    assert result.duplicate_ticket_id == 1
