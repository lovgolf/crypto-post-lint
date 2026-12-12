# crypto-post-lint

[![tests](https://github.com/lovgolf/crypto-post-lint/actions/workflows/tests.yml/badge.svg)](https://github.com/lovgolf/crypto-post-lint/actions/workflows/tests.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An offline checker for crypto draft posts on X. Paste in a draft, get a **0 to 50 score** and a plain list of reasons: too long, AI-sounding words, em dashes, hype and "financial advice" wording, too many hashtags, or a repeat of something you already posted.

Plain Python, standard library only. No network, no API key, no account.

## Install

~~~bash
git clone https://github.com/lovgolf/crypto-post-lint
cd crypto-post-lint
python -m pip install .
~~~

Python 3.10 or newer. You can also run it without installing: `python -m crypto_post_lint ...` from the repo folder.

## Run

~~~bash
crypto-post-lint examples/good_draft.txt
crypto-post-lint --text "Guaranteed 100x, buy now"
echo "my draft" | crypto-post-lint
~~~

Example output for the bad draft in `examples/`:

~~~text
Score: 0/50  FIX
Length: 131/280
- (-3) em_dash: 1 em dash(es). They often read as machine-written.  [—]
- (-3) ai_words: 1 AI-sounding word(s).  [delve]
- (-24) shill: 5 hype phrase(s).  [guaranteed, 100x, buy now, hidden gem, before it pumps]
- (-10) advice: 1 phrase(s) that sound like financial advice.  [you should buy]
- (-8) hashtags: 4 hashtags. Use at most 2.  [#crypto, #solana, #web3, #defi]
- (-4) caps_opener: The post opens with an ALL CAPS word.  [BREAKING]
- (-3) exclamations: 3 exclamation marks.
~~~

Exit code is 0 when the draft is OK, 1 when it needs work, 2 for a usage error. That makes it easy to use in a script.

## What it checks

| Check | Rule |
|---|---|
| Length | 280 characters. A link counts as 23, an emoji as 2. Over the limit blocks the draft. |
| AI-sounding wording | A small list of words and phrases, plus the "not just X, it's Y" shape. |
| Em dashes | Each one costs points (capped). |
| Invisible characters | Zero-width spaces and similar. |
| Hype | Phrases like "guaranteed" or "100x", and any number-plus-x such as "250x". |
| Advice | Phrases that tell readers what to do with their money. A disclaimer next to them does not fix it. |
| Hashtags | More than 2 costs points. Cashtags like $SOL are not counted. |
| Shouting | An ALL CAPS opening word, and 3 or more exclamation marks. |
| Repeats | Exact repeat of an earlier post blocks the draft. A very close one (80% or more) costs points. |
| Your own banned terms | Optional local file. A hit blocks the draft. |

Score = 50 minus the penalties, never below 0. **OK** is 40 or more with nothing blocking. **REVIEW** is 25 to 39. **FIX** is below 25, or anything blocking. The penalty sizes are in `crypto_post_lint/lint.py` and are easy to change.

## Repeat check (history file)

~~~bash
crypto-post-lint draft.txt --history history.jsonl --save
~~~

`--save` adds the draft to the history file when it is not FIX. The file is plain JSON lines, one post per line. `history.jsonl` is in `.gitignore`.

## Your own banned terms (stay local)

The default word lists are small and generic on purpose. For names or terms only you care about, make a local file and keep it out of git:

~~~bash
cp examples/banned_terms.example.txt banned_terms.local.txt
# edit it: one term per line, # for comments
crypto-post-lint draft.txt          # picks up ./banned_terms.local.txt automatically
crypto-post-lint draft.txt --banned some/other/file.txt
~~~

`banned_terms.txt`, `banned_terms.local.txt` and `*.local.txt` are all gitignored, so this repo never contains your list.

## Limits

- A style check, not a judge. A clean score does not make a post true, wise or safe, and a bad score does not make it wrong.
- The word lists are short and English only. They will miss things and will sometimes flag fine writing. Edit them in `crypto_post_lint/wordlists.py`.
- The length count is an estimate. Real X counts some scripts (Chinese, Japanese, Korean) as 2 per character, and handles some links and emoji its own way. This tool does not model that. Check the real count in X before posting.
- It cannot tell if a claim in your post is accurate.
- Repeat matching compares words only. It does not understand meaning.

## Develop

~~~bash
python -m pip install -e . pytest
python -m pytest -q
~~~

All tests run offline.

## Credit

Inspired by the x-human skill in mehulkundu/social-skills (MIT) and stop-slop by Hardik Pandya (MIT). Code and word lists written from scratch.

## Not financial advice

This tool checks wording only. It is not financial advice, it promises nothing, and it comes with no guarantee of any kind (see the MIT [LICENSE](LICENSE)).
