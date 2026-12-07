"""One config file -> every model -> responses, scores, metrics, reports.

Responses are appended to results/<run>/<model>/responses.jsonl as they arrive, so
a run that dies (Kaggle session limit, laptop sleep) resumes where it stopped.
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 (some Kaggle images)
    import tomli as tomllib  # type: ignore

from .backends import make_backend
from .build import ALL_CONDITIONS, FORMATS, BuildSettings, build_prompts
from .data import load_concepts, load_countries, validate
from .metrics import compute
from .report import render_model, render_summary
from .score import score_record


@dataclass
class Config:
    run_name: str
    data: Path
    countries: Path
    output_dir: Path
    build: BuildSettings
    temperature: float = 0.0
    seed: int = 0
    caveat: str | None = None
    models: list[dict] = field(default_factory=list)


def _resolve(p: str, config_path: Path) -> Path:
    cand = Path(p)
    if cand.is_absolute() or cand.exists():
        return cand.resolve()
    alt = (config_path.resolve().parent.parent / p)  # configs/x.toml -> repo root
    return alt.resolve() if alt.exists() else cand.resolve()


def load_config(path: str | Path) -> Config:
    path = Path(path)
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    b, g = raw.get("build", {}), raw.get("generation", {})
    settings = BuildSettings(
        conditions=tuple(b.get("conditions", ALL_CONDITIONS)),
        formats=tuple(b.get("formats", FORMATS)),
        option_rotations=int(b.get("option_rotations", 1)),
        seed=int(b.get("seed", 13)),
        max_tokens_mcq=int(g.get("max_tokens_mcq", 16)),
        max_tokens_short=int(g.get("max_tokens_short", 80)),
        max_tokens_infer=int(g.get("max_tokens_infer", 100)),
    )
    models = raw.get("models", [])
    names = [m.get("name") for m in models]
    if None in names or len(set(names)) != len(names):
        raise ValueError("every [[models]] entry needs a unique `name`")
    return Config(
        run_name=raw["run_name"],
        data=_resolve(raw["data"], path),
        countries=_resolve(raw.get("countries", "data/countries.json"), path),
        output_dir=_resolve(raw.get("output_dir", "results"), path),
        build=settings,
        temperature=float(g.get("temperature", 0.0)),
        seed=int(g.get("seed", 0)),
        caveat=raw.get("caveat"),
        models=models,
    )


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def describe(prompts) -> str:
    c = Counter((p.condition, p.fmt) for p in prompts)
    lines = [f"{len(prompts)} prompts"] + [f"  {cond:<18} {fmt:<5} {n}" for (cond, fmt), n in sorted(c.items())]
    return "\n".join(lines)


def _drop_stale(model_dir: Path, current: dict) -> set[str]:
    """Return the ids already answered with the *current* prompt text.

    A saved response whose prompt id still exists but whose system/user text or token
    limit has changed (e.g. a reworded instruction) is moved to responses.stale.jsonl,
    so it is regenerated instead of being silently mixed with new-prompt responses.
    Responses for ids outside `current` (e.g. a --max-prompts subset) are left alone.
    """
    resp_path = model_dir / "responses.jsonl"
    saved = _read_jsonl(resp_path)

    def stale(r: dict) -> bool:
        p = current.get(r["id"])
        return p is not None and (r.get("system"), r.get("user"), r.get("max_tokens")) != (p.system, p.user, p.max_tokens)

    old = [r for r in saved if stale(r)]
    if old:
        with (model_dir / "responses.stale.jsonl").open("a", encoding="utf-8") as f:
            for r in old:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        keep = [r for r in saved if not stale(r)]
        with resp_path.open("w", encoding="utf-8") as f:
            for r in keep:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"  {len(old)} saved responses used an older prompt text: moved to responses.stale.jsonl")
        saved = keep
    return {r["id"] for r in saved}


def score_and_report(model_dir: Path, concepts: list[dict], countries, caveat: str | None) -> dict:
    by_id = {c["concept_id"]: c for c in concepts}
    recs = [score_record(r, by_id, countries) for r in _read_jsonl(model_dir / "responses.jsonl")]
    with (model_dir / "scored.jsonl").open("w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    metrics = compute(recs)
    (model_dir / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    (model_dir / "report.md").write_text(render_model(metrics, model_dir.name, caveat), encoding="utf-8")
    return metrics


def run(config_path: str | Path, max_prompts: int | None = None, dry_run: bool = False,
        only: list[str] | None = None) -> Path:
    cfg = load_config(config_path)
    concepts, countries = load_concepts(cfg.data), load_countries(cfg.countries)
    errors, warnings = validate(concepts, countries)
    if errors:
        print("Data has errors; fix them first:\n  " + "\n  ".join(errors), file=sys.stderr)
        raise SystemExit(1)
    if warnings:
        print(f"[data] {len(warnings)} warnings (see `python -m arabculture_eval validate {cfg.data}`)")
    prompts = build_prompts(concepts, countries, cfg.build)
    if max_prompts:
        prompts = prompts[:max_prompts]
    print(describe(prompts))
    if dry_run:
        for p in prompts[:3]:
            print("-" * 60, f"\n[{p.id}]\nSYSTEM: {p.system}\nUSER:\n{p.user}")
        return cfg.output_dir / cfg.run_name

    run_dir = cfg.output_dir / cfg.run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "config.toml").write_text(Path(config_path).read_text(encoding="utf-8"), encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({
        "data": str(cfg.data), "countries": str(cfg.countries), "caveat": cfg.caveat,
        "build": cfg.build.__dict__, "temperature": cfg.temperature}, ensure_ascii=False, indent=2, default=list),
        encoding="utf-8")

    for spec in cfg.models:
        if only and spec["name"] not in only:
            continue
        mdir = run_dir / spec["name"]
        mdir.mkdir(exist_ok=True)
        resp_path = mdir / "responses.jsonl"
        done = _drop_stale(mdir, {p.id: p for p in prompts})
        todo = sorted((p for p in prompts if p.id not in done), key=lambda p: (p.max_tokens, len(p.user)))
        print(f"\n== {spec['name']}: {len(done)} done, {len(todo)} to go")
        if todo:
            backend = make_backend(spec, temperature=cfg.temperature, seed=cfg.seed)
            t0, n_done = time.time(), 0
            with resp_path.open("a", encoding="utf-8") as f:
                for i in range(0, len(todo), backend.batch_size):
                    batch = todo[i:i + backend.batch_size]
                    tb = time.time()
                    outs = backend.generate([(p.system, p.user, p.max_tokens) for p in batch])
                    dt = (time.time() - tb) / len(batch)
                    for p, out in zip(batch, outs):
                        rec = p.to_dict()
                        rec.update(model=spec["name"], response=out, seconds=round(dt, 3))
                        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    f.flush()
                    n_done += len(batch)
                    if n_done % 25 < len(batch) or n_done == len(todo):
                        el = time.time() - t0
                        eta = el / n_done * (len(todo) - n_done)
                        print(f"  {n_done}/{len(todo)}  {el / 60:.1f} min elapsed, ~{eta / 60:.1f} min left", flush=True)
        score_and_report(mdir, concepts, countries, cfg.caveat)
        print(f"  report: {mdir / 'report.md'}")

    (run_dir / "summary.md").write_text(render_summary(run_dir, cfg.caveat), encoding="utf-8")
    print(f"\nsummary: {run_dir / 'summary.md'}")
    return run_dir


def report(run_dir: str | Path, data: str | None = None, countries: str | None = None) -> None:
    """Re-score saved responses (e.g. after changing aliases or scoring rules) without re-running models."""
    run_dir = Path(run_dir)
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    data_p = Path(data or meta["data"])
    countries_p = Path(countries or meta["countries"])
    concepts, ctry = load_concepts(data_p), load_countries(countries_p)
    for mdir in sorted(p for p in run_dir.iterdir() if (p / "responses.jsonl").exists()):
        score_and_report(mdir, concepts, ctry, meta.get("caveat"))
        print(f"report: {mdir / 'report.md'}")
    (run_dir / "summary.md").write_text(render_summary(run_dir, meta.get("caveat")), encoding="utf-8")
    print(f"summary: {run_dir / 'summary.md'}")
