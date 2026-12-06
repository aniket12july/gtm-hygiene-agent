"""Account priority score. Every point comes with a reason a salesperson can read."""
INDUSTRY_POINTS = {"Financial services": 30, "Healthcare": 25, "Technology": 20, "Energy": 20,
                   "Manufacturing": 15, "Logistics": 15, "Retail": 10, "Other": 0}
BAND_POINTS = {"5000+": 30, "1001-5000": 30, "251-1000": 25, "51-250": 15, "1-50": 5, "unknown": 0}
DACH = {"DE", "AT", "CH"}
MAX_POINTS = 30 + 30 + 15 + 10


def score_account(account, enrichment, has_open_deal):
    """Return (points, [reasons]). Untrusted enrichment earns no points."""
    points, why = 0, []
    if enrichment.trusted():
        ip = INDUSTRY_POINTS[enrichment.industry]
        bp = BAND_POINTS[enrichment.headcount_band]
        points += ip + bp
        why.append(f"industry {enrichment.industry}: +{ip}")
        why.append(f"headcount {enrichment.headcount_band}: +{bp}")
    else:
        why.append("industry and headcount not confirmed: +0 (needs review)")
    if (account.get("country") or "").upper() in DACH:
        points += 15
        why.append("DACH country: +15")
    if not has_open_deal:
        points += 10
        why.append("no open deal yet: +10")
    return points, why
