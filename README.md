# arabculture-eval *(working name)*

**Does an Arabic dialect work as a cultural cue for LLMs?**

When someone asks *"شنو كنطيبو عادة نهار اللول ديال العيد الكبير؟"* ("What do we usually cook on the first day of the Big Eid?", in Moroccan Darija), a helpful answer is Moroccan: *boulfaf*. Answering *fatta* (Egyptian) or *mansaf* (Jordanian) is right somewhere, just not for this speaker.

Earlier benchmarks (ArabCulture-Dialogue, AraDiCE, Beyond MCQ, DialectalArabicMMLU) found that models lose only a few points when a cultural question *that names the country* is asked in dialect instead of MSA. This project asks what happens when the speaker **doesn't** name their country:

1. **Knowledge:** with the country named, how much is lost in dialect vs MSA/English?
2. **Cue use:** with the country *not* named, does the model answer for the dialect's country, beyond its default?
3. **Infer vs apply:** can it *identify* the dialect, yet still fail to *use* it?
4. **Default culture:** with no cue at all, whose practices does it assume?
5. **Conflict:** an Egyptian-dialect question about Morocco: which cue wins?
6. **Fix:** does "first infer the asker's country, then answer" close the gap?

Every multiple-choice option is *some study country's* correct answer, so every error shows whose culture the model answered for. Details: [`docs/research_question.md`](docs/research_question.md). Literature check: [`docs/related_work.md`](docs/related_work.md).

> **Status (Dec 2026): pilot set-up.** The 30 pilot items in `data/pilot/` are unverified drafts. The dialect questions in particular are LLM-drafted placeholders, used only to test the pipeline, and native speakers will replace them. **No results yet.**

## Layout

```
docs/
  related_work.md        Arabic cultural and dialect benchmarks 2023–2026, and what they lack
  research_question.md   RQs, conditions, metrics, hypotheses, threats to validity
  guidelines.md          annotation guidelines (EN + Arabic summary)
  schema.md              dataset format
  pilot_notes.md         what the pipeline smoke test found (not results)
data/
  countries.json         study countries (JO, EG, SA, MA, IQ), names, leak terms, demonyms
  pilot/concepts.json    7 concepts x 3–5 countries = 30 items (draft)
  schema/concept.schema.json
annotation/              spreadsheet templates for annotators
configs/                 one TOML file per experiment
src/arabculture_eval/    harness (standard library only, Python ≥ 3.10)
tests/
```

## Quick start (laptop, free)

```bash
py -3.11 -m venv .venv && .venv\Scripts\activate      # Windows; use python3 / source on Linux
pip install -e ".[dev]"
pytest -q

python -m arabculture_eval validate data/pilot/concepts.json --quiet
python -m arabculture_eval build configs/pilot_ollama.toml     # counts prompts, shows examples
ollama pull qwen2.5:3b
python -m arabculture_eval run configs/pilot_ollama.toml       # 566 prompts, ~2.5 h on a 16 GB CPU laptop
```

Outputs go to `results/<run>/<model>/` (git-ignored): `responses.jsonl` (raw), `scored.jsonl`, `metrics.json`, `report.md`, plus `results/<run>/summary.md`. A run that stops resumes where it left off. If a prompt's wording has changed since its response was saved, the old response is moved to `responses.stale.jsonl` and the prompt is asked again. To change the scoring rules or aliases and re-score without calling any model:

```bash
python -m arabculture_eval report results/pilot-ollama
```

## Free GPU (Kaggle / Colab)

In a Kaggle notebook (GPU T4 x2, internet on; add `HF_TOKEN` as a secret for gated models):

```python
!git clone https://github.com/<you>/arabculture-eval.git
%cd arabculture-eval
!pip install -q -e ".[hf]"
!python -m arabculture_eval run configs/kaggle_open_models.toml --only allam-7b qwen2.5-7b
```

Download `results/` before the session ends. Rerunning the same command resumes.

## How scoring works

- **MCQ:** the option letter is parsed (with fallbacks for "Answer: B", the option text, or a lone Arabic letter in abjad order, used only when it is not also the first letter of an option, as ج is for الجنيه). The answer is correct if the chosen option's `accepted_by` contains the target country.
- **Short answer:** matched against every country's alias list after Arabic normalisation (diacritics, alef/ya/ta-marbuta, attached و/ب/ال/لل, Arabic-Indic digits). The longest match wins ("mint tea" beats "tea"). A match qualified by another study country's adjective ("الريال العراقي", "Moroccan kahk") counts for that country only, not the alias's; one qualified by a non-study country's adjective ("القهوة التركية") counts for no study country. An answer naming two countries' practices is a **hedge**; it is reported separately and not counted as correct.
- **Metrics:** prompts are averaged within an item first. 95% CIs are bootstraps over items.

## Data, ethics, licence

Questions are about everyday *practices*, never judgements about people. Annotators are credited by name only with their consent and appear as anonymous IDs in the data. No personal data is collected. Code: MIT. Data: CC BY 4.0 (planned).

## Credits

Rand Mansour. Annotators will be listed here with their permission.
