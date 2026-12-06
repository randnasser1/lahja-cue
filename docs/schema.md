# Data schema

The source of truth is a JSON list of **concepts** (for example [`data/pilot/concepts.json`](../data/pilot/concepts.json)). The formal schema is [`data/schema/concept.schema.json`](../data/schema/concept.schema.json). `python -m arabculture_eval validate <file>` checks the structure plus the rules that JSON Schema can't express (leaks, answer-in-question, option consistency).

## Concepts and items

- A **concept** is one question whose answer differs between countries, such as "dish cooked on the first day of Eid al-Adha".
- An **item** is a *(concept, target country)* pair, with ID `P07-MA`. Items are what get counted (the pilot has 30) and what annotators own: the Moroccan annotators own `P07-MA`.
- **Prompts** are generated from items by the harness: one per condition × format × paraphrase × option order. They are never stored in the dataset.

## Fields

| Field | Meaning |
|---|---|
| `concept_id` | `P01` for the pilot, `C001` for the main set |
| `domain` | `food`, `holidays`, `weddings_family`, `hospitality_etiquette`, `daily_life`, `expressions_proverbs`, `other` |
| `topic_en` | Short English label |
| `countries` | The countries this concept has answers for (≥ 2; ideally all 5). A country is left out when it has no typical answer. |
| `status` | `draft_unverified` → `annotated` → `verified` (or `dropped`) |
| `question.en` / `question.msa` | `{neutral, explicit}`. Neutral asks about *we / here*; explicit contains `{country}` |
| `dialect_questions.<CC>` | A list of `{neutral, explicit, source, author, naturalness, leak_flag}`, one per annotator paraphrase. `source` is `native_written` for the real dataset; `llm_draft` marks the pilot placeholders |
| `answers.<CC>` | `{aliases, note, disputed, annotators, agreement}`. `aliases` lists every accepted surface form, used to match short answers |
| `options` | One per country, `{option_id, en, ar, accepted_by}`. `accepted_by` lists every country for which that option is correct; this comes from the annotators' cross-check |

## Rules `validate` enforces

1. `explicit` texts contain `{country}`. `neutral` texts do not.
2. Every country in `countries` has an `answers` entry, at least one dialect question, and exactly one option with `option_id` = that country. Each option's `accepted_by` includes its own `option_id`.
3. **Answer leak (error):** no question text contains an alias of any country's answer for that concept.
4. **Country leak (warning):** no `neutral` text contains a country name, demonym or major city (from `data/countries.json` `leak_terms`). This is a warning, not an error, because of false positives such as المغرب meaning the sunset prayer.
5. Option texts within a concept are distinct.

## Release format (later, for Hugging Face)

`export` will flatten concepts into one row per item: `item_id, concept_id, country, domain, q_en_neutral, q_en_explicit, q_msa_neutral, q_msa_explicit, q_dia_neutral[], q_dia_explicit[], answers[], options[], correct_option_ids[], disputed`. Not built yet: it's week-6 work.
