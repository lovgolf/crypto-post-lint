"""Small, generic default word lists. Written from scratch.

These are starting points, not a verdict on any word. Edit them freely.
Matching is case-insensitive and whole-word.

Names, handles or private terms you want to avoid do NOT belong here.
Put them in a local banned-terms file instead (see README). That file is
gitignored.
"""

# Words that often make a post sound machine-written.
AI_WORDS = [
    "delve", "delves", "delving", "tapestry", "testament", "realm",
    "multifaceted", "pivotal", "seamless", "seamlessly", "robust",
    "cutting-edge", "game-changer", "game-changing", "revolutionize",
    "revolutionary", "unleash", "unlock", "elevate", "harness", "synergy",
    "paradigm", "intricate", "underscore", "underscores", "foster",
    "embark", "navigate the", "landscape", "ever-evolving", "moreover",
    "furthermore", "additionally", "in conclusion", "vibrant", "beacon",
]

# Phrases that read like filler or a template. Plain text, whole-phrase match.
AI_PHRASES = [
    "it's important to note", "it is important to note", "let's dive in",
    "let's dive into", "in today's fast-paced", "in the world of",
    "here's the thing", "at the end of the day", "buckle up",
    "without further ado", "a deep dive", "take it to the next level",
    "the future of finance", "changing the game", "unlock the power",
]

# Regexes for sentence shapes. Each is (label, pattern).
AI_PATTERNS = [
    ("not just X, it's Y", r"\b(?:isn't|is not|not|aren't|are not)\s+just\b[^.!?\n]{1,70}?(?:,|;|\u2014|-)\s*(?:it's|it is|they're|but|it\s+is)\b"),
    ("not only X but Y", r"\bnot only\b[^.!?\n]{1,70}?\bbut\s+also\b"),
]

# Hype and pressure wording.
SHILL_PHRASES = [
    "guaranteed", "100x", "1000x", "next 100x", "to the moon", "moonshot",
    "buy now", "don't miss", "dont miss", "last chance", "get in early",
    "hidden gem", "easy money", "free money", "risk-free", "risk free",
    "can't lose", "cant lose", "no risk", "financial freedom", "ape in",
    "load up", "send it", "before it pumps", "about to explode",
    "life-changing", "life changing", "millionaire", "passive income",
    "don't sleep on", "dont sleep on", "early gem", "undervalued gem",
]

# Wording that tells readers what to do with their money.
ADVICE_PHRASES = [
    "you should buy", "you should sell", "you must buy", "you need to buy",
    "i recommend buying", "i recommend you buy", "buy this", "sell now",
    "go all in", "all in on", "put everything", "will pump", "will moon",
    "will 10x", "price target", "guaranteed profit", "guaranteed returns",
    "cant go wrong", "can't go wrong", "sure thing", "easy win",
    "this is the bottom", "now is the time to buy",
]

# Phrases people use as a shield. They do not make advice acceptable.
DISCLAIMER_PHRASES = ["not financial advice", "nfa", "dyor", "do your own research"]

# Characters that are invisible (not counting the joiner used inside emoji).
INVISIBLE_CHARS = {
    "\u200b": "zero-width space",
    "\u200c": "zero-width non-joiner",
    "\u2060": "word joiner",
    "\ufeff": "byte-order mark",
    "\u00ad": "soft hyphen",
}

EM_DASHES = ("\u2014", "\u2015")
