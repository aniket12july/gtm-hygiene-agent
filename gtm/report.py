"""Static HTML briefing: one section per owner, then the human review queue."""
import html
from collections import defaultdict

E = html.escape
CSS = ("body{font:15px/1.5 system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#1b1f24}"
       "h2{margin-top:32px;border-bottom:1px solid #ccd}table{border-collapse:collapse;width:100%}"
       "td,th{border-bottom:1px solid #e3e6ea;padding:6px 8px;text-align:left;vertical-align:top}"
       ".mu{color:#5d6673;font-size:13px}.sev1{color:#b3261e;font-weight:600}")


def write(path, today, by_id, deals, enr, scores, flags, auto, review, summary, top_n):
    deals_by = {d["deal_id"]: d for d in deals}
    name = lambda i: by_id[i]["name"] if i in by_id else i
    out = [f"<!doctype html><meta charset=utf-8><title>GTM briefing</title><style>{CSS}</style>",
           f"<h1>Morning briefing, {E(today.isoformat())}</h1>",
           "<p class=mu>" + E(", ".join(f"{k}: {v}" for k, v in summary.items())) + "</p>"]
    owners = sorted({s[3] for s in scores} | {f["owner"] for f in flags})
    for owner in owners:
        out.append(f"<h2>{E(owner)}</h2><h3>Accounts to approach</h3><table>")
        mine = sorted([s for s in scores if s[3] == owner], key=lambda s: -s[1])[:top_n]
        for aid, pts, why, _ in mine:
            out.append(f"<tr><td><b>{E(name(aid))}</b><br><span class=mu>{E(why)}</span></td><td>{pts} pts</td></tr>")
        out.append("</table><h3>Deals needing attention</h3><table>")
        theirs = sorted([f for f in flags if f["owner"] == owner], key=lambda f: (f["severity"], f["deal_id"]))
        if not theirs:
            out.append("<tr><td class=mu>Nothing flagged.</td></tr>")
        for f in theirs:
            d = deals_by[f["deal_id"]]
            out.append(f"<tr><td class=sev{f['severity']}>{E(f['kind'])}</td>"
                       f"<td>{E(name(f['account_id']))}<br><span class=mu>{E(d['stage'])}"
                       f"{(' · EUR ' + E(str(f['amount']))) if f['amount'] else ''}</span></td>"
                       f"<td>{E(f['action'])}</td></tr>")
        out.append("</table>")
    out.append("<h2>Review queue</h2><h3>Possible duplicates (not merged)</h3><table>")
    for p in sorted(review, key=lambda p: -p["score"]):
        out.append(f"<tr><td>{E(name(p['a']))}<br>{E(name(p['b']))}</td>"
                   f"<td>{p['score']:.0f}</td><td class=mu>{E(p['reason'])}</td></tr>")
    out.append("</table><h3>Enrichments the model was unsure about</h3><table>")
    for e in enr.values():
        if not e.trusted():
            out.append(f"<tr><td>{E(name(e.account_id))}</td><td>{E(e.industry)}</td>"
                       f"<td>{e.confidence:.2f}</td><td class=mu>{E(e.reason)}</td></tr>")
    out.append("</table>")
    path.write_text("\n".join(out), encoding="utf-8")
