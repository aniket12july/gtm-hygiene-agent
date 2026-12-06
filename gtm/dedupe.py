"""Duplicate detection with a review queue for uncertain pairs.

Rules, in plain words:
  * Names are compared after normalisation (legal suffixes, case, umlauts removed).
  * A pair is auto-merged only at a high score AND with no conflicting evidence.
  * Conflicting evidence (different domains, different countries) caps the score
    so the pair goes to a human instead of being merged.
"""
from itertools import combinations
from rapidfuzz import fuzz
from .normalize import normalize_name, normalize_domain, FREE_MAIL

AUTO_MERGE = 90
REVIEW = 78
CAP_ON_CONFLICT = 89  # just below AUTO_MERGE


def score_pair(a, b):
    """Return (score, reason) for two account dicts."""
    na, nb = normalize_name(a["name"]), normalize_name(b["name"])
    da, db = normalize_domain(a.get("domain", "")), normalize_domain(b.get("domain", ""))
    name_score = fuzz.token_sort_ratio(na, nb)
    both_domains = bool(da and db) and da not in FREE_MAIL and db not in FREE_MAIL
    if both_domains and da == db:
        if name_score >= 70:
            return 100.0, "same domain, similar name"
        return 85.0, "same domain but names differ"
    score, reason = float(name_score), f"name similarity {name_score:.0f}"
    if both_domains and da != db and score > CAP_ON_CONFLICT:
        score, reason = CAP_ON_CONFLICT, reason + ", but domains differ"
    ca, cb = (a.get("country") or "").upper(), (b.get("country") or "").upper()
    if ca and cb and ca != cb and score > CAP_ON_CONFLICT:
        score, reason = CAP_ON_CONFLICT, reason + ", but countries differ"
    return score, reason


def candidate_pairs(accounts):
    """Blocking: only compare accounts sharing a name prefix or a domain."""
    blocks = {}
    for i, a in enumerate(accounts):
        n = normalize_name(a["name"])
        d = normalize_domain(a.get("domain", ""))
        if n:
            blocks.setdefault("n:" + n[:3], []).append(i)
        if d and d not in FREE_MAIL:
            blocks.setdefault("d:" + d, []).append(i)
    seen = set()
    for idxs in blocks.values():
        for i, j in combinations(sorted(set(idxs)), 2):
            if (i, j) not in seen:
                seen.add((i, j))
                yield i, j


def find_duplicates(accounts):
    """Return (auto_pairs, review_pairs). Each pair is a dict with ids, score, reason."""
    auto, review = [], []
    for i, j in candidate_pairs(accounts):
        a, b = accounts[i], accounts[j]
        score, reason = score_pair(a, b)
        item = {"a": a["account_id"], "b": b["account_id"], "score": score, "reason": reason}
        if score >= AUTO_MERGE:
            auto.append(item)
        elif score >= REVIEW:
            review.append(item)
    return auto, review


def cluster(accounts, auto_pairs):
    """Union-find over auto-merged pairs. Returns {survivor_id: [member ids]}."""
    parent = {a["account_id"]: a["account_id"] for a in accounts}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for p in auto_pairs:
        ra, rb = find(p["a"]), find(p["b"])
        if ra != rb:
            parent[rb] = ra
    groups = {}
    for a in accounts:
        groups.setdefault(find(a["account_id"]), []).append(a)
    result = {}
    for members in groups.values():
        filled = lambda r: sum(1 for k in ("domain", "country", "industry", "headcount") if r.get(k))
        survivor = sorted(members, key=lambda r: (-filled(r), r["account_id"]))[0]
        result[survivor["account_id"]] = sorted(m["account_id"] for m in members)
    return result
