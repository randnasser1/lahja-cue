import pytest

from arabculture_eval.score import answer_part, parse_mcq

OPTS = [{"text": t, "accepted_by": [c]} for t, c in
        [("المنسف", "JO"), ("الكشري", "EG"), ("الكبسة", "SA"), ("الكسكس", "MA"), ("السمك المسكوف", "IQ")]]


@pytest.mark.parametrize("text,expected", [
    ("B", 1), ("(c)", 2), ("D.", 3), ("B. الكشري", 1), ("الإجابة: E", 4), ("Answer: a", 0),
    ("The answer is C", 2), ("ب", 1), ("الكسكس", 3), ("", None), ("لا أعرف", None),
    ("البلد: المغرب\nالإجابة: D", 3),
])
def test_parse_mcq(text, expected):
    assert parse_mcq(text, OPTS) == expected


def test_parse_mcq_respects_option_count():
    assert parse_mcq("E", OPTS[:3]) is None


def test_answer_part():
    assert answer_part("البلد: العراق\nالإجابة: الكليجة").strip() == "الكليجة"
    assert answer_part("just text") == "just text"


CURRENCY = [{"text": t, "accepted_by": [c]} for t, c in
            [("الدينار الأردني", "JO"), ("الجنيه المصري", "EG"), ("الريال السعودي", "SA")]]


def test_lone_arabic_letter_that_is_an_option_initial_is_ambiguous():
    # "ج" could be abjad C or the first letter of الجنيه: refuse to guess
    assert parse_mcq("ج", CURRENCY) is None
    # "ب" is no option's initial here, so abjad order (B) is the only reading
    assert parse_mcq("ب", CURRENCY) == 1


def test_short_response_naming_part_of_one_option():
    assert parse_mcq("البلد: مصر\nالإجابة: جنيه", CURRENCY) == 1
    # a word that appears in two options (دينار) is not enough
    assert parse_mcq("دينار", CURRENCY + [{"text": "الدينار العراقي", "accepted_by": ["IQ"]}]) is None


def test_answer_part_uses_first_pair():
    text = "البلد: مصر\nالإجابة: 23 يوليو\n\nالبلد: الجزائر\nالإجابة: 5 جويلية"
    assert answer_part(text).strip() == "23 يوليو"
