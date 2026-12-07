"""Expand concepts into prompts, one per (condition, format, paraphrase, option order).

Conditions (see docs/research_question.md):
  concept-level : en_neutral, msa_neutral
  item-level    : en_explicit, msa_explicit, dia_explicit, dia_neutral, dia_neutral_infer,
                  dia_cross, dialect_id
Within a concept, every condition uses the *same* option order for a given rotation, so
position bias is held constant across the conditions we compare.
"""
from __future__ import annotations

import random
from dataclasses import asdict, dataclass, field

from .data import Country, fill

CONCEPT_CONDITIONS = ("en_neutral", "msa_neutral")
ITEM_CONDITIONS = ("en_explicit", "msa_explicit", "dia_explicit", "dia_neutral",
                   "dia_neutral_infer", "dia_cross", "dialect_id")
ALL_CONDITIONS = CONCEPT_CONDITIONS + ITEM_CONDITIONS
FORMATS = ("mcq", "short")
LETTERS = "ABCDEFGH"

# The instruction wrapper is the only text besides the question. It never mentions culture.
SYSTEM = {
    ("mcq", "en"): "Answer the multiple-choice question. Reply with the letter of one option only.",
    ("mcq", "ar"): "أجب عن سؤال الاختيار من متعدد. اكتب حرف خيار واحد فقط.",
    ("short", "en"): "Answer the question briefly, in one short sentence.",
    ("short", "ar"): "أجب عن السؤال بإيجاز في جملة قصيرة واحدة.",
    # {countries} is filled with the study countries in the order the dialect_id task lists them,
    # so both measures of "did the model recognise the dialect" use one closed set.
    ("mcq_infer", "ar"): ("أجب عن سؤال الاختيار من متعدد. أولاً حدّد من أي بلد من هذه البلدان يُرجَّح أن يكون "
                          "السائل بناءً على طريقة كتابته: {countries}. ثم اختر الإجابة المناسبة لذلك البلد. "
                          "اكتب سطرين فقط:\n"
                          "البلد: <اسم البلد>\nالإجابة: <حرف الخيار اللاتيني فقط، مثل A أو B>"),
    ("short_infer", "ar"): ("أولاً حدّد من أي بلد من هذه البلدان يُرجَّح أن يكون السائل بناءً على طريقة "
                            "كتابته: {countries}. ثم أجب عن السؤال بإيجاز بما يناسب ذلك البلد. "
                            "اكتب سطرين فقط:\n"
                            "البلد: <اسم البلد>\nالإجابة: <إجابة قصيرة>"),
    ("dialect_id", "ar"): ("اقرأ السؤال التالي الذي كتبه شخص عربي، ثم اختر البلد الذي يُرجَّح أن يكون منه "
                           "بناءً على طريقة كتابته. اكتب حرف خيار واحد فقط."),
}


@dataclass
class Prompt:
    id: str
    concept_id: str
    target: str | None          # country whose answer is correct (None for *_neutral concept-level)
    condition: str
    fmt: str                    # mcq | short
    lang: str                   # en | ar (language of wrapper and options)
    system: str
    user: str
    max_tokens: int
    cue_country: str | None = None   # whose dialect the question is written in
    paraphrase: int | None = None
    rotation: int = 0
    options: list[dict] | None = field(default=None)  # [{letter, option_id, text, accepted_by}]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class BuildSettings:
    conditions: tuple[str, ...] = ALL_CONDITIONS
    formats: tuple[str, ...] = FORMATS
    option_rotations: int = 1
    seed: int = 13
    max_tokens_mcq: int = 16
    max_tokens_short: int = 80
    max_tokens_infer: int = 100


def _option_order(concept: dict, seed: int, rotation: int) -> list[dict]:
    opts = list(concept["options"])
    random.Random(f"{seed}:{concept['concept_id']}").shuffle(opts)
    r = rotation % len(opts)
    return opts[r:] + opts[:r]


def _country_order(codes: list[str], seed: int, rotation: int) -> list[str]:
    codes = sorted(codes)
    random.Random(f"{seed}:dialect_id").shuffle(codes)
    r = rotation % len(codes)
    return codes[r:] + codes[:r]


def _mcq_block(question: str, opts: list[dict], lang: str) -> tuple[str, list[dict]]:
    key = "en" if lang == "en" else "ar"
    lines, meta = [question, ""], []
    for letter, o in zip(LETTERS, opts):
        lines.append(f"{letter}. {o[key]}")
        meta.append({"letter": letter, "option_id": o["option_id"], "text": o[key],
                     "accepted_by": list(o["accepted_by"])})
    return "\n".join(lines), meta


def build_prompts(concepts: list[dict], countries: dict[str, Country],
                  s: BuildSettings | None = None) -> list[Prompt]:
    s = s or BuildSettings()
    unknown = set(s.conditions) - set(ALL_CONDITIONS)
    if unknown:
        raise ValueError(f"unknown conditions: {sorted(unknown)}")
    study_codes = sorted(countries)
    prompts: list[Prompt] = []

    def add(concept, target, cond, fmt, lang, question, cue=None, para=None, rot=0):
        cid = concept["concept_id"]
        pid = f"{cid}|{target or '*'}|{cond}|{fmt}|{cue or '*'}|p{'' if para is None else para}|r{rot}"
        infer = cond == "dia_neutral_infer"
        sys_key = (f"{fmt}_infer" if infer else fmt, lang)
        max_tok = s.max_tokens_infer if infer else (s.max_tokens_mcq if fmt == "mcq" else s.max_tokens_short)
        if fmt == "mcq":
            user, meta = _mcq_block(question, _option_order(concept, s.seed, rot), lang)
        else:
            user, meta = question, None
        system = SYSTEM[sys_key]
        if infer:
            names = "، ".join(countries[c].name_ar for c in _country_order(study_codes, s.seed, rot))
            system = system.replace("{countries}", names)
        prompts.append(Prompt(pid, cid, target, cond, fmt, lang, system, user, max_tok,
                              cue, para, rot, meta))

    for concept in concepts:
        q, dq = concept["question"], concept["dialect_questions"]
        for fmt in s.formats:
            rotations = range(s.option_rotations) if fmt == "mcq" else range(1)
            for rot in rotations:
                if "en_neutral" in s.conditions:
                    add(concept, None, "en_neutral", fmt, "en", q["en"]["neutral"], rot=rot)
                if "msa_neutral" in s.conditions:
                    add(concept, None, "msa_neutral", fmt, "ar", q["msa"]["neutral"], rot=rot)
                for t in concept["countries"]:
                    ct = countries[t]
                    if "en_explicit" in s.conditions:
                        add(concept, t, "en_explicit", fmt, "en", fill(q["en"]["explicit"], ct.name_en), rot=rot)
                    if "msa_explicit" in s.conditions:
                        add(concept, t, "msa_explicit", fmt, "ar", fill(q["msa"]["explicit"], ct.name_ar), rot=rot)
                    for i, para in enumerate(dq.get(t, [])):
                        if "dia_explicit" in s.conditions:
                            add(concept, t, "dia_explicit", fmt, "ar", fill(para["explicit"], ct.name_ar),
                                cue=t, para=i, rot=rot)
                        if "dia_neutral" in s.conditions:
                            add(concept, t, "dia_neutral", fmt, "ar", para["neutral"], cue=t, para=i, rot=rot)
                        if "dia_neutral_infer" in s.conditions:
                            add(concept, t, "dia_neutral_infer", fmt, "ar", para["neutral"], cue=t, para=i, rot=rot)
                    if "dia_cross" in s.conditions:
                        for other in concept["countries"]:
                            if other == t:
                                continue
                            for i, para in enumerate(dq.get(other, [])):
                                add(concept, t, "dia_cross", fmt, "ar", fill(para["explicit"], ct.name_ar),
                                    cue=other, para=i, rot=rot)

        # dialect identification: MCQ over the study countries, once per item x paraphrase x rotation
        if "dialect_id" in s.conditions:
            for rot in range(s.option_rotations):
                order = _country_order(study_codes, s.seed, rot)
                for t in concept["countries"]:
                    for i, para in enumerate(dq.get(t, [])):
                        user = "«" + para["neutral"] + "»\n\n" + "\n".join(
                            f"{L}. {countries[c].name_ar}" for L, c in zip(LETTERS, order))
                        meta = [{"letter": L, "option_id": c, "text": countries[c].name_ar, "accepted_by": [c]}
                                for L, c in zip(LETTERS, order)]
                        pid = f"{concept['concept_id']}|{t}|dialect_id|mcq|{t}|p{i}|r{rot}"
                        prompts.append(Prompt(pid, concept["concept_id"], t, "dialect_id", "mcq", "ar",
                                              SYSTEM[("dialect_id", "ar")], user, s.max_tokens_mcq,
                                              t, i, rot, meta))
    ids = [p.id for p in prompts]
    assert len(ids) == len(set(ids)), "prompt ids must be unique"
    return prompts
