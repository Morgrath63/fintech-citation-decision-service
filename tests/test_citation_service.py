from src.citation_service import Citation, dedupe_citations


def test_dedupe_keeps_best_evidence_for_a_payment_note() -> None:
    citations = [
        Citation("Settlement report", "https://example.test/payments", "report", 0.62),
        Citation("Settlement report copy", "https://example.test/payments", "index", 0.91),
        Citation("Risk note", "https://example.test/risk", "report", 0.77),
    ]
    result = dedupe_citations(citations)
    assert [item.url for item in result] == ["https://example.test/payments", "https://example.test/risk"]
    assert result[0].title == "Settlement report copy"
