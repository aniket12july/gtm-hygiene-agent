"""SQLite storage so results can be queried with plain SQL."""
import sqlite3

SCHEMA = """
CREATE TABLE accounts (account_id TEXT PRIMARY KEY, name TEXT, domain TEXT, country TEXT,
                       owner TEXT, survivor_id TEXT);
CREATE TABLE enrichment (account_id TEXT PRIMARY KEY, industry TEXT, headcount_band TEXT, parent TEXT,
                         confidence REAL, reason TEXT, source TEXT, valid INTEGER);
CREATE TABLE scores (account_id TEXT PRIMARY KEY, points INTEGER, reasons TEXT, owner TEXT);
CREATE TABLE dup_pairs (a TEXT, b TEXT, score REAL, reason TEXT, decision TEXT);
CREATE TABLE deal_flags (deal_id TEXT, account_id TEXT, owner TEXT, kind TEXT, severity INTEGER,
                         action TEXT, amount TEXT);
"""


def save(path, accounts, survivor_of, enrichments, scores, auto, review, flags):
    con = sqlite3.connect(path)
    for t in ("accounts", "enrichment", "scores", "dup_pairs", "deal_flags"):
        con.execute(f"DROP TABLE IF EXISTS {t}")
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO accounts VALUES (?,?,?,?,?,?)",
                    [(a["account_id"], a["name"], a["domain"], a["country"], a["owner"],
                      survivor_of[a["account_id"]]) for a in accounts])
    con.executemany("INSERT INTO enrichment VALUES (?,?,?,?,?,?,?,?)",
                    [(e.account_id, e.industry, e.headcount_band, e.parent, e.confidence,
                      e.reason, e.source, int(e.valid)) for e in enrichments])
    con.executemany("INSERT INTO scores VALUES (?,?,?,?)", scores)
    con.executemany("INSERT INTO dup_pairs VALUES (?,?,?,?,?)",
                    [(p["a"], p["b"], p["score"], p["reason"], "auto_merge") for p in auto] +
                    [(p["a"], p["b"], p["score"], p["reason"], "review") for p in review])
    con.executemany("INSERT INTO deal_flags VALUES (?,?,?,?,?,?,?)",
                    [(f["deal_id"], f["account_id"], f["owner"], f["kind"], f["severity"],
                      f["action"], f["amount"]) for f in flags])
    con.commit()
    con.close()
