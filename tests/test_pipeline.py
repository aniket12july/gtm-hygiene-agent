from datetime import date
from gtm import synth
from gtm.enrich import MockEnricher
from gtm.evaluate import evaluate
from gtm.pipeline import run


def test_end_to_end_no_wrong_auto_merges(tmp_path):
    synth.generate(tmp_path, seed=7, today=date(2026, 12, 7))
    summary, result = run(tmp_path, tmp_path / "out", MockEnricher(), today=date(2026, 12, 7))
    ev = evaluate(tmp_path, result)
    assert ev["wrong_auto_merges"] == 0
    assert summary["unique_accounts"] < summary["accounts"]
    assert (tmp_path / "out" / "report.html").exists() and (tmp_path / "out" / "gtm.db").exists()


def test_report_escapes_html(tmp_path):
    synth.generate(tmp_path, seed=3, today=date(2026, 12, 7))
    rows = (tmp_path / "accounts.csv").read_text(encoding="utf-8").replace("Nord", "<script>x</script>Nord", 1)
    (tmp_path / "accounts.csv").write_text(rows, encoding="utf-8")
    run(tmp_path, tmp_path / "out", MockEnricher(), today=date(2026, 12, 7))
    page = (tmp_path / "out" / "report.html").read_text(encoding="utf-8")
    assert "&lt;script&gt;x&lt;/script&gt;" in page
    assert "<script>x</script>" not in page


class CountingGeminiLikeEnricher:
    name = "gemini"
    model = "test-model"

    def __init__(self):
        self.calls = 0

    def enrich(self, account):
        from gtm.enrich import Enrichment
        self.calls += 1
        return Enrichment(account["account_id"], "Technology", "51-250", "", 0.9,
                          "test enrichment", "gemini")


def test_gemini_enrichment_cache_reuses_identical_accounts(tmp_path):
    synth.generate(tmp_path, seed=7, today=date(2026, 12, 7))
    cache = tmp_path / "persistent" / "enrichment_cache.sqlite3"
    enricher = CountingGeminiLikeEnricher()

    first, _ = run(tmp_path, tmp_path / "out1", enricher,
                   today=date(2026, 12, 7), cache_path=cache)
    first_calls = enricher.calls
    assert first_calls == first["enriched"]
    assert first["cached_enrichments"] == 0

    second, _ = run(tmp_path, tmp_path / "out2", enricher,
                    today=date(2026, 12, 7), cache_path=cache)
    assert enricher.calls == first_calls
    assert second["cached_enrichments"] == second["enriched"]
    assert second["gemini_requests"] == 0


def test_gemini_enrichment_cache_can_be_refreshed(tmp_path):
    synth.generate(tmp_path, seed=7, today=date(2026, 12, 7))
    cache = tmp_path / "persistent" / "enrichment_cache.sqlite3"
    enricher = CountingGeminiLikeEnricher()
    first, _ = run(tmp_path, tmp_path / "out1", enricher, cache_path=cache)
    calls = enricher.calls

    refreshed, _ = run(tmp_path, tmp_path / "out2", enricher,
                       cache_path=cache, refresh_cache=True)
    assert enricher.calls == calls + refreshed["enriched"]
    assert refreshed["cached_enrichments"] == 0
