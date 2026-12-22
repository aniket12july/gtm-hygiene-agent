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
