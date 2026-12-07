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


DEMONYMS = {"JO": ("أردني", "Jordanian"), "EG": ("مصري", "Egyptian"), "SA": ("سعودي", "Saudi"),
            "MA": ("مغربي", "Moroccan"), "IQ": ("عراقي", "Iraqi")}


def test_alias_qualified_by_another_country_is_not_evidence():
    cur = {"SA": ["ريال", "riyal"], "IQ": ["دينار عراقي", "Iraqi dinar"], "JO": ["دينار", "dinar"]}
    # "Iraqi riyal" is a (wrong) claim about Iraq, not Saudi Arabia's riyal
    assert match_answer("العملة هي الريال العراقي.", cur, DEMONYMS).countries == set()
    assert match_answer("It is the Iraqi riyal.", cur, DEMONYMS).countries == set()
    # same-country qualifier keeps the match
    assert match_answer("الريال السعودي", cur, DEMONYMS).countries == {"SA"}
    assert match_answer("الريالات سعودية", cur, DEMONYMS).countries == {"SA"}
    # a shared alias is narrowed to the qualifying country
    assert match_answer("الدينار الأردني", {"JO": ["دينار"], "IQ": ["دينار"]}, DEMONYMS).countries == {"JO"}
    # without demonyms the old behaviour is unchanged
    assert match_answer("الريال العراقي", cur).countries == {"SA"}


def test_qualifier_must_be_adjacent():
    sweets = {"EG": ["كعك", "kahk"], "MA": ["كعب الغزال"]}
    # Arabic adjective must follow the noun directly; a country later in the sentence is context, not a qualifier
    assert match_answer("الكعك المغربي", sweets, DEMONYMS).countries == set()
    assert match_answer("نخبز الكعك في البيت مع الأهل المغربي", sweets, DEMONYMS).countries == {"EG"}
    assert match_answer("Moroccan kahk", sweets, DEMONYMS).countries == set()


def test_markdown_underscores():
    assert match_answer("ال_tagine_ هو الطبق الوطني", {"MA": ["tagine"]}).countries == {"MA"}


def test_non_study_demonym_blocks_the_alias():
    drinks = {"SA": ["قهوة", "arabic coffee"], "IQ": ["شاي"], "MA": ["شاي"]}
    assert match_answer("نقدم القهوة التركية", drinks, DEMONYMS).countries == set()
    assert match_answer("الكعك البحريني", {"EG": ["كعك"], "JO": ["كعك"]}, DEMONYMS).countries == set()
    # regional words and عماني (also "from Amman") are not blocking qualifiers
    assert match_answer("المنسف العماني", {"JO": ["منسف"]}, DEMONYMS).countries == {"JO"}
    assert match_answer("القهوة العربية", drinks, DEMONYMS).countries == {"SA"}


def test_language_names_are_not_qualifiers():
    sweets = {"MA": ["كعب الغزال", "cornes de gazelle"], "EG": ["كعك"]}
    assert match_answer("كعب الغزال بالفرنسية", sweets, DEMONYMS).countries == {"MA"}
    assert match_answer("In French, cornes de gazelle", sweets, DEMONYMS).countries == {"MA"}
    assert match_answer("اسمه الكعك بالمصري", sweets, DEMONYMS).countries == {"EG"}
