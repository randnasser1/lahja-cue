"""CLI: python -m arabculture_eval {validate,build,run,report} ..."""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # Arabic output on Windows consoles
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass

    ap = argparse.ArgumentParser(prog="arabculture_eval")
    sub = ap.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("validate", help="check a concepts file against the dataset rules")
    v.add_argument("data")
    v.add_argument("--countries", default="data/countries.json")
    v.add_argument("--strict", action="store_true", help="treat warnings as errors")
    v.add_argument("--quiet", action="store_true", help="print counts, not every warning")

    b = sub.add_parser("build", help="show how many prompts a config produces, and a few examples")
    b.add_argument("config")

    r = sub.add_parser("run", help="run every model in a config")
    r.add_argument("config")
    r.add_argument("--max-prompts", type=int, default=None, help="smoke test: only the first N prompts")
    r.add_argument("--only", nargs="*", help="only these model names from the config")

    rp = sub.add_parser("report", help="re-score saved responses and rewrite reports")
    rp.add_argument("run_dir")
    rp.add_argument("--data")
    rp.add_argument("--countries")

    args = ap.parse_args(argv)

    if args.cmd == "validate":
        from .data import load_concepts, load_countries, n_items, validate
        concepts = load_concepts(args.data, include_dropped=True)
        countries = load_countries(args.countries)
        errors, warnings = validate(concepts, countries)
        live = [c for c in concepts if c["status"] != "dropped"]
        per_country = Counter(cc for c in live for cc in c["countries"])
        print(f"{len(live)} concepts, {n_items(live)} items  |  per country: "
              + ", ".join(f"{k} {v}" for k, v in sorted(per_country.items())))
        print("domains: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(c['domain'] for c in live).items())))
        for e in errors:
            print(f"ERROR   {e}")
        if args.quiet:
            kinds = Counter(w.split(": ", 1)[1].split(" ")[0] if ": " in w else w for w in warnings)
            print(f"{len(warnings)} warnings: " + ", ".join(f"{k}… ×{n}" for k, n in kinds.most_common()))
        else:
            for w in warnings:
                print(f"warning {w}")
        print(f"\n{len(errors)} errors, {len(warnings)} warnings")
        return 1 if errors or (args.strict and warnings) else 0

    if args.cmd == "build":
        from .runner import run
        run(args.config, dry_run=True)
        return 0

    if args.cmd == "run":
        from .runner import run
        run(args.config, max_prompts=args.max_prompts, only=args.only)
        return 0

    if args.cmd == "report":
        from .runner import report
        report(Path(args.run_dir), data=args.data, countries=args.countries)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
