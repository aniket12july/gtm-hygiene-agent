import json
import pytest
from gtm.enrich import validate, ClaudeEnricher, MockEnricher

GOOD = {"industry": "Energy", "headcount_band": "251-1000", "parent": None,
        "confidence": 0.9, "reason": "Regional utility."}
ACCT = {"account_id": "A1", "name": "Nord Energie GmbH", "domain": "nordenergie.de", "country": "DE"}


class FakeClient:
    """Stands in for the Anthropic client; returns queued replies."""
    def __init__(self, replies):
        self.replies, self.calls = list(replies), 0
        self.messages = self

    def create(self, **kw):
        self.calls += 1
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        block = type("B", (), {"type": "text", "text": r})()
        return type("M", (), {"content": [block]})()


def test_validate_accepts_good_answer():
    assert validate(GOOD)["industry"] == "Energy"


@pytest.mark.parametrize("bad", [
    {**GOOD, "industry": "Space tourism"},
    {**GOOD, "headcount_band": "lots"},
    {**GOOD, "confidence": 1.4},
    {**GOOD, "confidence": "high"},
    {**GOOD, "reason": ""},
    "not a dict",
])
def test_validate_rejects_bad_answers(bad):
    with pytest.raises(ValueError):
        validate(bad)


def test_claude_enricher_parses_fenced_json():
    e = ClaudeEnricher(client=FakeClient(["```json\n" + json.dumps(GOOD) + "\n```"]))
    r = e.enrich(ACCT)
    assert r.valid and r.trusted() and r.industry == "Energy"


def test_malformed_answer_becomes_untrusted_after_retry():
    client = FakeClient(["I think it is an energy company.", "still not json"])
    r = ClaudeEnricher(client=client, retries=1).enrich(ACCT)
    assert client.calls == 2 and not r.valid and not r.trusted()


def test_api_error_does_not_crash_the_run():
    r = ClaudeEnricher(client=FakeClient([RuntimeError("boom")]), retries=0).enrich(ACCT)
    assert not r.valid and "boom" in r.reason


def test_low_confidence_is_not_trusted():
    low = json.dumps({**GOOD, "confidence": 0.4})
    assert not ClaudeEnricher(client=FakeClient([low])).enrich(ACCT).trusted()


def test_mock_enricher_uses_keywords():
    assert MockEnricher().enrich(ACCT).industry == "Energy"
