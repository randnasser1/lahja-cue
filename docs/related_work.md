# Related work: Arabic cultural and dialect benchmarks for LLMs (2023–2026)

Literature check done 6 Dec 2026, as step 1 of the project.

**How sure each entry is.** † means the design details were read in the paper itself (arXiv HTML) during this check. Unmarked entries come from abstracts, search results or secondary summaries. Check every number against the PDF before it goes into the paper.

## 1. Summary table

| Benchmark | Venue | What it covers | Varieties | Format | What it lacks for our question |
|---|---|---|---|---|---|
| **ArabicMMLU** (Koto et al.) | Findings ACL 2024 | 14.5k school-exam MCQs, 40 tasks, from North African, Levantine and Gulf curricula | MSA | MCQ | Academic knowledge, not everyday culture. MSA only. |
| **ACVA** (with AceGPT, Huang et al.) | NAACL 2024 | Arabic cultural and value alignment, yes/no statements (GPT-generated) | MSA | True/false | Values, not practices. No dialect. Synthetic. |
| **CIDAR** (Alyafeai et al.) | Findings ACL 2024 | 10k instruction pairs reviewed by native speakers for cultural relevance | MSA | Instruction tuning | Training data, not an evaluation. Pan-Arab, not country-level. |
| **DLAMA** (Keleg & Magdy) | Findings ACL 2023 | Fact triples, Arab vs Western, for probing | MSA | Cloze | Facts about entities, not everyday practice. Arab vs West, not variation between Arab countries. |
| **CAMeL** "Having beer after prayer?" (Naous et al.) | ACL 2024 | Western-entity bias of LMs in Arabic contexts | MSA | Generation and infilling | Arab vs West, not variation between Arab countries. |
| **Investigating cultural alignment** (AlKhamissi et al.) | ACL 2024 | Simulated survey answers for Egypt and the US; prompting in Arabic moves answers toward the Egyptian survey | MSA, English | Survey | Values and opinions, not practices. Two countries. |
| **BLEnD** (Myung et al.) † | NeurIPS 2024 D&B | 52.6k questions on everyday knowledge, 16 countries, 13 languages | Only Arab country: Algeria, "Arabic" (variety not stated) + English | Short answer (local language + English), MCQ (English only) | One Arab country, no dialect parity. **Useful methods:** ~5 annotators per question, multiple valid answers kept with vote counts, MCQ distractors taken from *other countries'* answers. |
| **CulturalBench** (Chiu et al.) | ACL 2025 | 1,696 human-written questions, 5 verifiers each, 45 regions, 17 topics | English | MCQ, true/false | English only. Few items per Arab country. Models weakest on North Africa and the Middle East. |
| **AraDiCE** (Mousi et al.) † | COLING 2025 | ArabicMMLU, PIQA, OBQA, Winogrande etc. machine-translated into Levantine and Egyptian, then post-edited (about 45k items, 32 translators, 1 per item); **AraDiCE-Culture**: 30 seed questions × 6 countries (Gulf, Egypt, Levant) | MSA, Levantine, Egyptian (+ Gulf for culture) | MCQ | Culture set is tiny, has no Maghreb, and is unclear about variety. The large sets are translated *general* knowledge. |
| **AL-QASIDA** (Robinson et al.) | arXiv 2412.04193 | Dialect fidelity, understanding, quality and diglossia in 8 country dialects | 8 dialects | Generation | Measures *whether a model speaks a dialect*, not cultural knowledge. Finds post-training can hurt dialect fidelity. |
| **Atlas-Chat / DarijaMMLU** (Shang et al.) | LoResLM 2025 | Darija versions of MMLU-style and HellaSwag-style tests | Moroccan | MCQ | One dialect. Mostly translated general knowledge. |
| **Nile-Chat** benchmarks | ArabicNLP 2025 | Egyptian understanding and generation, incl. Latin-script Arabizi | Egyptian | Mixed | One dialect. |
| **Palm** (Alwajih et al.) | ACL 2025 | Human-written instruction data, all 22 Arab countries, 20 topics | MSA + 10 dialects | Instruction / open | Mainly training/eval data for generation. Coverage uneven (Egypt and UAE strong; Iraq, Mauritania, Yemen weak). |
| **PalmX 2025** shared task | ArabicNLP 2025 | MCQ on Arab and Islamic culture, derived from Palm | MSA | MCQ | MSA only. Did **not** run again in 2026. |
| **ArabCulture** (Sadallah, Koto et al.) † | ACL 2025 | 3,482 native-written questions, 13 countries, 4 regions, 12 topics / 54 subtopics | MSA | Sentence-completion MCQ (3 options) | MSA only. Distractors are wrong in context, not answers from other countries. |
| **SaudiCulture**; **Absher** | 2025 | Saudi regional culture (5 regions); 18k MCQs on Saudi dialects (southern and eastern weakest) | Saudi varieties | MCQ | One country. |
| **Jawaher** | 2025 | 10k Arabic proverbs, explanation | MSA + dialect proverbs | Generation | Proverbs only. |
| **Beyond MCQ** (QCRI) † | arXiv 2510.24328 (2025) | PalmX general-culture items turned into parallel MCQ and open-ended questions | MSA, Egyptian, Levantine, Gulf, Maghrebi, English | MCQ + open-ended | Dialects are **GPT-4.1 translations**, checked by 1 reviewer per dialect on a 50-item sample. Prompts in English. No measure of output dialect. Arabic-centric models lose only ~2–3 points on dialects; GPT-4.1/5 lose none. |
| **DialectalArabicMMLU** (Altakrori et al.) | LREC 2026 | MMLU-style questions manually adapted into Syrian, Egyptian, Emirati, Saudi, Moroccan (+ MSA, English; ~3k per variety, counts not checked) | 5 dialects | MCQ | General knowledge, not culture. |
| **ArabCulture-Dialogue** † | ACL 2026 (arXiv 2605.00119) | 3,471 dialogues per variety, 13 countries; MSA dialogues LLM-drafted then revised, dialect versions written by native annotators (26) | MSA + 13 country dialects | 3-option MCQ (next utterance), MSA↔dialect translation, dialect-steered generation | **The closest work.** Tests MSA vs own dialect with context = none / region / region+country. Finds "the gap is not drastic": open models lose 1–8 points, GPT-5/Gemini lose 0. One correct answer per item; no other-country distractors; no English version of items; no dialect-vs-country conflict; no inter-annotator agreement reported. |
| **Some dialects are more equal than others** | ArabicNLP 2026 | Prestige bias: Cairene favoured over Sa'idi Egyptian | Egyptian varieties | Mixed | Bias between varieties *within* one country, not cultural knowledge. |
| **CAPRI** (Miao, Zhu & Shwartz) | EMNLP 2026 (arXiv 2606.17688) | Can a model *infer* a user's culture from cues in the conversation, and does it *apply* it? Models infer well but often fail to apply; no-cue defaults are not culture-neutral | **English only** | Conversation QA | The authors note that in their setup *the language itself* gives away the background. Arabic's version of this, where **the dialect, inside one language,** is the only cue, has not been tested. |

**Model papers** (Jais, Sengupta et al. 2023 and the Jais family 2024; ALLaM, Bari et al., ICLR 2025; Fanar 2025): mostly report MSA knowledge benchmarks (ArabicMMLU, EXAMS, ACVA, translated English sets). Not re-read for this check. Confirm what each reports on dialects before saying anything about it.

**Survey:** *Evaluating Arabic LLMs: a survey of benchmarks, methods and gaps* (arXiv 2510.13430) is the place to look for anything this list missed.

## 2. What is already done

1. **"Do models answer cultural questions worse in dialect than in MSA?"** has been answered three times in 2025–26 (ArabCulture-Dialogue, Beyond MCQ, AraDiCE) and once for general knowledge (DialectalArabicMMLU). The answer is yes, but the drop is small: a few points for open 7–9B models and roughly none for frontier models. **The brief's original question ("model X loses 18 points in Darija") would mostly replicate this. The 18-point gap is probably not there for good models.**
2. Country-level cultural knowledge in MSA is well covered (ArabCulture, PalmX, Palm).
3. Dialect *fidelity*, meaning whether the model writes in dialect at all, is covered by AL-QASIDA and by ArabCulture-Dialogue's generation tasks.

## 3. What is missing

1. **Every existing benchmark either names the country or puts culturally loaded content in the item.** None asks *"what do we eat on the first morning of Eid?"* in Darija and checks whether the model answers for Morocco. That is how real users ask, and it is the case CAPRI showed models handle badly in English. In Arabic, the only cue is the dialect.
2. **No benchmark uses other Arab countries' correct answers as the options.** With ArabCulture-style distractors (culturally wrong continuations), an error tells you the model is wrong but not *whose* culture it answered for. BLEnD's cross-country option design fixes this, but BLEnD has one Arab country and English-only MCQs.
3. **Recognising the dialect and applying it are never separated in Arabic.** A model may identify Darija perfectly well and still answer with Egyptian or Gulf practices. ArabCulture-Dialogue's "no context" dialect condition mixes comprehension, cue use and knowledge together.
4. **No condition where the dialect and the named country disagree** (e.g. a question in Egyptian dialect about Moroccan practice). This is the cleanest test of whether the dialect overrides what the user actually asked.
5. **Quality gaps:** dialect versions are often machine-translated (Beyond MCQ, AraDiCE's large sets). Agreement statistics are rarely reported, and items with several valid answers are rarely allowed (BLEnD is the exception).

See [`research_question.md`](research_question.md) for the sharpened question that targets 1–4.

## 4. Venues to watch

- **ArabicNLP 2027** (main-track short paper; the shared-task list for 2027 is not out yet). In 2026 there was no culture shared task: PalmX ran only in 2025.
- Workshops whose 2027 calls to check: **VarDial** (dialects and closely related varieties) and **C3NLP** (cross-cultural NLP).

## Sources

- ArabicMMLU: https://arxiv.org/abs/2402.12840
- ACVA/AceGPT, CIDAR, DLAMA, Jais, ALLaM, Fanar: not looked up during this check (cited from memory). Add links when you read them.
- BLEnD: https://arxiv.org/abs/2406.09948
- CulturalBench: https://arxiv.org/abs/2410.02677 · https://aclanthology.org/2025.acl-long.1247
- AraDiCE: https://arxiv.org/abs/2409.11404 · https://aclanthology.org/2025.coling-main.283
- AL-QASIDA: https://arxiv.org/abs/2412.04193
- Atlas-Chat: https://arxiv.org/abs/2409.17912 · Nile-Chat: https://aclanthology.org/2025.arabicnlp-main.25
- Palm: https://arxiv.org/abs/2503.00151 · PalmX 2025: https://arxiv.org/abs/2509.02550
- ArabCulture: https://arxiv.org/abs/2502.12788 · https://aclanthology.org/2025.acl-long.380
- ArabCulture-Dialogue: https://arxiv.org/abs/2605.00119 · https://aclanthology.org/2026.acl-long.963.pdf
- Beyond MCQ: https://arxiv.org/abs/2510.24328
- DialectalArabicMMLU: https://arxiv.org/abs/2510.27543 · https://aclanthology.org/2026.lrec-1.251/
- SaudiCulture / Absher / Jawaher: via the survey https://arxiv.org/abs/2510.13430 and https://arxiv.org/abs/2507.10216
- Some dialects are more equal than others: https://aclanthology.org/2026.arabicnlp-main.5/
- Investigating cultural alignment: https://arxiv.org/abs/2402.13231
- CAMeL: https://aclanthology.org/2024.acl-long.862
- CAPRI: https://arxiv.org/abs/2606.17688
- ArabicNLP 2026 shared tasks: https://aclanthology.org/2026.arabicnlp-sharedtasks/
