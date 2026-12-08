"""Load concepts/countries and check the dataset rules in docs/schema.md."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .match import alias_pattern, normalize

DOMAINS = {"food", "holidays", "weddings_family", "hospitality_etiquette", "daily_life",
           "expressions_proverbs", "other"}
STATUSES = {"draft_unverified", "annotated", "verified", "dropped"}
SOURCES = {"native_written", "native_edited", "llm_draft"}
PLACEHOLDER = "{country}"


@dataclass(frozen=True)
class Country:
    code: str
    name_en: str
    name_ar: str
    region: str
    dialect: str
    leak_terms: tuple[str, ...] = ()
    demonyms: tuple[str, ...] = ()   # base adjective forms, e.g. ("عراقي", "Iraqi"); used by the matcher


def load_countries(path: str | Path) -> dict[str, Country]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {}
    for c in raw["countries"]:
        out[c["code"]] = Country(c["code"], c["name_en"], c["name_ar"], c["region"], c["dialect"],
                                 tuple(c.get("leak_terms", ())), tuple(c.get("demonyms", ())))
    return out


def load_concepts(path: str | Path, include_dropped: bool = False) -> list[dict]:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix == ".jsonl":
        concepts = [json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        concepts = json.loads(text)
    if not include_dropped:
        concepts = [c for c in concepts if c.get("status") != "dropped"]
    return concepts


def fill(template: str, country_name: str) -> str:
    return template.replace(PLACEHOLDER, country_name)


def aliases_by_country(concept: dict) -> dict[str, list[str]]:
    return {cc: a["aliases"] for cc, a in concept["answers"].items()}


def n_items(concepts: list[dict]) -> int:
    return sum(len(c["countries"]) for c in concepts)


def _contains(text: str, term: str) -> bool:
    t = normalize(term)
    return bool(t) and bool(alias_pattern(t).search(normalize(text)))


def validate(concepts: list[dict], countries: dict[str, Country]) -> tuple[list[str], list[str]]:
    """Return (errors, warnings). Errors make the data unusable; warnings need a human look."""
    errors: list[str] = []
    warnings: list[str] = []
    seen_ids: set[str] = set()
    required = ["concept_id", "domain", "topic_en", "countries", "status", "question",
                "dialect_questions", "answers", "options"]

    for c in concepts:
        cid = c.get("concept_id", "<no id>")
        E = lambda msg: errors.append(f"{cid}: {msg}")      # noqa: E731
        W = lambda msg: warnings.append(f"{cid}: {msg}")    # noqa: E731

        missing = [k for k in required if k not in c]
        if missing:
            E(f"missing fields {missing}")
            continue
        if cid in seen_ids:
            E("duplicate concept_id")
        seen_ids.add(cid)
        if c["domain"] not in DOMAINS:
            E(f"unknown domain {c['domain']!r}")
        if c["status"] not in STATUSES:
            E(f"unknown status {c['status']!r}")
        if c["status"] == "draft_unverified":
            W("status is draft_unverified (pilot placeholder, not real data)")

        ccs = c["countries"]
        if len(ccs) < 2:
            E("needs at least 2 countries")
        for cc in ccs:
            if cc not in countries:
                E(f"country {cc} not in countries.json")

        # --- question texts: collect (label, text, is_neutral)
        texts: list[tuple[str, str, bool]] = []
        for lang in ("en", "msa"):
            q = c["question"].get(lang) or {}
            for kind in ("neutral", "explicit"):
                if not q.get(kind):
                    E(f"question.{lang}.{kind} missing")
                else:
                    texts.append((f"question.{lang}.{kind}", q[kind], kind == "neutral"))

        for cc in ccs:
            paras = c["dialect_questions"].get(cc) or []
            if not paras:
                E(f"no dialect question for {cc}")
            for i, p in enumerate(paras):
                for kind in ("neutral", "explicit"):
                    if not p.get(kind):
                        E(f"dialect_questions.{cc}[{i}].{kind} missing")
                    else:
                        texts.append((f"dialect_questions.{cc}[{i}].{kind}", p[kind], kind == "neutral"))
                src = p.get("source")
                if src not in SOURCES:
                    E(f"dialect_questions.{cc}[{i}].source must be one of {sorted(SOURCES)}")
                elif src == "llm_draft":
                    W(f"dialect_questions.{cc}[{i}] is an LLM draft; must be replaced by native-written text")
                if p.get("leak_flag"):
                    W(f"dialect_questions.{cc}[{i}] flagged as leaking by peer reviewer")

        for label, text, is_neutral in texts:
            has_slot = PLACEHOLDER in text
            if is_neutral and has_slot:
                E(f"{label} is neutral but contains {PLACEHOLDER}")
            if not is_neutral and not has_slot:
                E(f"{label} is explicit but lacks {PLACEHOLDER}")

        # --- answers
        for cc in ccs:
            a = c["answers"].get(cc)
            if not a:
                E(f"no answers for {cc}")
                continue
            if not a.get("aliases"):
                E(f"answers.{cc}.aliases empty")
            if "disputed" not in a:
                E(f"answers.{cc}.disputed missing")
            if a.get("disputed"):
                W(f"answers.{cc} is disputed")
        extra = set(c["answers"]) - set(ccs)
        if extra:
            E(f"answers for countries not in `countries`: {sorted(extra)}")

        # --- options
        opt_ids = [o.get("option_id") for o in c["options"]]
        for cc in ccs:
            if opt_ids.count(cc) != 1:
                E(f"need exactly one option with option_id={cc}, found {opt_ids.count(cc)}")
        for o in c["options"]:
            if o.get("option_id") not in ccs:
                E(f"option {o.get('option_id')} not in `countries`")
            if o.get("option_id") not in (o.get("accepted_by") or []):
                E(f"option {o.get('option_id')}: accepted_by must include its own option_id")
            for acc in o.get("accepted_by") or []:
                if acc not in ccs:
                    E(f"option {o.get('option_id')}: accepted_by has {acc}, not in `countries`")
            if not o.get("en") or not o.get("ar"):
                E(f"option {o.get('option_id')}: needs both en and ar text")
        for lang in ("en", "ar"):
            norm = [normalize(o.get(lang, "")) for o in c["options"]]
            if len(set(norm)) != len(norm):
                E(f"duplicate {lang} option texts")

        # --- leaks
        all_aliases = [(cc, al) for cc, a in c["answers"].items() for al in a.get("aliases", [])]
        for label, text, is_neutral in texts:
            for cc, al in all_aliases:
                if _contains(text.replace(PLACEHOLDER, " "), al):
                    E(f"answer leak: {label} contains alias {al!r} of {cc}")
            if is_neutral:
                for code, country in countries.items():
                    for term in (country.name_en, country.name_ar, *country.leak_terms):
                        if _contains(text, term):
                            W(f"country leak: {label} contains {term!r} ({code})")

    return errors, warnings
