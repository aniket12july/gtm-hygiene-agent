"""End-to-end run: dedupe -> enrich survivors -> score -> flag deals -> store -> report."""
import csv
from datetime import date
from pathlib import Path

from . import db, report
from .dedupe import find_duplicates, cluster
from .flags import flag_deals, OPEN_STAGES
from .score import score_account


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run(data_dir, out_dir, enricher, today=None, top_n=5):
    today = today or date.today()
    data, out = Path(data_dir), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    accounts, deals = read_csv(data / "accounts.csv"), read_csv(data / "deals.csv")
    by_id = {a["account_id"]: a for a in accounts}

    auto, review = find_duplicates(accounts)
    clusters = cluster(accounts, auto)
    survivor_of = {m: s for s, members in clusters.items() for m in members}

    for d in deals:  # attach deals to the surviving account
        d["account_id"] = survivor_of.get(d["account_id"], d["account_id"])
    enrichments = [enricher.enrich(by_id[s]) for s in clusters]
    enr_by_id = {e.account_id: e for e in enrichments}
    open_accounts = {d["account_id"] for d in deals if d["stage"] in OPEN_STAGES}

    scores = []
    for s in clusters:
        pts, why = score_account(by_id[s], enr_by_id[s], s in open_accounts)
        scores.append((s, pts, "; ".join(why), by_id[s]["owner"]))
    flags = flag_deals(deals, today)

    db.save(out / "gtm.db", accounts, survivor_of, enrichments, scores, auto, review, flags)
    summary = {"accounts": len(accounts), "unique_accounts": len(clusters),
               "auto_merged_pairs": len(auto), "review_pairs": len(review),
               "enriched": len(enrichments),
               "trusted_enrichments": sum(e.trusted() for e in enrichments),
               "low_confidence": sum(not e.trusted() for e in enrichments),
               "open_deal_flags": len(flags), "enricher": enricher.name}
    report.write(out / "report.html", today, by_id, deals, enr_by_id, scores, flags,
                 auto, review, summary, top_n)
    return summary, {"auto": auto, "review": review, "clusters": clusters,
                     "enrichments": enr_by_id}
