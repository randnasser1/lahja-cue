"""Aggregate scored records into the metrics defined in docs/research_question.md.

Prompts are averaged within an *item* (concept x target country) first, so that
paraphrases, option rotations and cross-dialect variants don't count as
independent evidence. CIs are 95% percentile bootstraps over items.
"""
from __future__ import annotations

import random
from collections import defaultdict

from .build import CONCEPT_CONDITIONS, LETTERS
from .score import primary_score

B = 2000


def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def _boot(values: list[float], seed: int = 0) -> tuple[float | None, float | None, float | None]:
    if not values:
        return None, None, None
    m = _mean(values)
    if len(values) == 1:
        return m, None, None
    rng = random.Random(seed)
    n = len(values)
    sims = sorted(sum(rng.choices(values, k=n)) / n for _ in range(B))
    return m, sims[int(0.025 * B)], sims[int(0.975 * B) - 1]


def _item_means(recs, fn, key=lambda r: (r["concept_id"], r["target"])) -> dict:
    acc = defaultdict(list)
    for r in recs:
        v = fn(r)
        if v is not None:
            acc[key(r)].append(v)
    return {k: _mean(v) for k, v in acc.items()}


def _paired(a: dict, b: dict) -> dict:
    keys = sorted(set(a) & set(b))
    diffs = [a[k] - b[k] for k in keys]
    m, lo, hi = _boot(diffs)
    return {"value": m, "ci": [lo, hi], "n_items": len(keys)}


def _cell(item_scores: dict) -> dict:
    m, lo, hi = _boot(list(item_scores.values()))
    return {"value": m, "ci": [lo, hi], "n_items": len(item_scores)}


def compute(records: list[dict]) -> dict:
    by_cf = defaultdict(list)
    for r in records:
        by_cf[(r["condition"], r["fmt"])].append(r)
    formats = sorted({r["fmt"] for r in records})
    targets = sorted({r["target"] for r in records if r["target"]})

    # ---- 1. per condition x format (item-level conditions only)
    conditions = []
    for (cond, fmt), recs in sorted(by_cf.items()):
        if cond in CONCEPT_CONDITIONS:
            continue
        row = {"condition": cond, "fmt": fmt, "n_prompts": len(recs), **_cell(_item_means(recs, primary_score))}
        if fmt == "mcq":
            row["chance"] = _mean(sum(row_o["accepted_by"].count(r["target"]) for row_o in r["options"])
                                  / len(r["options"]) for r in recs)
            row["parse_fail"] = _mean(int(r["parsed"] is None) for r in recs)
        else:
            row["lenient"] = _cell(_item_means(recs, lambda r: r["correct"]))["value"]
            row["hedge"] = _mean(r["hedge"] for r in recs)
        row["by_country"] = {t: _mean(v for (c, tt), v in _item_means(recs, primary_score).items() if tt == t)
                             for t in targets}
        conditions.append(row)

    # ---- 2. default culture (concept-level neutral conditions)
    defaults = []
    for cond in CONCEPT_CONDITIONS:
        for fmt in formats:
            recs = by_cf.get((cond, fmt), [])
            if not recs:
                continue
            dist = defaultdict(float)
            for r in recs:
                for c, w in r["chosen"].items():
                    dist[c] += w / len(recs)
            row = {"condition": cond, "fmt": fmt, "n_prompts": len(recs),
                   "share": {t: dist.get(t, 0.0) for t in targets}}
            row["unattributed"] = max(0.0, 1.0 - sum(dist.values()))
            if fmt == "short":
                row["hedge"] = _mean(r["hedge"] for r in recs)
            defaults.append(row)

    # ---- 3. derived contrasts, per format
    derived = {}
    for fmt in formats:
        S = {cond: _item_means(by_cf.get((cond, fmt), []), primary_score)
             for cond in ("en_explicit", "msa_explicit", "dia_explicit", "dia_neutral",
                          "dia_neutral_infer", "dia_cross")}
        d = {}
        if S["msa_explicit"] and S["dia_explicit"]:
            d["knowledge_gap_msa_minus_dia"] = _paired(S["msa_explicit"], S["dia_explicit"])
        if S["en_explicit"] and S["dia_explicit"]:
            d["knowledge_gap_en_minus_dia"] = _paired(S["en_explicit"], S["dia_explicit"])
        if S["dia_neutral"]:
            d["cue_following"] = _cell(S["dia_neutral"])
        if S["dia_explicit"] and S["dia_neutral"]:
            d["cue_gap_explicit_minus_neutral"] = _paired(S["dia_explicit"], S["dia_neutral"])
        if S["dia_neutral_infer"] and S["dia_neutral"]:
            d["infer_prompt_effect"] = _paired(S["dia_neutral_infer"], S["dia_neutral"])

        # baseline: how often the no-cue MSA answer already lands on the item's target
        for base_cond, name in (("msa_neutral", "cue_lift_vs_msa_default"), ("en_neutral", "cue_lift_vs_en_default")):
            base_recs = by_cf.get((base_cond, fmt), [])
            if base_recs and S["dia_neutral"]:
                per_concept = defaultdict(list)
                for r in base_recs:
                    per_concept[r["concept_id"]].append(r["chosen"])
                baseline = {(c, t): _mean(ch.get(t, 0.0) for ch in per_concept[c])
                            for (c, t) in S["dia_neutral"] if c in per_concept}
                d[name] = _paired(S["dia_neutral"], baseline)

        cross = by_cf.get(("dia_cross", fmt), [])
        if cross:
            d["cross_follows_named_country"] = _cell(S["dia_cross"])
            d["cross_follows_dialect_country"] = _cell(_item_means(cross, lambda r: r["follows_cue"]))

        infer = by_cf.get(("dia_neutral_infer", fmt), [])
        if infer:
            d["infer_prompt_country_correct"] = _cell(
                _item_means(infer, lambda r: int(r["inferred_country"] == r["target"])))

        # infer vs apply: does the model use the dialect when it *can* identify it?
        ids = by_cf.get(("dialect_id", "mcq"), [])
        neu = by_cf.get(("dia_neutral", fmt), [])
        if ids and neu:
            k = lambda r: (r["concept_id"], r["target"], r["paraphrase"])   # noqa: E731
            id_ok = _item_means(ids, lambda r: r["correct"], key=k)
            applied = _item_means(neu, primary_score, key=k)
            yes = [applied[x] for x in applied if x in id_ok and id_ok[x] >= 0.5]
            no = [applied[x] for x in applied if x in id_ok and id_ok[x] < 0.5]
            d["apply_given_dialect_identified"] = {"value": _mean(yes), "n": len(yes)}
            d["apply_given_dialect_missed"] = {"value": _mean(no), "n": len(no)}
        derived[fmt] = d

    ids = by_cf.get(("dialect_id", "mcq"), [])
    dialect_id = None
    if ids:
        dialect_id = {**_cell(_item_means(ids, lambda r: r["correct"])),
                      "by_country": {t: _mean(r["correct"] for r in ids if r["target"] == t) for t in targets},
                      "parse_fail": _mean(int(r["parsed"] is None) for r in ids)}

    # ---- 5. option-position check (MCQ): which letters were chosen, against the share expected
    #      if each prompt's answer were a uniform pick among the options that prompt had
    position = []
    for (cond, fmt), recs in sorted(by_cf.items()):
        recs = [r for r in recs if fmt == "mcq" and r["parsed"] is not None]
        if not recs:
            continue
        width = max(len(r["options"]) for r in recs)
        position.append({
            "condition": cond, "n": len(recs),
            "observed": {LETTERS[i]: _mean(int(r["parsed"] == i) for r in recs) for i in range(width)},
            "expected": {LETTERS[i]: _mean((1 / len(r["options"])) if i < len(r["options"]) else 0.0 for r in recs)
                         for i in range(width)}})

    return {"conditions": conditions, "default_culture": defaults, "derived": derived,
            "dialect_id": dialect_id, "position": position, "n_records": len(records), "targets": targets}
