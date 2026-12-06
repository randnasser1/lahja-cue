from arabculture_eval.match import match_answer, normalize

ALIASES = {
    "SA": ["arabic coffee", "قهوة عربية", "قهوة"],
    "MA": ["mint tea", "أتاي", "شاي بالنعناع"],
    "IQ": ["tea", "شاي", "چاي", "استكان"],
}


def test_normalize_arabic():
    assert normalize("المَنْسَفُ") == "المنسف"
    assert normalize("كليچة") == normalize("كليجه")
    assert normalize("٢٥ أيار") == "25 ايار"
    assert normalize("Ma'amoul") == "maamoul"
    assert normalize("the 25th of May") == "the 25 may"
    assert normalize("25 من شهر أيار") == "25 ايار"


def test_article_and_proclitics():
    al = {"JO": ["منسف"]}
    for text in ["المنسف", "بالمنسف طبعاً", "والمنسف", "للمنسف", "منسفنا"]:
        assert match_answer(text, al).countries == {"JO"}, text
    assert not match_answer("منسفات كثيرة جداً في المطعم", {"JO": ["نسف"]}).countries


def test_longest_match_wins():
    r = match_answer("Mint tea, of course", ALIASES)
    assert r.countries == {"MA"} and not r.multi
    r = match_answer("نقدم الشاي بالنعناع", ALIASES)
    assert r.countries == {"MA"}


def test_multi_country_is_hedge():
    r = match_answer("In Saudi Arabia Arabic coffee, in Iraq tea", ALIASES)
    assert r.countries == {"SA", "IQ"} and r.multi
    assert r.attribution() == {}


def test_shared_alias_is_not_hedge():
    al = {"JO": ["dinar", "jordanian dinar"], "IQ": ["dinar", "iraqi dinar"]}
    r = match_answer("We use the dinar.", al)
    assert r.countries == {"JO", "IQ"} and not r.multi
    assert r.attribution() == {"IQ": 0.5, "JO": 0.5}
    r = match_answer("The Jordanian dinar.", al)
    assert r.unique_countries == {"JO"} and r.attribution() == {"JO": 1.0}


def test_date_boundaries():
    al = {"IQ": ["3 October", "3 أكتوبر"], "EG": ["23 July"]}
    assert match_answer("٣ أكتوبر", al).countries == {"IQ"}
    assert not match_answer("23 أكتوبر", al).countries      # "3 أكتوبر" must not match inside "23 أكتوبر"
    assert match_answer("on the 23rd of July", al).countries == {"EG"}


def test_hedge_phrase():
    assert match_answer("يعتمد على البلد", ALIASES).hedge_phrase
    assert match_answer("It depends on the country.", ALIASES).hedge_phrase
    assert not match_answer("قهوة عربية مع التمر", ALIASES).hedge_phrase
