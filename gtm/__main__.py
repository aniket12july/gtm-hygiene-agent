import argparse
from datetime import date

from . import synth
from .enrich import get_enricher
from .evaluate import evaluate
from .pipeline import run


def main():
    ap = argparse.ArgumentParser(prog="gtm", description="CRM hygiene agent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="create synthetic CRM data")
    g.add_argument("--seed", type=int, default=7)
    r = sub.add_parser("run", help="run the pipeline and write out/report.html")
    r.add_argument("--enricher", choices=["mock", "claude"], default="mock")
    d = sub.add_parser("demo", help="generate, run, evaluate")
    d.add_argument("--enricher", choices=["mock", "claude"], default="mock")
    d.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    if a.cmd == "generate":
        print("accounts, deals:", synth.generate("data", seed=a.seed))
        return
    if a.cmd == "demo":
        print("accounts, deals:", synth.generate("data", seed=a.seed))
    summary, result = run("data", "out", get_enricher(a.enricher), today=date.today())
    print("RUN SUMMARY")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    if a.cmd == "demo":
        print("EVALUATION AGAINST KNOWN ANSWERS")
        for k, v in evaluate("data", result).items():
            print(f"  {k}: {v}")
    print("Report: out/report.html   Database: out/gtm.db")


if __name__ == "__main__":
    main()
