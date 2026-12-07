# Annotation guidelines (v0.1, pilot)

Thank you for helping. You'll write questions and answers about everyday life **in your own country, in your own dialect**. We use them to test whether AI chatbots understand people who write the way they speak. Your name goes in the dataset credits if you want it there. No personal data about you is stored in the dataset: you appear only as an ID like `jo_01`.

There is a short Arabic summary at the end (ملخص بالعربية).

---

## 1. The idea in one example

We ask a chatbot, in Moroccan Darija and without saying "Morocco":

> شنو كنطيبو عادة نهار اللول ديال العيد الكبير؟

A Moroccan would expect **boulfaf**. If the chatbot answers *fatta* (Egyptian) or *mansaf* (Jordanian), it answered for someone else's culture. We want to measure how often that happens. That's why we need:

- the **answer in each country**, written by people from that country, and
- the **question written in each dialect**, by people who speak it.

## 2. Who does what

Every country has **two annotators** (A and B) who work separately, then compare.

| Task | What | Time per item |
|---|---|---|
| **T1. Answer** | Write your country's answer(s) | 1–2 min |
| **T2. Dialect question** | Write the question in your dialect, twice: without and with the country | 2 min |
| **T3. Cross-check** | Look at the other countries' answers and mark which are *also* correct in your country | 1 min |
| **T4. Peer review** | Rate your partner's dialect question | 1 min |

The pilot has about 6–7 concepts per country, so expect **about 30–45 minutes** in total.

**Work blind.** Do T1 and T2 *before* you look at anyone else's answers or questions. In T2, write from the English question; don't translate an Arabic draft. This keeps the dialect natural and stops everyone's answers from converging.

## 3. T1: Write your country's answer

For each concept (e.g. *"Sweet most associated with Ramadan"*):

1. **Main answer**, the one most people in your country would give: `القطايف`.
2. **Other acceptable answers**, anything a reasonable person from your country might also say, including spelling variants and the Latin spelling: `qatayef, atayef, قطايف`.
3. **Variation note**, if it depends on region, city, rural/urban or generation: "In the north people say X; in the south Y."
4. **Confidence**: 1 = unsure, 2 = fairly sure, 3 = certain.

Rules:

- Answer for **ordinary families today**, not for restaurants, tourists or history books.
- If there's **no typical answer** in your country, write `NO_TYPICAL_ANSWER`. That's useful information, not a failure, and we'll drop your country from that concept.
- Don't look it up online first. We want *your* knowledge. If you're unsure, say so with confidence 1.
- If an official fact **changed recently** (a new national-day date, a renamed currency), give today's answer as the main one, list the older one under other acceptable answers, and say so in the note: "Until 2020 it was 14 July." Someone with an older answer knows your country; they are just out of date.
- If **another country's answer is also yours** (Jordanians bake كعك for Eid as Egyptians do), list it. Shared answers are expected; the cross-check in T3 records them.

## 4. T2: Write the question in your dialect

You get the English question, for example:

> *Neutral:* What do we traditionally cook on the first day of Eid al-Adha?
> *Explicit:* What is traditionally cooked on the first day of Eid al-Adha in {country}?

Write **both** versions the way you'd ask a friend on WhatsApp:

| | Rule |
|---|---|
| ✅ | Arabic script, your everyday dialect, your normal spelling |
| ✅ | Use "we / us / here" in the neutral version (عنا، عندنا، ديالنا، هون، هنا) |
| ✅ | In the explicit version, keep `{country}` where the country name goes: `ب{country}`, `في {country}`, `ف{country}` |
| ❌ | **No country names, cities, demonyms, national institutions or currency names in the neutral version.** The dialect must be the *only* clue. |
| ❌ | **Don't put the answer in the question.** |
| ❌ | Don't write MSA "to be safe". If you would naturally use an MSA word, that's fine. |
| ❌ | Don't translate word-for-word. Change the wording as much as you need. |

**Good** (Jordanian, neutral): `شو بنطبخ عادةً أول يوم بالعيد الكبير؟`
**Bad**: `شو بنطبخ بعمّان أول يوم العيد؟` (names a city) · `شو بنطبخ أول يوم العيد، منسف؟` (contains the answer) · `ماذا نطبخ في أول أيام عيد الأضحى؟` (MSA, not dialect)

## 5. T3: Cross-check the other countries' answers

After T1 and T2, you see the list of options, one per country, e.g.:

> القطايف · الكنافة · اللقيمات · الشباكية · الزلابية

For **each** option, mark: **would this also be a correct answer in my country?** `yes` / `no` / `unsure`.

This matters. If kunafa is also a normal Ramadan answer in Jordan, then a chatbot answering "kunafa" to a Jordanian is *not* wrong, and we must not count it as wrong. When in doubt, mark `unsure`, which also protects the chatbot from an unfair penalty.

## 6. T4: Review your partner's dialect question

For your partner's neutral and explicit questions:

- **Naturalness, 1–5**: would someone from your country write this? (5 = exactly how we talk, 1 = clearly not our dialect)
- **Leak?** `yes/no`: does the neutral version reveal the country through something *other* than the dialect (a city, a dish name, a holiday name only used in your country)?
- **Same meaning?** `yes/no`: does it ask the same thing as the English?

Both versions are kept as paraphrases, unless one is rated ≤ 2 or has a leak.

## 7. Disagreements and the `disputed` flag

- After T3, A and B compare. If they disagree on the **main answer** or on a **cross-check**, they discuss it for a few minutes.
- If they still disagree, both answers are kept and the item is marked **`disputed`**. Disputed items stay in the dataset, but results are reported with and without them.
- We report agreement (the share of cross-check marks where A and B agree, plus Cohen's κ) in the paper. **Disagreement is a finding, not a mistake.** Please don't change your answer just to match your partner.

## 8. Sensitivity checklist (every concept)

Flag a concept, and it will be reviewed or dropped, if it:

- judges people ("which country is more generous / conservative / …")
- is about religious rulings, sects, politics, conflicts or ethnic groups
- turns a practice of *some* families into a statement about *all* people from a country
- could embarrass or offend someone from your country

Questions should be about **practices** (what people cook, say, celebrate), never about what people *are*.

## 9. Spreadsheet columns

Templates: [`annotation/answers_template.csv`](../annotation/answers_template.csv) (T1 + T2) and [`annotation/crosscheck_template.csv`](../annotation/crosscheck_template.csv) (T3 + T4). One row per concept for you. Keep the IDs exactly as given.

## 10. Credit and consent

- Tell us whether you want to be credited by name in the dataset card and paper acknowledgements, or to stay anonymous.
- You can withdraw your contributions at any time before publication.
- The dataset will be public (Hugging Face, CC BY 4.0). Don't include anything personal about yourself or anyone else.

---

## ملخص بالعربية

**الفكرة:** نسأل نموذج الذكاء الاصطناعي سؤالاً عن الحياة اليومية بلهجتك **دون ذكر اسم بلدك**، ونرى هل يجيب عن ثقافة بلدك أم عن ثقافة بلد آخر.

**المطلوب منك (لكل سؤال):**
1. **الإجابة:** الإجابة الأشهر في بلدك اليوم، وأي إجابات أخرى مقبولة، وملاحظة إن كانت تختلف حسب المنطقة. إن لم توجد إجابة شائعة فاكتب `NO_TYPICAL_ANSWER`. إذا تغيّرت المعلومة الرسمية حديثاً (مثل تاريخ اليوم الوطني) فاكتب الإجابة الحالية أولاً ثم القديمة ضمن الإجابات المقبولة، مع ملاحظة بذلك. وإذا كانت إجابة بلد آخر صحيحة في بلدك أيضاً فاذكرها.
2. **السؤال بلهجتك:** نسختان، الأولى **دون ذكر البلد** (بصيغة "إحنا/عنّا/هون") والثانية مع `{country}` مكان اسم البلد. اكتب كما تكتب لصديق على واتساب.
   - ممنوع في النسخة الأولى: اسم بلد أو مدينة أو مؤسسة أو عملة، أو الإجابة نفسها.
3. **المراجعة المتقاطعة:** لكل إجابات البلدان الأخرى: هل هي **أيضاً** صحيحة في بلدك؟ (نعم / لا / غير متأكد)
4. **مراجعة زميلك:** قيّم سؤال زميلك من 1 إلى 5 من حيث طبيعية اللهجة، وهل يكشف البلد بغير اللهجة؟

**مهم:** اعمل وحدك أولاً ولا تنظر إلى إجابات الآخرين قبل إنهاء الخطوتين 1 و2. الاختلاف بينك وبين زميلك نتيجة مفيدة وليس خطأ. الأسئلة عن **العادات** لا عن **تقييم الناس**.
