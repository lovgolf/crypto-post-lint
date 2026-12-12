"""The checks and the 0 to 50 score."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path

from . import wordlists as wl
from .counting import LINK_RE, MAX_LENGTH, x_length

MAX_SCORE = 50
OK_SCORE = 40       # at or above this (and nothing blocking) the verdict is OK
REVIEW_SCORE = 25   # at or above this the verdict is REVIEW, below it FIX
NEAR_DUPLICATE = 0.8

HASHTAG_RE = re.compile(r"(?<![\w&])#[^\W\d_][\w]*", re.UNICODE)
CASHTAG_RE = re.compile(r"(?<![\w$])\$[A-Za-z][A-Za-z0-9]{1,9}\b")


@dataclass
class Finding:
    rule: str
    penalty: int
    message: str
    matches: list[str] = field(default_factory=list)
    blocking: bool = False


@dataclass
class LintResult:
    text: str
    length: int
    limit: int
    score: int
    verdict: str
    findings: list[Finding]

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


def _norm_quotes(s: str) -> str:
    return s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')


def _find_terms(text: str, terms: list[str]) -> list[str]:
    """Whole-word, case-insensitive hits, each term reported once."""
    low = _norm_quotes(text).lower()
    hits = []
    for t in terms:
        pat = r"(?<![\w])" + re.escape(t.lower()) + r"(?![\w])"
        if re.search(pat, low):
            hits.append(t)
    return hits


def _capped(count: int, each: int, cap: int) -> int:
    return min(count * each, cap)


def normalise_for_repeat(text: str) -> str:
    t = LINK_RE.sub(" ", _norm_quotes(text).lower())
    t = re.sub(r"[@#$]\w+", lambda m: m.group(0)[1:], t)
    t = re.sub(r"[^\w\s]", " ", t)
    return " ".join(t.split())


def _shingles(norm: str) -> set[str]:
    words = norm.split()
    if len(words) < 3:
        return set(words)
    return {" ".join(words[i : i + 3]) for i in range(len(words) - 2)}


def similarity(a: str, b: str) -> float:
    sa, sb = _shingles(normalise_for_repeat(a)), _shingles(normalise_for_repeat(b))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def load_history(path: str | Path | None) -> list[str]:
    """Read a history file: one JSON object per line with a 'text' key.
    A plain text line is also accepted. A missing file means no history."""
    if not path:
        return []
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict) and isinstance(obj.get("text"), str):
                out.append(obj["text"])
                continue
        except json.JSONDecodeError:
            pass
        out.append(line)
    return out


def load_banned(path: str | Path | None) -> list[str]:
    """Read a local banned-terms file: one term per line, # starts a comment."""
    if not path:
        return []
    p = Path(path)
    if not p.exists():
        return []
    terms = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            terms.append(line)
    return terms


def append_history(path: str | Path, text: str) -> None:
    import datetime as _dt

    rec = {"text": text, "saved_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")}
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def lint(
    text: str,
    history: list[str] | None = None,
    banned: list[str] | None = None,
    limit: int = MAX_LENGTH,
) -> LintResult:
    history = history or []
    banned = banned or []
    findings: list[Finding] = []
    length = x_length(text)

    # 1. length
    if length > limit:
        findings.append(Finding("length", 25, f"Too long: {length} of {limit} characters (links count 23, emoji 2).", [], True))

    # 2. em dashes
    dashes = sum(text.count(d) for d in wl.EM_DASHES)
    if dashes:
        findings.append(Finding("em_dash", _capped(dashes, 3, 9), f"{dashes} em dash(es). They often read as machine-written.", ["\u2014"] * min(dashes, 3)))

    # 3. AI-sounding words and phrases
    words = _find_terms(text, wl.AI_WORDS)
    if words:
        findings.append(Finding("ai_words", _capped(len(words), 3, 12), f"{len(words)} AI-sounding word(s).", words))
    phrases = _find_terms(text, wl.AI_PHRASES)
    low = _norm_quotes(text).lower()
    for label, pat in wl.AI_PATTERNS:
        if re.search(pat, low):
            phrases.append(label)
    if phrases:
        findings.append(Finding("ai_phrases", _capped(len(phrases), 4, 12), f"{len(phrases)} template-sounding phrase(s).", phrases))

    # 4. invisible characters
    inv = [name for ch, name in wl.INVISIBLE_CHARS.items() if ch in text]
    if inv:
        findings.append(Finding("invisible", 5, "Invisible characters found: " + ", ".join(inv) + ".", inv))

    # 5. shill and advice
    shill = _find_terms(text, wl.SHILL_PHRASES)
    # numbers like 50x or 250x (two digits or more) are hype multiples
    for m in re.finditer(r"\b\d{2,}x\b", low):
        if m.group(0) not in shill and m.group(0) not in ("100x", "1000x"):
            shill.append(m.group(0))
    if shill:
        findings.append(Finding("shill", _capped(len(shill), 8, 24), f"{len(shill)} hype phrase(s).", shill))
    advice = _find_terms(text, wl.ADVICE_PHRASES)
    if advice:
        findings.append(Finding("advice", _capped(len(advice), 10, 20), f"{len(advice)} phrase(s) that sound like financial advice.", advice))
    shield = _find_terms(text, wl.DISCLAIMER_PHRASES)
    if shield and (shill or advice):
        findings.append(Finding("disclaimer_shield", 3, "A disclaimer sits next to hype or advice wording. A disclaimer does not fix that.", shield))

    # 6. hashtags
    tags = HASHTAG_RE.findall(text)
    if len(tags) > 2:
        findings.append(Finding("hashtags", _capped(len(tags) - 2, 4, 12), f"{len(tags)} hashtags. Use at most 2.", tags))

    # 7. shouting
    first = re.findall(r"[A-Za-z][A-Za-z']*", re.sub(r"[$@#]\w+", " ", text))[:1]
    if first and len(first[0]) >= 4 and first[0].isupper():
        findings.append(Finding("caps_opener", 4, "The post opens with an ALL CAPS word.", [first[0]]))
    if text.count("!") >= 3:
        findings.append(Finding("exclamations", 3, f"{text.count('!')} exclamation marks.", []))

    # 8. repeats
    norm = normalise_for_repeat(text)
    exact = False
    best = 0.0
    for old in history:
        if normalise_for_repeat(old) == norm and norm:
            exact = True
            break
        best = max(best, similarity(text, old))
    if exact:
        findings.append(Finding("repeat", 25, "Exact repeat of a post in the history file.", [], True))
    elif best >= NEAR_DUPLICATE:
        findings.append(Finding("near_repeat", 15, f"Very close to an earlier post (similarity {best:.2f}).", []))

    # 9. local banned terms
    hits = _find_terms(text, banned)
    if hits:
        findings.append(Finding("banned", _capped(len(hits), 15, 30), f"{len(hits)} term(s) from your local banned-terms file.", hits, True))

    penalty = sum(f.penalty for f in findings)
    score = max(0, MAX_SCORE - penalty)
    blocking = any(f.blocking for f in findings)
    if blocking or score < REVIEW_SCORE:
        verdict = "FIX"
    elif score < OK_SCORE:
        verdict = "REVIEW"
    else:
        verdict = "OK"
    return LintResult(text=text, length=length, limit=limit, score=score, verdict=verdict, findings=findings)
