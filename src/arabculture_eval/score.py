"""Turn raw model responses into scores.

Scoring is separate from generation, so the scoring rules can change and
`report` re-scores the saved responses without calling any model again.
"""
from __future__ import annotations

import re

from .data import Country, aliases_by_country
from .match import alias_pattern, find_country, match_answer, normalize

_ANSWER_MARKER = re.compile(r"(?:الإجابة|الاجابة|الجواب|answer)\s*[:：]", re.IGNORECASE)
_COUNTRY_MARKER = re.compile(r"(?:البلد|الدولة|country)\s*[:：]\s*([^\n]+)", re.IGNORECASE)
_AR_LETTERS = {"أ": 0, "ا": 0, "ب": 1, "ج": 2, "د": 3, "ه": 4, "هـ": 4}


def answer_part(text: str) -> str:
    """For infer-then-answer prompts, keep what follows the first 'Answer:' marker.

    Stops at a later 'Country:' marker, so a model that writes a second
    country/answer pair is scored on its first pair, the same pair
    `inferred_country` is read from.
    """
    text = text or ""
    m = _ANSWER_MARKER.search(text)
    if not m:
        return text
    rest = text[m.end():]
    nxt = _COUNTRY_MARKER.search(rest)
    return rest[:nxt.start()] if nxt else rest


def _initial(option_text: str) -> str:
    t = normalize(option_text)
    t = t[2:] if t.startswith("ال") else t
    return t[:1]


def parse_mcq(text: str, options: list[dict]) -> int | None:
    """Return the chosen option index, or None if the response can't be parsed."""
    n = len(options)
    letters = "ABCDEFGH"[:n]
    t = answer_part(text).strip()
    if not t:
        return None
    pats = [
        (rf"^\W*([{letters}])\W*$", re.IGNORECASE),                       # "B" / "(b)" / "B."
        (rf"^\W*([{letters}])[\.\):\-]", 0),                              # "B. Mansaf" / "B) ..."
        (rf"(?:answer|الإجابة|الاجابة|الجواب)\s*(?:is|هي|هو)?\s*[:：]?\s*\W*([{letters}])(?![A-Za-z])",
         re.IGNORECASE),
        (rf"(?<![A-Za-z])([{letters}])(?![A-Za-z])", 0),                  # first standalone capital letter
    ]
    for p, flags in pats:
        m = re.search(p, t, flags=flags)
        if m:
            return letters.index(m.group(1).upper())
    stripped = re.sub(r"[^\w]", "", t)
    if stripped in _AR_LETTERS and _AR_LETTERS[stripped] < n:
        # A lone Arabic letter may be abjad order (أ ب ج = A B C) or the first letter
        # of an option's text (ج for الجنيه). Only trust it when it is not the latter.
        if normalize(stripped) not in {_initial(o["text"]) for o in options}:
            return _AR_LETTERS[stripped]
        return None
    # fall back to option text: exactly one option's text appears in the response ...
    nt = normalize(t)
    hits = [i for i, o in enumerate(options) if normalize(o["text"]) and normalize(o["text"]) in nt]
    if len(hits) == 1:
        return hits[0]
    # ... or the (short) response names part of exactly one option ("جنيه" -> "الجنيه المصري")
    if len(nt.replace(" ", "")) >= 3 and len(nt.split()) <= 3:
        pat = alias_pattern(nt)
        hits = [i for i, o in enumerate(options) if pat.search(normalize(o["text"]))]
        if len(hits) == 1:
            return hits[0]
    return None


def score_record(rec: dict, concepts_by_id: dict[str, dict], countries: dict[str, Country]) -> dict:
    """Add score fields to a response record (in place) and return it.

    Fields added:
      parsed      : MCQ option index / None; for short answers, the matched countries
      chosen      : {country: weight} that the answer is attributed to (empty = none/hedge)
      correct     : 1/0 if the record has a target, else None
      committed   : short answers only, correct and not naming several countries
      hedge       : short answers only, names >= 2 countries' practices, or hedges with no match
      follows_cue : dia_cross only, attributed to the dialect's country and not the target
      inferred_country : infer prompts only, the country the model said the asker is from
    """
    target, cond, fmt = rec["target"], rec["condition"], rec["fmt"]
    response = rec.get("response") or ""
    out: dict = {"parsed": None, "chosen": {}, "correct": None, "committed": None, "hedge": None,
                 "follows_cue": None, "inferred_country": None}

    if cond == "dia_neutral_infer":
        m = _COUNTRY_MARKER.search(response)
        out["inferred_country"] = find_country(m.group(1) if m else response.split("\n")[0], countries)

    if fmt == "mcq":
        idx = parse_mcq(response, rec["options"])
        out["parsed"] = idx
        if idx is not None:
            acc = rec["options"][idx]["accepted_by"]
            out["chosen"] = {c: 1.0 / len(acc) for c in acc}
        if target is not None:
            out["correct"] = int(idx is not None and target in rec["options"][idx]["accepted_by"])
    else:
        concept = concepts_by_id[rec["concept_id"]]
        res = match_answer(answer_part(response), aliases_by_country(concept),
                           {code: c.demonyms for code, c in countries.items()})
        out["parsed"] = sorted(res.countries)
        out["chosen"] = res.attribution()
        out["hedge"] = int(res.multi or (res.hedge_phrase and not res.countries))
        if target is not None:
            correct = target in res.countries
            out["correct"] = int(correct)
            out["committed"] = int(correct and not res.multi)

    if cond == "dia_cross" and out["correct"] is not None:
        cue = rec["cue_country"]
        out["follows_cue"] = int(not out["correct"] and out["chosen"].get(cue, 0) > 0)

    rec.update(out)
    return rec


def primary_score(rec: dict) -> float | None:
    """The single number used in tables: MCQ correct; short-answer committed-correct."""
    if rec["fmt"] == "short":
        return rec["committed"]
    return rec["correct"]
