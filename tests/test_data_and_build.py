import json
from pathlib import Path

import pytest

from arabculture_eval.build import BuildSettings, build_prompts
from arabculture_eval.data import load_concepts, load_countries, n_items, validate

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "data" / "pilot" / "concepts.json"
COUNTRIES = ROOT / "data" / "countries.json"


@pytest.fixture(scope="module")
def pilot():
    return load_concepts(PILOT), load_countries(COUNTRIES)


def test_pilot_is_valid_and_has_30_items(pilot):
    concepts, countries = pilot
    errors, _ = validate(concepts, countries)
    assert errors == []
    assert n_items(concepts) == 30


def test_validator_catches_leaks(pilot):
    concepts, countries = pilot
    bad = json.loads(json.dumps(concepts[0]))
    bad["dialect_questions"]["JO"][0]["neutral"] = "شو هي الأكلة الوطنية تبعتنا، المنسف؟"
    bad["question"]["msa"]["neutral"] = "ما طبقنا الوطني في عمّان؟"
    bad["question"]["en"]["explicit"] = "What is the national dish?"
    errors, warnings = validate([bad], countries)
    assert any("answer leak" in e for e in errors)
    assert any("lacks {country}" in e for e in errors)
    assert any("country leak" in w and "عمّان" in w for w in warnings)


def test_pilot_matches_json_schema(pilot):
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads((ROOT / "data" / "schema" / "concept.schema.json").read_text(encoding="utf-8"))
    for c in pilot[0]:
        jsonschema.validate(c, schema)


def test_prompts(pilot):
    concepts, countries = pilot
    prompts = build_prompts(concepts, countries, BuildSettings(option_rotations=2))
    by_id = {p.id: p for p in prompts}
    assert len(by_id) == len(prompts)

    # explicit prompts name the target country; neutral dialect prompts never do
    for p in prompts:
        if p.condition in ("en_explicit",):
            assert countries[p.target].name_en in p.user
        if p.condition in ("msa_explicit", "dia_explicit", "dia_cross"):
            assert countries[p.target].name_ar in p.user
        assert "{country}" not in p.user

    # cross-dialect prompts: dialect of another country, named target
    cross = [p for p in prompts if p.condition == "dia_cross"]
    assert cross and all(p.cue_country != p.target for p in cross)

    # same option order across conditions for a given concept and rotation
    orders = {}
    for p in prompts:
        if p.fmt == "mcq" and p.condition != "dialect_id":
            key = (p.concept_id, p.rotation)
            orders.setdefault(key, [o["option_id"] for o in p.options])
            assert orders[key] == [o["option_id"] for o in p.options], p.id
    # rotations really change the order
    assert orders[("P01", 0)] != orders[("P01", 1)]


def test_infer_prompts_use_the_dialect_id_country_list(pilot):
    concepts, countries = pilot
    prompts = build_prompts(concepts, countries, BuildSettings(option_rotations=2))
    lists = {p.rotation: [o["text"] for o in p.options] for p in prompts if p.condition == "dialect_id"}
    infer = [p for p in prompts if p.condition == "dia_neutral_infer"]
    assert infer
    for p in infer:
        assert "{countries}" not in p.system
        assert "، ".join(lists[p.rotation]) in p.system, p.id
