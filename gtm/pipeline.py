"""End-to-end run: dedupe -> enrich survivors -> score -> flag deals -> store -> report."""
import csv
from contextlib import closing
import hashlib
import json
import sqlite3
from datetime import date
from pathlib import Path

from . import cloud_cache, db, report
from .dedupe import find_duplicates, cluster
from .flags import flag_deals, OPEN_STAGES
from .score import score_account


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _cache_key(account, enricher):
    """Fingerprint the company fields that affect the Gemini prompt."""
    payload = {
        "name": (account.get("name") or "").strip(),
        "domain": (account.get("domain") or "").strip().lower(),
        "country": (account.get("country") or "").strip().lower(),
        "model": getattr(enricher, "model", ""),
        "enricher": enricher.name,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _load_cached_enrichment(cache_path, key, account_id):
    if not cache_path.exists():
        return None
    with closing(sqlite3.connect(cache_path, timeout=10)) as con:
        row = con.execute(
            "SELECT payload FROM enrichment_cache WHERE cache_key = ?", (key,)
        ).fetchone()
    if not row:
        return None
    data = json.loads(row[0])
    data["account_id"] = account_id
    from .enrich import Enrichment
    return Enrichment(**data)


def _save_cached_enrichment(cache_path, key, enrichment):
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(cache_path, timeout=10)) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS enrichment_cache (
            cache_key TEXT PRIMARY KEY,
            payload TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        con.execute(
            "INSERT OR REPLACE INTO enrichment_cache(cache_key, payload) VALUES (?, ?)",
            (key, json.dumps(enrichment.as_dict(), ensure_ascii=False)),
        )
        con.commit()


def run(data_dir, out_dir, enricher, today=None, top_n=5, cache_path=None, refresh_cache=False):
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
    cache_hits = 0
    enrichments = []
    use_cache = enricher.name == "gemini" and cache_path is not None
    cache_path = Path(cache_path) if cache_path is not None else None
    cloud = cloud_cache.get_client() if use_cache else None
    for account_id in clusters:
        account = by_id[account_id]
        key = _cache_key(account, enricher) if use_cache else None
        cached = None if (not use_cache or refresh_cache) else _load_cached_enrichment(cache_path, key, account_id)
        if cached is None and cloud is not None and not refresh_cache:
            data_ = cloud_cache.load(cloud, key)
            if data_:
                from .enrich import Enrichment
                cached = Enrichment(**{**data_, "account_id": account_id})
        if cached is not None and cached.valid:
            enrichments.append(cached)
            cache_hits += 1
            continue
        enrichment = enricher.enrich(account)
        enrichments.append(enrichment)
        # Cache only validated successful responses; transient failures must retry next run.
        if use_cache and enrichment.valid:
            _save_cached_enrichment(cache_path, key, enrichment)
            cloud_cache.save(cloud, key, account, enricher.model, enrichment.as_dict())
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
               "cached_enrichments": cache_hits,
               "gemini_requests": len(enrichments) - cache_hits if enricher.name == "gemini" else 0,
               "open_deal_flags": len(flags), "enricher": enricher.name}
    report.write(out / "report.html", today, by_id, deals, enr_by_id, scores, flags,
                 auto, review, summary, top_n)
    return summary, {"auto": auto, "review": review, "clusters": clusters,
                     "enrichments": enr_by_id}
