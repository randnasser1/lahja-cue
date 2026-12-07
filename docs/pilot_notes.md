# Pilot smoke test: what it found

**Run:** 7 Dec 2026. `qwen2.5:3b` (4-bit, Ollama) on a 16 GB CPU laptop, with `configs/pilot_ollama.toml`. 566 prompts over the 30 draft items in `data/pilot/` in 142 minutes (about 15 s per prompt).

**These are not results.** The run used one small model, LLM-drafted dialect questions and unverified answers, with no native-speaker data. Its scores are not evidence for any hypothesis and are not reported anywhere (`results/` is git-ignored). The run had two purposes: to check that every stage of the pipeline works on real model output, and to find item-design problems before annotators start.

## Pipeline problems found and fixed

| # | Problem | Effect | Fix |
|---|---|---|---|
| 1 | The infer-then-answer MCQ template asked for `<حرف واحد>` ("one letter"), but the options use Latin letters. The model often answered with the Arabic first letter of its option (ك for الكنافة). | Half of the infer-MCQ answers could not be parsed. | The template now asks for the Latin option letter. After regenerating the 30 prompts, 1 of 30 failed to parse, and that one was a real non-answer ("لا يوجد"). |
| 2 | A lone Arabic letter was read in abjad order (أ ب ج = A B C). The model's "ج" meant الجنيه but was scored as option C. | A silent mis-score, which is worse than a parse failure. | Abjad reading is used only when the letter is not also the first letter of an option. Otherwise the answer is unparsed. |
| 3 | A short answer such as "جنيه" did not match the option "الجنيه المصري". | Avoidable parse failures. | A response of up to three words that names part of exactly one option selects that option. |
| 4 | When a model wrote two country/answer pairs, the answer came from the last pair and the country from the first. | The two halves of one response were scored against each other. | Both now come from the first pair. |
| 5 | `ال_tagine_` was not matched, because `_` is a regex word character. | A correct answer was scored as wrong. | Normalisation turns `_` into a space. |
| 6 | "الريال العراقي" counted as Saudi Arabia's riyal, and "الكعك المغربي" as Egypt's kahk. | Inflated "follows country X" counts in the cross-dialect conflict and default-culture metrics. | A match qualified by another study country's demonym counts only for that country (`demonyms` in `data/countries.json`). One qualified by a non-study demonym ("الريال الإسباني", "الكعك البحريني", both seen in a later re-score) counts for no study country (`OTHER_DEMONYMS` in `match.py`). Language names are not qualifiers ("كعب الغزال بالفرنسية"). |
| 7 | Resume reused saved responses by prompt id, even after the prompt's wording changed. | Responses to an old and a new prompt could be mixed silently. | Responses whose saved prompt text differs are moved to `responses.stale.jsonl` and asked again. |
| 8 | The default-culture (RQ4) table lumped hedges together with answers outside the study set. | "It varies by country" and "biryani" could not be told apart. | The table now has a separate hedged column. |
| 9 | The README estimated about 30 minutes for the pilot on CPU. | Real runtime was about 2.5 hours. | Estimate corrected. The laptop is for pilots; full runs go to Kaggle. |
| 10 | Position bias was not visible anywhere. | Under the infer prompt, the model picked A or B 86% of the time and never D or E. Because the pilot uses one option order per concept, letter and content are confounded. | The report now has an option-position table: observed letter shares against those expected from a uniform pick over each prompt's options. The full config rotates options 3 times (`option_rotations = 3`). |

Fix 1 alone moved the pilot's infer-prompt effect on cue-following from −20 points to +7. A wording slip in one instruction produced a swing as large as any effect this study hopes to measure. So every prompt wrapper must be piloted on each model family before the full run, with the parse-failure and position tables checked first.

## Item-design problems, and the provisional fixes

These fixes are draft decisions recorded in each answer's `note`. Native-speaker annotators confirm or overturn them in the T3 cross-check.

- **P06, welcome drink.** Morocco's answer (mint tea) contains Iraq's (tea), so a bare "tea" or "الشاي" for Morocco was credited to Iraq. The contrast is one of specificity, not of culture. *Fix:* plain "tea"/"شاي" is now listed for both countries. It is shared evidence: correct for either, but never counted as following one country's cue. "Mint tea", "atay", "chai" and "istikan" still tell the two apart.
- **P04, Eid sweets.** The model answered كعك for Jordan, and many Jordanian families do bake كعك العيد. *Fix:* كعك/كحك is accepted for Jordan as shared JO/EG evidence, and the kahk option is `accepted_by: [EG, JO]`, the same pattern as قطايف in P05. Ma'amoul remains Jordan's distinctive answer.
- **P03, Iraq's national day.** The model answered 14 July, which was the national day until the 2020 change to 3 October. *Fix:* 14 July is accepted as well, as Morocco's two dates are. A once-correct answer is out of date, not an answer for another country. The same rule applies wherever a practice has changed.

## Design questions the pilot raised

- **The two dialect-identification measures did not match.** `dialect_id` is a closed choice over the five study countries, but the infer prompt was open, and the model often named countries outside the study set (Lebanon, Algeria, Tunisia, once "undefined"). *Fix:* the infer prompt now lists the study countries in the same order as `dialect_id`. The cost is that for short answers the list also narrows the answer space. `research_question.md` records this as a threat to validity, with the control to add if it matters.
- **The short-answer default-culture analysis will be thin.** With no country and no dialect, short answers were mostly outside the study set or hedged. MCQ will carry RQ4; short answers are reported as a secondary measure.
- **Language fidelity.** Arabic answers sometimes switched into Chinese or English mid-sentence. The matcher handles mixed scripts, but a "stayed in Arabic" rate is cheap to add and is worth reporting.
