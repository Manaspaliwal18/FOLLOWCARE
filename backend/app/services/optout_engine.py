import re
import string

HINDI_OPTOUT_KEYWORDS = [
    "बंद करो",
    "बंद करें",
    "बंद कर दो",
    "रोको",
    "मत भेजो",
    "संदेश मत भेजो",
    "मैसेज मत भेजो",
    "हटाओ",
    "रद्द करो",
]

ENGLISH_OPTOUT_PATTERNS = [
    r"\bstop\b",
    r"\bunsubscribe\b",
    r"\bunsub\b",
    r"\bopt[\s-]?out\b",
    r"\bcancel\b",
    r"\bquit\b",
    r"\bleave\s+me\s+alone\b",
    r"\bdo\s+not\s+contact\b",
    r"\bdon'?t\s+contact\b",
    r"\bno\s+more\s+messages?\b",
    r"\bremove\s+me\b",
    r"\bstop\s+messaging\b",
]

class OptOutEngine:
    @staticmethod
    def is_opt_out(raw_text: str) -> bool:
        if not raw_text:
            return False

        normalized = raw_text.strip().lower()

        # Check Hindi keywords first
        for hk in HINDI_OPTOUT_KEYWORDS:
            if hk in normalized:
                return True

        # Clean ASCII punctuation for English tokens
        cleaned = normalized.translate(str.maketrans("", "", string.punctuation)).strip()

        # Check English regex patterns
        for pattern in ENGLISH_OPTOUT_PATTERNS:
            if re.search(pattern, cleaned):
                return True

        # Conservative fallback: if the word stop or unsubscribe exists anywhere
        tokens = cleaned.split()
        if "stop" in tokens or "unsubscribe" in tokens:
            return True

        return False
