"""NLP preprocessing (report 3.4): cleaning, lowercasing, tokenisation,
stop-word removal, SMS abbreviation normalisation, masking of URLs/phones/amounts/numbers."""
import html
import re
import unicodedata

# Negations ("tak", "not", "no") are deliberately NOT removed.
EN_STOP = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being", "am", "it", "its",
    "this", "that", "these", "those", "i", "we", "you", "they", "he", "she", "my", "our",
    "your", "his", "her", "their", "me", "us", "him", "them", "and", "of", "at", "by",
    "for", "with", "about", "to", "from", "in", "on", "as", "or", "so", "if", "then",
}
MS_STOP = {
    "yang", "dan", "di", "ke", "dari", "pada", "untuk", "dengan", "ini", "itu", "adalah",
    "ialah", "atau", "juga", "pun", "lah", "kah", "saya", "kami", "kita", "anda", "awak",
    "dia", "mereka", "akan", "telah", "sudah", "sedang", "oleh", "dalam", "kepada", "nya",
    "para", "sebagai", "bagi", "agar", "supaya", "serta", "tersebut", "ada",
}
STOPWORDS = EN_STOP | MS_STOP

# SMS abbreviation / slang normalisation (report 3.4.6: "sy", "x", "nk", "dpt")
NORMALISE = {
    "sy": "saya", "x": "tak", "tk": "tak", "nk": "nak", "dpt": "dapat",
    "xde": "tiada", "xda": "tiada", "tkde": "tiada", "dr": "dari", "yg": "yang",
    "dgn": "dengan", "utk": "untuk", "tp": "tetapi", "sbb": "sebab", "skrg": "sekarang",
    "klu": "kalau", "kalo": "kalau", "jgn": "jangan",
    "pls": "please", "plz": "please", "u": "you", "ur": "your", "txt": "text",
    "msg": "message", "acc": "account", "acct": "account", "tq": "terima kasih",
    "thx": "thanks", "tks": "thanks", "b4": "before", "pwd": "password", "pw": "password",
}

_URL = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|net|org|my|xyz|top|info|link|cc|me|ly|gl)(?:/\S*)?\b", re.I)
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b", re.I)
_MONEY = re.compile(r"(?<!\w)(?:rm|myr|usd|gbp|pkr|rs\.?|[$£€])\s?\d[\d,]*(?:\.\d+)?|\b\d[\d,]*(?:\.\d+)?\s?(?:rm|ringgit|pkr|rupees)\b", re.I)
_PHONE = re.compile(r"(?<!\w)\+?\d[\d\- ]{8,13}\d(?!\w)")
_NUM = re.compile(r"\b\d+\b")
_NONWORD = re.compile(r"[^a-z_\s]")
_SPACE = re.compile(r"\s+")


def clean_text(text) -> str:
    """Text cleaning + lowercasing; URLs/emails/money/phones/numbers masked with tokens."""
    if not isinstance(text, str):
        return ""
    t = html.unescape(unicodedata.normalize("NFKC", text)).lower()
    t = _URL.sub(" urltoken ", t)
    t = _EMAIL.sub(" emailtoken ", t)
    t = _PHONE.sub(" phonetoken ", t)
    t = _MONEY.sub(" moneytoken ", t)
    t = _NUM.sub(" numtoken ", t)
    t = t.replace("'", "")
    t = _NONWORD.sub(" ", t)
    return _SPACE.sub(" ", t).strip()


def tokenize(text: str) -> list:
    return text.split()


def normalise_tokens(tokens: list) -> list:
    out = []
    for tok in tokens:
        out.extend(NORMALISE.get(tok, tok).split())
    return out


def remove_stopwords(tokens: list) -> list:
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def preprocess(text) -> str:
    """Full pipeline -> space-joined string ready for TF-IDF."""
    toks = normalise_tokens(tokenize(clean_text(text)))
    return " ".join(remove_stopwords(toks))
