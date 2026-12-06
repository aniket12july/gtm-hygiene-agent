from datetime import date
from gtm.flags import flag_deals
from gtm.score import score_account
from gtm.enrich import Enrichment

TODAY = date(2026, 12, 7)


def deal(**kw):
    base = {"deal_id": "D1", "account_id": "A1", "owner": "Mara Voss", "stage": "Proposal",
            "amount": "10000", "close_date": "2027-01-15", "last_activity": "2026-12-01",
            "next_step": "Call CFO"}
    base.update(kw)
    return base


def kinds(d):
    return {f["kind"] for f in flag_deals([d], TODAY)}


def test_healthy_deal_has_no_flags():
    assert kinds(deal()) == set()


def test_stale_and_very_stale():
    assert kinds(deal(last_activity="2026-11-10")) == {"STALE"}
    sev = [f["severity"] for f in flag_deals([deal(last_activity="2026-10-01")], TODAY)]
    assert sev == [1]


def test_missing_fields_and_past_close_date():
    assert kinds(deal(next_step="", amount="", close_date="2026-12-01")) == {
        "NO_NEXT_STEP", "NO_AMOUNT", "CLOSE_DATE_PASSED"}


def test_closed_deals_are_ignored():
    assert kinds(deal(stage="Closed Lost", last_activity="2025-01-01", next_step="")) == set()


def enr(conf):
    return Enrichment("A1", "Financial services", "1001-5000", "", conf, "x", "test")


def test_trusted_enrichment_earns_points():
    pts, _ = score_account({"country": "DE"}, enr(0.9), has_open_deal=False)
    assert pts == 30 + 30 + 15 + 10


def test_untrusted_enrichment_earns_no_industry_points():
    pts, why = score_account({"country": "DE"}, enr(0.4), has_open_deal=True)
    assert pts == 15 and "not confirmed" in " ".join(why)
