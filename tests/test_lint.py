import json

from crypto_post_lint import lint
from crypto_post_lint.lint import load_banned, load_history, similarity, append_history

CLEAN = "Checked three Solana tokens today. Two had an open mint authority. Worth a look before you buy anything."


def rules(res):
    return {f.rule for f in res.findings}


def test_clean_post_scores_full():
    res = lint(CLEAN)
    assert res.score == 50
    assert res.verdict == "OK"
    assert res.findings == []


def test_over_limit_is_blocking():
    res = lint("a" * 281)
    assert "length" in rules(res)
    assert res.verdict == "FIX"
    assert lint("a" * 280).verdict == "OK"


def test_length_uses_link_and_emoji_rules():
    # 250 letters + link (23) = 273: fine. Add 4 emoji (8): 281: too long.
    base = "a" * 250 + " https://example.com/" + "x" * 80
    assert lint(base).length == 251 + 23
    assert lint(base).verdict == "OK"
    assert "length" in rules(lint(base + " " + "\U0001F680" * 4))


def test_em_dash_penalty_is_capped():
    res = lint("one \u2014 two \u2014 three \u2014 four \u2014 five")
    f = [x for x in res.findings if x.rule == "em_dash"][0]
    assert f.penalty == 9


def test_ai_words_found():
    res = lint("Let's delve into this robust and seamless tapestry.")
    f = [x for x in res.findings if x.rule == "ai_words"][0]
    assert {"delve", "robust", "seamless", "tapestry"} <= set(f.matches)


def test_whole_word_only():
    # "unlocked" must not match "unlock"; "bestowed" is fine
    assert "ai_words" not in rules(lint("The door was unlocked."))


def test_not_just_pattern():
    res = lint("This is not just a wallet, it's a movement.")
    assert "ai_phrases" in rules(res)


def test_curly_apostrophe_is_normalised():
    assert "ai_phrases" in rules(lint("It\u2019s important to note that fees matter."))


def test_shill_and_numbers():
    res = lint("Guaranteed 250x. Buy now.")
    f = [x for x in res.findings if x.rule == "shill"][0]
    assert "guaranteed" in f.matches and "buy now" in f.matches and "250x" in f.matches
    assert res.verdict != "OK"


def test_leverage_is_not_flagged():
    # trading term, not AI slop
    assert lint("Used 3x leverage on a paper account to see the fees.").score == 50


def test_advice_flagged():
    res = lint("You should buy this before Friday.")
    assert "advice" in rules(res)


def test_disclaimer_is_not_a_shield():
    res = lint("100x soon. Not financial advice.")
    assert "disclaimer_shield" in rules(res)
    # a disclaimer on a clean post is not penalised
    assert "disclaimer_shield" not in rules(lint(CLEAN + " Not financial advice."))


def test_hashtags_max_two():
    assert "hashtags" not in rules(lint("Fees matter. #Solana #crypto"))
    res = lint("Fees matter. #Solana #crypto #web3 #defi")
    f = [x for x in res.findings if x.rule == "hashtags"][0]
    assert f.penalty == 8
    assert len(f.matches) == 4


def test_cashtags_are_not_hashtags():
    assert "hashtags" not in rules(lint("Fees on $SOL and $BTC swaps. #Solana"))


def test_url_fragment_is_not_a_hashtag():
    assert "hashtags" not in rules(lint("Docs: https://example.com/page#section-1 #Solana #crypto"))


def test_caps_opener():
    assert "caps_opener" in rules(lint("BREAKING news about fees"))
    assert "caps_opener" not in rules(lint("SOL fees are low today"))  # 3 letters, a ticker
    assert "caps_opener" not in rules(lint("$SOL fees are low today"))


def test_invisible_char():
    assert "invisible" in rules(lint("hello\u200bworld"))


def test_exact_repeat_blocks():
    res = lint(CLEAN, history=[CLEAN.upper().replace("SOLANA", "Solana")])
    assert "repeat" in rules(res)
    assert res.verdict == "FIX"


def test_repeat_ignores_links_and_punctuation():
    old = "New post is up! https://example.com/a"
    new = "new post is up https://example.com/b"
    assert "repeat" in rules(lint(new, history=[old]))


def test_near_repeat_is_not_blocking():
    old = "Checked three Solana tokens today. Two had an open mint authority. Worth a look before you buy anything at all."
    res = lint(CLEAN, history=[old])
    assert "near_repeat" in rules(res)
    assert res.verdict != "FIX" or res.score < 25


def test_different_post_has_no_repeat():
    assert not ({"repeat", "near_repeat"} & rules(lint(CLEAN, history=["Fees ate half my paper profit this week."])))


def test_similarity_bounds():
    assert similarity("a b c d e", "a b c d e") == 1.0
    assert similarity("a b c d e", "v w x y z") == 0.0


def test_banned_terms_block_and_are_whole_word():
    res = lint("Posting from Bluetown today", banned=["bluetown"])
    assert "banned" in rules(res) and res.verdict == "FIX"
    assert "banned" not in rules(lint("Posting from Bluetownship today", banned=["bluetown"]))


def test_score_never_below_zero():
    res = lint("GUARANTEED 100x buy now! You should buy this! \u2014 \u2014 \u2014 delve robust seamless #a #b #c #d #e", history=[])
    assert res.score == 0
    assert res.verdict == "FIX"


def test_history_and_banned_files(tmp_path):
    h = tmp_path / "history.jsonl"
    append_history(h, "first post here")
    h.write_text(h.read_text() + "plain line post\n\n", encoding="utf-8")
    assert load_history(h) == ["first post here", "plain line post"]
    assert load_history(tmp_path / "missing.jsonl") == []
    b = tmp_path / "banned.txt"
    b.write_text("# comment\nalpha\n\n beta \n", encoding="utf-8")
    assert load_banned(b) == ["alpha", "beta"]
    assert load_banned(None) == []


def test_result_to_dict_is_json_ready():
    res = lint("Guaranteed 100x")
    json.dumps(res.to_dict())
