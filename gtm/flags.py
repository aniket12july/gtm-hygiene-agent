"""Pipeline hygiene: find open deals that need attention and say what to do."""
from datetime import date

OPEN_STAGES = {"Qualified", "Proposal", "Negotiation"}
STALE_DAYS = 21
VERY_STALE_DAYS = 45


def _d(s):
    return date.fromisoformat(s) if s else None


def flag_deals(deals, today):
    """Return a list of flags: deal_id, owner, kind, severity (1 high .. 3 low), action."""
    out = []
    for d in deals:
        if d["stage"] not in OPEN_STAGES:
            continue
        add = lambda kind, sev, action: out.append(
            {"deal_id": d["deal_id"], "account_id": d["account_id"], "owner": d["owner"],
             "kind": kind, "severity": sev, "action": action, "amount": d.get("amount") or ""})
        last = _d(d.get("last_activity"))
        if last is None:
            add("NO_ACTIVITY", 1, "Log the last contact or close the deal")
        else:
            idle = (today - last).days
            if idle > VERY_STALE_DAYS:
                add("STALE", 1, f"No activity for {idle} days: re-engage or close as lost")
            elif idle > STALE_DAYS:
                add("STALE", 2, f"No activity for {idle} days: schedule a follow-up")
        if not (d.get("next_step") or "").strip():
            add("NO_NEXT_STEP", 2, "Add a next step with a date")
        close = _d(d.get("close_date"))
        if close and close < today:
            add("CLOSE_DATE_PASSED", 2, f"Close date was {close.isoformat()}: update it")
        if not str(d.get("amount") or "").strip():
            add("NO_AMOUNT", 3, "Add a deal amount")
    return out
