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
