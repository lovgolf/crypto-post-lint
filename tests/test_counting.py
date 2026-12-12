from crypto_post_lint.counting import x_length


def test_plain_text_counts_one_each():
    assert x_length("hello world") == 11


def test_link_counts_23():
    text = "read this https://example.com/a/very/long/path/that/goes/on/and/on/and/on?x=1"
    assert x_length(text) == len("read this ") + 23


def test_two_links():
    assert x_length("https://a.example/1 https://b.example/2") == 23 + 1 + 23


def test_emoji_counts_two():
    assert x_length("\U0001F680") == 2
    assert x_length("hi \U0001F680") == 3 + 2


def test_emoji_sequence_is_one_emoji():
    # family emoji built with joiners is one emoji
    family = "\U0001F468\u200D\U0001F469\u200D\U0001F467"
    assert x_length(family) == 2
    # skin tone modifier does not add a second emoji
    assert x_length("\U0001F44D\U0001F3FD") == 2
    # a flag is a pair of regional indicators
    assert x_length("\U0001F1EE\U0001F1F3") == 2


def test_two_separate_emoji():
    assert x_length("\U0001F680\U0001F680") == 4


def test_empty():
    assert x_length("") == 0
