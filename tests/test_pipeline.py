"""End to end with the dummy backend: config -> prompts -> responses -> scores -> metrics -> reports."""
import json
from pathlib import Path

from arabculture_eval.runner import report, run

ROOT = Path(__file__).resolve().parents[1]


def test_end_to_end(tmp_path):
    cfg = tmp_path / "cfg.toml"
    cfg.write_text(f"""
run_name = "t"
data = "{(ROOT / 'data/pilot/concepts.json').as_posix()}"
countries = "{(ROOT / 'data/countries.json').as_posix()}"
output_dir = "{tmp_path.as_posix()}"
caveat = "test"
[build]
option_rotations = 2
[[models]]
name = "dummy-a"
backend = "dummy"
[[models]]
name = "dummy-b"
backend = "dummy"
""", encoding="utf-8")
    run_dir = run(cfg)
    for name in ("dummy-a", "dummy-b"):
        m = json.loads((run_dir / name / "metrics.json").read_text(encoding="utf-8"))
        conds = {(r["condition"], r["fmt"]) for r in m["conditions"]}
        assert ("dia_neutral", "mcq") in conds and ("dialect_id", "mcq") in conds
        d = m["derived"]["mcq"]
        for key in ("knowledge_gap_msa_minus_dia", "cue_following", "cue_lift_vs_msa_default",
                    "cross_follows_named_country", "infer_prompt_effect", "apply_given_dialect_identified"):
            assert key in d, key
        # dummy MCQ answers are random letters: accuracy should sit near chance, never outside [0, 1]
        assert 0 <= d["cue_following"]["value"] <= 1
        pos = {r["condition"]: r for r in m["position"]}
        assert abs(sum(pos["dia_neutral"]["expected"].values()) - 1) < 1e-9
        assert (run_dir / name / "report.md").read_text(encoding="utf-8").startswith("# Results")
    assert "dummy-a" in (run_dir / "summary.md").read_text(encoding="utf-8")

    # resume: a second run generates nothing new
    n_before = len((run_dir / "dummy-a" / "responses.jsonl").read_text(encoding="utf-8").splitlines())
    run(cfg)
    assert len((run_dir / "dummy-a" / "responses.jsonl").read_text(encoding="utf-8").splitlines()) == n_before

    report(run_dir)  # re-scoring from saved responses works

    # a saved response whose prompt text has since changed is regenerated, not reused
    resp = run_dir / "dummy-a" / "responses.jsonl"
    lines = resp.read_text(encoding="utf-8").splitlines()
    first = json.loads(lines[0])
    first["system"] = "an older instruction"
    resp.write_text("\n".join([json.dumps(first, ensure_ascii=False)] + lines[1:]) + "\n", encoding="utf-8")
    run(cfg)
    recs = [json.loads(x) for x in resp.read_text(encoding="utf-8").splitlines()]
    assert len(recs) == n_before
    assert sum(r["id"] == first["id"] for r in recs) == 1
    assert all(r["system"] != "an older instruction" for r in recs)
    stale = (run_dir / "dummy-a" / "responses.stale.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(stale) == 1 and json.loads(stale[0])["id"] == first["id"]
