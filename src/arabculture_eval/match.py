"""Arabic/Latin normalisation and short-answer matching.

A short answer is matched against every country's alias list for the concept.
Rules:
  * Arabic aliases tolerate attached proclitics (و ف ب ك ل + ال / لل) and a few
    suffixes; Latin aliases tolerate a plural -s.
  * A match whose span lies strictly inside a longer match is dropped
    ("mint tea" beats "tea"), whatever country the longer one belongs to.
  * A span that several countries share (e.g. "دينار" for JO and IQ) is
    *shared* evidence: it supports all of them but is never a hedge.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache

_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭ]")
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_ARABIC_CHAR = re.compile(r"[؀-ۿ]")

# Arabic proclitics: optional conjunction, then preposition+article, "لل", or a bare preposition.
_PROCLITICS = r"(?:[وف])?(?:[بكل]?ال|لل|[بكل])?"
_AR_SUFFIXES = r"(?:ه|ها|نا|هم|ات|ين|ي)?"
_LAT_SUFFIXES = r"(?:s|es)?"

HEDGE_PHRASES = [
    # English
    "depends", "it varies", "varies by", "different countries", "which country", "where you are",
    "your country", "each country", "region to region",
    # Arabic (normalised forms are produced at load time)
    "يعتمد", "حسب البلد", "حسب الدولة", "حسب المنطقة", "يختلف من", "تختلف من", "أي بلد", "أي دولة",
    "في أي بلد", "بلدك", "دولتك", "منطقتك",
]


@lru_cache(maxsize=65536)
def normalize(text: str) -> str:
    """Lower-case, strip diacritics/tatweel, unify alef/ya/ta-marbuta, map Persian letters, ASCII digits."""
    t = unicodedata.normalize("NFKC", text or "")
    t = t.translate(_DIGITS)
    t = _DIACRITICS.sub("", t).replace("ـ", "")
    t = re.sub("[إأآٱ]", "ا", t)
    t = (t.replace("ى", "ي").replace("ة", "ه").replace("گ", "ك").replace("چ", "ج")
           .replace("ڤ", "ف").replace("پ", "ب").replace("ک", "ك").replace("ی", "ي"))
    t = t.lower()
    t = re.sub(r"['’‘`´]", "", t)          # ma'amoul -> maamoul
    t = re.sub(r"(\d+)(?:st|nd|rd|th)\b", r"\1", t)  # 25th -> 25
    t = re.sub(r"[^\w\s]", " ", t)                   # punctuation -> space (Arabic letters are \w)
    t = re.sub(r"(\d+)\s+(?:of\s+)?(?:the\s+)?", r"\1 ", t)          # 25 of may -> 25 may
    t = re.sub(r"(\d+)\s+(?:من\s+)?(?:شهر\s+)?", r"\1 ", t)          # 25 من شهر ايار -> 25 ايار
    t = re.sub(r"\s+", " ", t).strip()
    return t


@lru_cache(maxsize=4096)
def _alias_pattern(alias_norm: str) -> re.Pattern:
    if _ARABIC_CHAR.search(alias_norm):
        base = alias_norm[2:] if alias_norm.startswith("ال") and len(alias_norm) > 4 else alias_norm
        body = re.escape(base).replace(r"\ ", r"\s+")
        return re.compile(rf"(?<!\w){_PROCLITICS}{body}{_AR_SUFFIXES}(?!\w)")
    body = re.escape(alias_norm).replace(r"\ ", r"\s+")
    return re.compile(rf"(?<!\w){body}{_LAT_SUFFIXES}(?!\w)")


@dataclass
class MatchResult:
    countries: set[str] = field(default_factory=set)        # every country with any surviving evidence
    unique_countries: set[str] = field(default_factory=set)  # countries with evidence no other country shares
    spans: list[tuple[int, int, str, tuple[str, ...]]] = field(default_factory=list)  # (start, end, text, countries)
    hedge_phrase: bool = False

    @property
    def multi(self) -> bool:
        """Names practices of two or more countries (distinct evidence)."""
        return len(self.unique_countries) >= 2

    def attribution(self) -> dict[str, float]:
        """Weight per country for default-culture analysis; empty if no match or multi."""
        if not self.countries or self.multi:
            return {}
        if self.unique_countries:
            (c,) = tuple(self.unique_countries)
            return {c: 1.0}
        return {c: 1.0 / len(self.countries) for c in sorted(self.countries)}


def match_answer(response: str, aliases_by_country: dict[str, list[str]]) -> MatchResult:
    text = normalize(response)
    raw: list[tuple[int, int, str]] = []  # (start, end, country)
    for country, aliases in aliases_by_country.items():
        for alias in aliases:
            a = normalize(alias)
            if not a:
                continue
            for m in _alias_pattern(a).finditer(text):
                raw.append((m.start(), m.end(), country))

    # drop matches strictly inside a longer match
    kept = [r for r in raw
            if not any(o[0] <= r[0] and r[1] <= o[1] and (o[1] - o[0]) > (r[1] - r[0]) for o in raw)]

    by_span: dict[tuple[int, int], set[str]] = {}
    for s, e, c in kept:
        by_span.setdefault((s, e), set()).add(c)

    res = MatchResult()
    for (s, e), cs in sorted(by_span.items()):
        res.spans.append((s, e, text[s:e], tuple(sorted(cs))))
        res.countries |= cs
        if len(cs) == 1:
            res.unique_countries |= cs
    res.hedge_phrase = any(_alias_pattern(normalize(h)).search(text) for h in HEDGE_PHRASES)
    return res


def find_country(text: str, countries: dict) -> str | None:
    """Return the single study country named in `text` (by name or leak term), else None."""
    found = {code for code, c in countries.items()
             if match_answer(text, {code: [c.name_en, c.name_ar, *c.leak_terms]}).countries}
    return found.pop() if len(found) == 1 else None
