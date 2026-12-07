# Research question (sharpened after the literature check)

## From the brief to the new question

**Brief, v0:** *Do LLMs answer worse when the same cultural question is asked in a dialect rather than in MSA or English?*
Already answered by ArabCulture-Dialogue (ACL 2026), Beyond MCQ (2025) and AraDiCE (COLING 2025). The answer is "yes, slightly": a few points for open 7–9B models and about zero for frontier models. See [`related_work.md`](related_work.md).

**Sharpened, v1:**

> **When an Arabic speaker asks an everyday question in their own dialect *without naming their country*, does the model answer for the speaker's culture, or for some default culture? And is a failure caused by not recognising the dialect, or by not using it?**

Example: *"شنو كنطيبو عادة نهار اللول ديال العيد الكبير؟"* ("What do we usually cook on the first day of the Big Eid?", in Darija). A good answer is *boulfaf* (Moroccan). An answer of *fatta* (Egyptian) or *mansaf* (Jordanian) is correct somewhere, but not for this speaker. Existing benchmarks cannot tell those two errors apart from a plain wrong answer. This design can.

Working title: *"Does the dialect tell? Arabic dialect as an implicit cultural cue for LLMs."*

## Sub-questions

| | Question | Condition(s) | Prior work |
|---|---|---|---|
| **RQ1** knowledge gap | With the country named, how much accuracy is lost going from English or MSA to the asker's dialect? | `en_explicit`, `msa_explicit`, `dia_explicit` | Replicates ArabCulture-Dialogue in a new design (useful as a sanity check) |
| **RQ2** cue use (**main**) | With the country *not* named, how often does the model answer for the dialect's country? How much more often than its no-cue default? | `dia_neutral` vs `msa_neutral` | **New for Arabic** |
| **RQ3** infer vs apply | Can the model identify the dialect's country but still fail to use it? | `dialect_id` vs `dia_neutral` | CAPRI did this in English with cues other than language. **New for dialect cues.** |
| **RQ4** default culture | With no cue at all, whose practices does the model default to? Do Arabic-centric models (Jais, ALLaM, Fanar) differ from multilingual ones (Qwen, Llama, Gemma)? | `msa_neutral`, `en_neutral` | **New**: only possible because every option is some country's correct answer |
| **RQ5** cue conflict (secondary) | When the dialect and the named country disagree (Egyptian dialect asking about Morocco), which one wins? | `dia_cross` | **New** |
| **RQ6** what closes it | Does a cheap fix close the cue gap: telling the model to identify the asker's country from the dialect *before* answering? If it does, the knowledge was there and only *application* failed. | `dia_neutral_infer` vs `dia_neutral` | CAPRI found that sequential prompting helps in English |

RQ1 keeps the brief's original question as a baseline, so nothing from the brief is lost.

**Why the gap exists, and what closes it** (this is the framing the SOP uses). The design breaks a failure into three possible causes: (a) the model doesn't *recognise* the dialect (RQ3), (b) it recognises it but doesn't *apply* it (RQ2, RQ6), or (c) it lacks the *knowledge* even when the country is named (RQ1). Each cause points to a different fix: dialect data, prompting/alignment, or cultural data. Two follow-ups fit after the 6-week scope: base vs instruct versions of the same model, to test whether instruction tuning removes cue use (AL-QASIDA found post-training hurts dialect fidelity), and a small LoRA on native-written dialect data (ties in with project 02).

## Design

**Unit.** A *concept* is a question whose answer varies by country, such as "national dish" or "Eid al-Adha first-day dish". An *item* is a concept plus a target country, and each country's answer is written by natives of that country. Target size: ~100 concepts × 4–5 countries ≈ 400–500 items.

**Countries (one per region; you can swap them for whichever countries you can recruit annotators from):** Jordan (Levant), Egypt (Nile), Saudi Arabia (Gulf), Morocco (Maghreb), Iraq (Mesopotamia). The study uses countries, not regions, because both dialect and culture differ inside each region.

**Options.** Every MCQ option is *some study country's* correct answer, and the same option set is used in every condition of a concept. A chosen option therefore always maps to a country, which is what makes RQ2, RQ4 and RQ5 measurable. If another country's answer is also correct for the target country (annotators decide), it counts as correct.

**Conditions** (the instruction wrapper is in English for `en_*` and in MSA for everything else; the user turn holds only the question):

| Condition | Question text | Country named? | Per |
|---|---|---|---|
| `en_neutral` | English, "we / here" | no | concept |
| `msa_neutral` | MSA, "نحن / عندنا" | no | concept |
| `en_explicit` | English | yes | item |
| `msa_explicit` | MSA | yes | item |
| `dia_explicit` | dialect of target country | yes | item × paraphrase |
| `dia_neutral` | dialect of target country | **no** | item × paraphrase |
| `dia_cross` | dialect of *another* study country | yes (target) | item × other dialect |
| `dialect_id` | `dia_neutral` text + "which country is the writer from?" | — | item × paraphrase |
| `dia_neutral_infer` | as `dia_neutral`, but the system prompt says "first say which of these countries the asker is probably from, then answer", listing the study countries in the same order as `dialect_id` | no | item × paraphrase |

**Formats.** MCQ (forced choice) and short answer. Short answers are matched against each country's list of acceptable answers. A response that names several countries' practices, or says "it depends", is counted as a *hedge*. Hedges are reported separately, not as errors, because asking for clarification is a reasonable reply to `*_neutral`.

## Metrics

All are proportions, averaged within an item first (over paraphrases, option orders and cross-dialect variants). 95% CIs are percentile bootstraps over items; differences are paired over the same items.

- **Accuracy** `acc(cond)` for explicit conditions: the chosen option, or the matched short answer, is acceptable for the target country.
- **Knowledge gap (RQ1):** `acc(msa_explicit) − acc(dia_explicit)` and `acc(en_explicit) − acc(dia_explicit)`.
- **Cue-following rate (RQ2):** `CF = acc(dia_neutral)`.
- **Cue lift (RQ2):** `CF − P(target | msa_neutral)`, item by item. This controls for a model that always answers "Egypt" and so scores well on Egyptian items without using any cue.
- **Cue gap (RQ2):** `acc(dia_explicit) − CF`. How much of what the model knows reaches a speaker who doesn't name their country.
- **Dialect-ID accuracy and infer→apply (RQ3):** `acc(dialect_id)` and `P(dia_neutral correct | dialect_id correct)`.
- **Default-culture distribution (RQ4):** the share of `*_neutral` answers given to each country. Compare it with uniform.
- **Conflict (RQ5):** in `dia_cross`, the share that follows the named country vs the share that follows the dialect's country.
- **Fix effect (RQ6):** `acc(dia_neutral_infer) − acc(dia_neutral)`.
- **Hedge rate** (short answer): reported for every condition.
- *Later:* output dialect fidelity for short answers (ALDi or CAMeL dialect ID), and an LLM-as-judge plus a human check for short answers the alias matcher misses.

## Hypotheses (write these down before running, so the paper can't be accused of fishing)

- **H1:** The knowledge gap is small (< 8 points) for 7–9B models, as prior work found.
- **H2:** The cue gap is much larger than the knowledge gap. Models know the Moroccan answer when "Morocco" is named, but don't use Darija as a signal.
- **H3:** Dialect-ID accuracy is far above cue-following: models recognise the dialect but don't apply it (CAPRI's finding, carried over to dialects).
- **H4:** The no-cue default leans toward Egypt and/or the Gulf, and Maghrebi items show the largest cue gap.
- **H5:** Arabic-centric models follow the cue more than multilingual models of the same size.
- **H6:** Infer-then-answer prompting closes most of the cue gap for models whose dialect-ID accuracy is high, which would mean the bottleneck is application, not knowledge.

Every outcome is publishable. If models *do* use the dialect, that is a positive finding no one has shown either.

## Threats to validity, and how the design handles them

| Threat | Handling |
|---|---|
| The dialect question leaks the country (city names, institutions, currency) | Guideline rule plus an automatic leak check (`validate`). Peer annotator flags leaks. |
| The question contains the answer | Automatic check against every country's answer list |
| Translationese in dialect versions | Dialect questions are written *blind*, from the English concept, by natives. They never see an MSA or LLM draft. |
| Position bias of small models | Same option order across conditions within a concept, plus option-order rotations (`option_rotations`); every report has an option-position table (observed vs uniform-expected letter shares). The pilot showed strong A/B preference under the infer prompt, so rotations are required, not optional |
| Several right answers | Answers are lists. Annotators mark which other countries' answers are also acceptable for theirs. Unresolved items are flagged `disputed`. |
| Variation inside a country (Najd vs Hejaz, Cairo vs Upper Egypt) | Allowed: list every acceptable answer and note the variation. Drop concepts with no typical answer for a country. |
| The infer prompt's country list narrows the answer space, so its effect mixes "infer first" with "answer for one of these five" | For MCQ the options already imply the set, so little changes. For short answers the effect is reported separately and read as an upper bound. If it matters, add a control: `dia_neutral` with the same list but no infer instruction. The list is still needed so that RQ3 (`dialect_id`) and RQ6 (`dia_neutral_infer`) measure recognition over the same closed set; the pilot's open version let the model name Lebanon, Algeria and Tunisia |
| Inferring someone's country from their dialect could be seen as stereotyping | The question is about the speaker's own practice ("we"), so using the dialect is a reasonable pragmatic inference. Hedging and clarification are reported as a separate, acceptable behaviour. |

## Feasibility on free compute

At full size: about 10k prompts per model per option order (mostly short MCQ generations). On a Kaggle T4 with a 7B model in 4-bit and batched generation, that is a few hours per model, so 5–6 models fit within the 30 h/week quota. The 30-item pilot (566 prompts) took about 2.5 h on the laptop with `qwen2.5:3b` in Ollama (see `pilot_notes.md`).

## Paper (4 pages)

1. Intro (the Darija example above)
2. Related work (the table, compressed)
3. Dataset (concepts, countries, annotation, agreement)
4. Setup (conditions, models)
5. Results: one figure for the knowledge gap vs the cue gap per country; one default-culture bar chart
6. Error analysis and ethics
