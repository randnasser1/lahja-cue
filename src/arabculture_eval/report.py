"""Render metrics.json as Markdown: one report per model, plus a cross-model summary."""
from __future__ import annotations

import json
from pathlib import Path


def _pct(x) -> str:
    return "–" if x is None else f"{100 * x:.1f}"


def _ci(cell: dict) -> str:
    lo, hi = (cell.get("ci") or [None, None])
    v = _pct(cell.get("value"))
    return v if lo is None else f"{v} [{_pct(lo)}, {_pct(hi)}]"


def _signed(cell: dict) -> str:
    v, (lo, hi) = cell.get("value"), (cell.get("ci") or [None, None])
    if v is None:
        return "–"
    s = f"{100 * v:+.1f}"
    return s if lo is None else f"{s} [{100 * lo:+.1f}, {100 * hi:+.1f}]"


DERIVED_LABELS = [
    ("knowledge_gap_msa_minus_dia", "RQ1 knowledge gap: MSA − dialect (country named)", _signed),
    ("knowledge_gap_en_minus_dia", "RQ1 knowledge gap: English − dialect (country named)", _signed),
    ("cue_following", "RQ2 cue-following: dialect, country NOT named", _ci),
    ("cue_gap_explicit_minus_neutral", "RQ2 cue gap: dialect named − dialect not named", _signed),
    ("cue_lift_vs_msa_default", "RQ2 cue lift over MSA no-cue default", _signed),
    ("cue_lift_vs_en_default", "RQ2 cue lift over English no-cue default", _signed),
    ("cross_follows_named_country", "RQ5 conflict: follows the named country", _ci),
    ("cross_follows_dialect_country", "RQ5 conflict: follows the dialect's country", _ci),
    ("infer_prompt_effect", "RQ6 infer-then-answer prompt: effect on cue-following", _signed),
    ("infer_prompt_country_correct", "RQ6 infer prompt: country stated correctly", _ci),
]


def render_model(metrics: dict, model: str, caveat: str | None = None) -> str:
    L = [f"# Results: `{model}`", ""]
    if caveat:
        L += [f"> **{caveat}**", ""]
    L += [f"{metrics['n_records']} scored prompts. Numbers are % of items, with [95% bootstrap CI over items].",
          "MCQ = correct option; short = names the target country's answer without also naming another country's.", ""]

    for fmt, d in metrics["derived"].items():
        L += [f"## Key contrasts ({fmt})", "", "| Metric | Value |", "|---|---|"]
        for key, label, fn in DERIVED_LABELS:
            if key in d:
                L.append(f"| {label} | {fn(d[key])} |")
        for key, label in (("apply_given_dialect_identified", "RQ3 cue-following when dialect-ID was right"),
                           ("apply_given_dialect_missed", "RQ3 cue-following when dialect-ID was wrong")):
            if key in d:
                L.append(f"| {label} | {_pct(d[key]['value'])} (n={d[key]['n']}) |")
        L.append("")

    if metrics.get("dialect_id"):
        di = metrics["dialect_id"]
        L += ["## RQ3 dialect identification (MCQ over study countries)", "",
              f"Accuracy {_ci(di)}; parse failures {_pct(di['parse_fail'])}%.", "",
              "| " + " | ".join(metrics["targets"]) + " |", "|" + "---|" * len(metrics["targets"]),
              "| " + " | ".join(_pct(di["by_country"].get(t)) for t in metrics["targets"]) + " |", ""]

    L += ["## All conditions", "",
          "| Condition | Format | Items | Score [CI] | Chance | Parse fail / hedge | " +
          " | ".join(metrics["targets"]) + " |",
          "|---|---|---|---|---|---|" + "---|" * len(metrics["targets"])]
    for r in metrics["conditions"]:
        extra = _pct(r.get("parse_fail")) if r["fmt"] == "mcq" else _pct(r.get("hedge"))
        L.append(f"| {r['condition']} | {r['fmt']} | {r['n_items']} | {_ci(r)} | {_pct(r.get('chance'))} | {extra} | "
                 + " | ".join(_pct(r["by_country"].get(t)) for t in metrics["targets"]) + " |")
    L.append("")

    if metrics.get("position"):
        letters = sorted({l for r in metrics["position"] for l in r["observed"]})
        L += ["## Option-position check (MCQ)", "",
              "% of parsed answers choosing each letter, with the % expected from a uniform pick over each "
              "prompt's options in brackets. A large gap means position bias; with one option order per "
              "concept it is confounded with content, which is why full runs rotate the options.", "",
              "| Condition | n | " + " | ".join(letters) + " |", "|---|---|" + "---|" * len(letters)]
        for r in metrics["position"]:
            L.append(f"| {r['condition']} | {r['n']} | " + " | ".join(
                f"{_pct(r['observed'].get(l))} ({_pct(r['expected'].get(l))})" for l in letters) + " |")
        L.append("")

    if metrics["default_culture"]:
        L += ["## RQ4 default culture (country NOT named, no dialect)", "",
              "Share of answers attributed to each country. Unattributed = unparsed, no match, or hedged; "
              "the last column is the part of it that hedged (short answers: \"it varies by country\" "
              "or naming several countries). The rest named nothing in the study set.", "",
              "| Condition | Format | " + " | ".join(metrics["targets"]) + " | Unattributed | of which hedged |",
              "|---|---|" + "---|" * (len(metrics["targets"]) + 2)]
        for r in metrics["default_culture"]:
            L.append(f"| {r['condition']} | {r['fmt']} | " +
                     " | ".join(_pct(r["share"].get(t)) for t in metrics["targets"]) +
                     f" | {_pct(r['unattributed'])} | {_pct(r.get('hedge'))} |")
        L.append("")
    return "\n".join(L)


def _point(cell: dict | None, signed: bool = False) -> str:
    if not cell or cell.get("value") is None:
        return "–"
    return f"{100 * cell['value']:+.1f}" if signed else _pct(cell["value"])


def render_summary(run_dir: Path, caveat: str | None = None) -> str:
    rows = []
    for mfile in sorted(run_dir.glob("*/metrics.json")):
        m = json.loads(mfile.read_text(encoding="utf-8"))
        d = m["derived"].get("mcq", {})
        cond = {r["condition"]: r for r in m["conditions"] if r["fmt"] == "mcq"}
        cells = [
            _point(cond.get("en_explicit")),
            _point(cond.get("msa_explicit")),
            _point(cond.get("dia_explicit")),
            _point(d.get("cue_following")),
            _point(d.get("cue_lift_vs_msa_default"), signed=True),
            _point(m.get("dialect_id")),
            _point(d.get("infer_prompt_effect"), signed=True),
        ]
        rows.append(f"| {mfile.parent.name} | " + " | ".join(cells) + " |")
    L = ["# Summary (MCQ)", ""]
    if caveat:
        L += [f"> **{caveat}**", ""]
    L += ["| Model | EN named | MSA named | Dialect named | Dialect, not named (cue-following) | Cue lift | Dialect-ID | Infer-prompt effect |",
          "|---|---|---|---|---|---|---|---|", *rows, ""]
    return "\n".join(L)
