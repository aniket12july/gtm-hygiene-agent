"""Synthetic CRM data with known answers. No real company data is used.

Writes accounts.csv and deals.csv (what the agent sees) and truth.csv (what it
should find). Companies are invented from word lists; any match to a real
company is a coincidence.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

PREFIX = ["Nord", "Sued", "Rhein", "Alpen", "Baltic", "Hansa", "Franken", "Isar",
          "Elbe", "Main", "Weser", "Donau", "Harz", "Spree", "Neckar"]
CORES = {
    "Financial services": ["Bank", "Versicherung", "Kapital"],
    "Healthcare": ["Klinik", "Pharma", "Medizintechnik"],
    "Manufacturing": ["Maschinenbau", "Metallwerke", "Werkzeuge"],
    "Technology": ["Software", "Systems", "Cloud"],
    "Logistics": ["Logistik", "Transport", "Spedition"],
    "Energy": ["Energie", "Netze", "Solar"],
    "Retail": ["Handel", "Markt", "Mode"],
}
BANDS = ["1-50", "51-250", "251-1000", "1001-5000", "5000+"]
OWNERS = ["Mara Voss", "Jonas Keller", "Elif Aydin", "Tom Brandt"]
OPEN_STAGES = ["Qualified", "Proposal", "Negotiation"]
TLD = {"DE": "de", "AT": "at", "CH": "ch"}
SUFFIX = {"DE": ["GmbH", "AG", "SE"], "AT": ["GmbH", "AG"], "CH": ["AG", "GmbH"]}


def _typo(name, rng):
    """Swap two adjacent letters, never in the first three characters."""
    idx = [i for i in range(3, len(name) - 1) if name[i].isalpha() and name[i + 1].isalpha()]
    if not idx:
        return name
    i = rng.choice(idx)
    return name[:i] + name[i + 1] + name[i] + name[i + 2:]


def _variant(row, rng):
    """Return a messy copy of a clean account row."""
    r = dict(row)
    kind = rng.choice(["suffix", "upper", "punct", "typo", "group"])
    base = r["name"].rsplit(" ", 1)[0]
    if kind == "suffix":
        r["name"] = base + " GmbH & Co. KG"
    elif kind == "upper":
        r["name"] = r["name"].upper()
    elif kind == "punct":
        r["name"] = base.replace(" ", "  ") + ", " + r["name"].rsplit(" ", 1)[1].lower()
    elif kind == "typo":
        r["name"] = _typo(r["name"], rng)
    else:
        r["name"] = base + " Group"
    roll = rng.random()
    if roll < 0.3:
        r["domain"] = ""
    elif roll < 0.55:
        r["domain"] = "https://www." + r["domain"] + "/"
    return r


def generate(out_dir, seed=7, today=None, n_companies=45):
    rng = random.Random(seed)
    today = today or date.today()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    companies = []
    used = set()
    while len(companies) < n_companies:
        ind = rng.choice(list(CORES))
        pre, core = rng.choice(PREFIX), rng.choice(CORES[ind])
        if (pre, core) in used:
            continue
        used.add((pre, core))
        country = rng.choices(["DE", "AT", "CH"], [70, 15, 15])[0]
        companies.append({
            "true_id": f"C{len(companies) + 1:03d}",
            "name": f"{pre} {core} {rng.choice(SUFFIX[country])}",
            "domain": f"{(pre + core).lower()}.{TLD[country]}",
            "country": country, "industry": ind, "band": rng.choice(BANDS)})
    accounts, truth, n = [], [], 0

    def add(row, true_row):
        nonlocal n
        n += 1
        aid = f"A{n:03d}"
        accounts.append({"account_id": aid, "name": row["name"], "domain": row["domain"],
                         "country": row["country"] if rng.random() > 0.15 else "",
                         "owner": rng.choice(OWNERS), "industry": "", "headcount": ""})
        truth.append({"account_id": aid, "true_company_id": true_row["true_id"],
                      "true_industry": true_row["industry"], "true_headcount_band": true_row["band"]})
        return aid

    by_company = {}
    for c in companies:
        by_company[c["true_id"]] = [add(c, c)]
        if rng.random() < 0.45:
            for _ in range(rng.choice([1, 1, 2])):
                by_company[c["true_id"]].append(add(_variant(c, rng), c))
    # Hard negatives: same name, different company (other country and domain).
    for c in rng.sample(companies, 5):
        other = dict(c)
        other["true_id"] = f"X{c['true_id'][1:]}"
        other["country"] = "CH" if c["country"] != "CH" else "AT"
        other["domain"] = c["domain"].rsplit(".", 1)[0] + "-" + other["country"].lower() + "." + TLD[other["country"]]
        by_company[other["true_id"]] = [add(other, other)]
    rng.shuffle(accounts)
    deals = []
    for ids in by_company.values():
        if rng.random() < 0.6:
            for _ in range(rng.choice([1, 1, 2])):
                stage = rng.choices(OPEN_STAGES + ["Closed Won", "Closed Lost"], [3, 3, 2, 1, 1])[0]
                deals.append({
                    "deal_id": f"D{len(deals) + 1:03d}", "account_id": rng.choice(ids),
                    "owner": rng.choice(OWNERS), "stage": stage,
                    "amount": "" if rng.random() < 0.1 else rng.choice([8000, 15000, 24000, 40000, 75000]),
                    "close_date": (today + timedelta(days=rng.randint(-20, 60))).isoformat(),
                    "last_activity": (today - timedelta(days=rng.randint(0, 70))).isoformat(),
                    "next_step": "" if rng.random() < 0.3 else rng.choice(["Send proposal", "Call CFO", "Demo on Thursday", "Legal review"])})
    for name, rows in (("accounts", accounts), ("deals", deals), ("truth", truth)):
        with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    return len(accounts), len(deals)
