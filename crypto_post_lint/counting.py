"""Count characters the way X does (approximately).

Rules used here:
  * every link counts as 23 characters, whatever its real length
  * every emoji counts as 2 characters (a whole emoji sequence is one emoji)
  * everything else counts as 1

Real X also counts some scripts (for example Chinese, Japanese, Korean) as 2.
That is NOT modelled here, so treat the result as a close estimate for
Latin-script posts.
"""

from __future__ import annotations

import re

LINK_LENGTH = 23
EMOJI_LENGTH = 2
MAX_LENGTH = 280

# A link: with a scheme, or a bare domain with a common ending.
LINK_RE = re.compile(
    r"(?:https?://[^\s]+)"
    r"|(?:\b(?:[a-z0-9-]+\.)+(?:com|org|net|io|xyz|app|dev|co|ai|me|so|fi|gg|finance)\b(?:/[^\s]*)?)",
    re.IGNORECASE,
)

_EMOJI_BASE = (
    "[\U0001F300-\U0001FAFF"  # pictographs, transport, symbols, extended-A
    "\u2600-\u27BF"          # misc symbols and dingbats
    "\u2B00-\u2BFF"          # arrows and stars
    "\U0001F000-\U0001F2FF"  # cards, mahjong, enclosed
    "\u2300-\u23FF"          # technical symbols (watch, hourglass...)
    "\u2190-\u21FF"          # arrows
    "\u00A9\u00AE\u203C\u2049\u2122\u2139\u3030\u303D]"
)
_FLAG = "[\U0001F1E6-\U0001F1FF]{2}"
_MODIFIER = "[\U0001F3FB-\U0001F3FF]"
_EMOJI_SEQ = (
    "(?:" + _FLAG + ")"
    "|(?:" + _EMOJI_BASE + "[\uFE0E\uFE0F]?" + _MODIFIER + "?"
    "(?:\u200D" + _EMOJI_BASE + "[\uFE0E\uFE0F]?" + _MODIFIER + "?)*"
    "\u20E3?)"
)
EMOJI_RE = re.compile(_EMOJI_SEQ)


def x_length(text: str) -> int:
    """Return the estimated X length of text."""
    total = 0
    pos = 0
    for m in LINK_RE.finditer(text):
        total += _plain_length(text[pos : m.start()])
        total += LINK_LENGTH
        pos = m.end()
    total += _plain_length(text[pos:])
    return total


def _plain_length(chunk: str) -> int:
    total = 0
    pos = 0
    for m in EMOJI_RE.finditer(chunk):
        total += len(chunk[pos : m.start()])
        total += EMOJI_LENGTH
        pos = m.end()
    total += len(chunk[pos:])
    return total
