"""Compare the agent's output with the known answers in truth.csv."""
from itertools import combinations
from .pipeline import read_csv


def evaluate(data_dir, result):
    truth = {r["account_id"]: r for r in read_csv(f"{data_dir}/truth.csv")}
    same = lambda a, b: truth[a]["true_company_id"] == truth[b]["true_company_id"]
    true_pairs = {frozenset(p) for p in combinations(truth, 2) if same(*p)}
    auto = {frozenset((p["a"], p["b"])) for p in result["auto"]}
    review = {frozenset((p["a"], p["b"])) for p in result["review"]}
    wrong_merges = [p for p in auto if p not in true_pairs]
    ev = {
        "true_duplicate_pairs": len(true_pairs),
        "auto_merged": len(auto),
        "wrong_auto_merges": len(wrong_merges),
        "auto_precision": round(1 - len(wrong_merges) / len(auto), 3) if auto else None,
        "found_by_auto": len(auto & true_pairs),
        "found_in_review": len(review & true_pairs),
        "missed_entirely": len(true_pairs - auto - review),
        "false_alarms_in_review": len(review - true_pairs),
    }
    enr = result["enrichments"]
    trusted = [e for e in enr.values() if e.trusted()]
    ok = lambda e: e.industry == truth[e.account_id]["true_industry"]
    ev["enriched"] = len(enr)
    ev["trusted_enrichments"] = len(trusted)
    ev["industry_accuracy_all"] = round(sum(map(ok, enr.values())) / len(enr), 3) if enr else None
    ev["industry_accuracy_trusted"] = round(sum(map(ok, trusted)) / len(trusted), 3) if trusted else None
    known = [e for e in trusted if e.headcount_band != "unknown"]
    ev["headcount_accuracy_trusted"] = (round(sum(e.headcount_band == truth[e.account_id]["true_headcount_band"]
                                                   for e in known) / len(known), 3) if known else None)
    return ev
