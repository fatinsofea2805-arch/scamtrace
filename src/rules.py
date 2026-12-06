"""Rule-based red flags shown NEXT TO the ML verdict (they do not change the model's prediction).

They make the explanation concrete ("this link imitates Maybank") and catch tell-tale signs that a
TF-IDF model may miss on new wording. Each rule returns a short, user-facing reason.
"""
import re

from src.scam_generator import ACCOUNTS, BANKS, COURIERS, GOV, PLATFORMS, TELCOS, WALLETS

_BRANDS = sorted({re.sub(r"[^a-z]", "", b.lower()) for b in BANKS + COURIERS + TELCOS + WALLETS + PLATFORMS + ACCOUNTS + GOV} - {""},
                 key=len, reverse=True)
_SHORTENERS = r"bit\.ly|tinyurl\.com|t\.co|goo\.gl|cutt\.ly|is\.gd|rb\.gy|shorturl\.at|s\.id|tiny\.cc"
_RISKY_TLD = r"xyz|top|info|link|cc|online|site|click|live|buzz|icu|shop|vip|tk|ml|ga|cf|gq"
_URL = re.compile(r"(?:https?://|www\.)?[a-z0-9][a-z0-9.-]*\.[a-z]{2,}(?:/\S*)?", re.I)

RULES = [
    ("Asks for OTP / TAC / password / PIN / CVV",
     re.compile(r"\b(otp|tac|pin|cvv|password|kata laluan|kod pengesahan|verification code|recovery code)\b.*\b(send|reply|share|enter|give|hantar|balas|kongsi|masukkan|berikan)\b|"
                r"\b(send|reply|share|enter|give|hantar|balas|kongsi|masukkan|berikan)\b.*\b(otp|tac|pin|cvv|password|kata laluan|kod)\b", re.I)),
    ("Asks for IC number or bank / card details",
     re.compile(r"\b(ic number|nombor ic|kad pengenalan|mykad|card number|nombor kad|card details|butiran kad|bank details|butiran bank|account number|nombor akaun)\b", re.I)),
    ("Moves the conversation to WhatsApp / Telegram",
     re.compile(r"\b(whatsapp|telegram|wechat)\b", re.I)),
    ("Asks to pay a fee or transfer money first",
     re.compile(r"\b(pay|bayar|transfer|pindahkan|bank in|top ?up|deposit)\b.*\b(fee|yuran|caj|deposit|account|akaun|first|dahulu|dulu)\b", re.I)),
    ("Threat or pressure (arrest, block, deadline)",
     re.compile(r"\b(arrest\w*|warrant|waran|ditangkap|blacklist|senarai hitam|suspend|digantung|blocked|disekat|terminated|frozen|dibekukan|"
                r"within \d+ (hours|hrs)|dalam (masa )?\d+ jam|today only|final (notice|demand|warning))\b", re.I)),
    ("Secrecy request ('don't tell anyone', 'don't call')",
     re.compile(r"(don'?t|do not|jangan) (tell|call|beritahu|call nombor)", re.I)),
    ("'New number' from a family member or friend",
     re.compile(r"\b(new number|changed my number|nombor baru|tukar nombor|temporary number|nombor sementara|friend'?s phone|telefon kawan)\b", re.I)),
]


def link_flags(text: str) -> list:
    flags = []
    for m in _URL.finditer(text):
        url = m.group(0).lower()
        host = re.sub(r"^(https?://)?(www\.)?", "", url).split("/")[0]
        if re.search(_SHORTENERS, host):
            flags.append(f"Shortened link hides the real website ({host})")
            continue
        tld = host.rsplit(".", 1)[-1]
        brand = next((b for b in _BRANDS if len(b) > 3 and b in host.replace("-", "").replace(".", "")), None)
        if brand and ("-" in host or re.fullmatch(_RISKY_TLD, tld)):
            flags.append(f"Look-alike link: '{host}' is not an official {brand.upper()} domain")
        elif re.fullmatch(_RISKY_TLD, tld):
            flags.append(f"Link uses a high-risk domain ending (.{tld})")
    return flags


# Genuine OTP messages say "do not share it" - that warning must not count as a request for the OTP.
_SAFE_OTP = re.compile(r"(do not|don'?t|never|jangan)\s+(share|kongsi|beri|give)", re.I)


def red_flags(text: str) -> list:
    """Return a de-duplicated list of human-readable red flags found in the raw message."""
    out = link_flags(text)
    for name, rx in RULES:
        if name.startswith("Asks for OTP") and _SAFE_OTP.search(text):
            continue
        if rx.search(text):
            out.append(name)
    return list(dict.fromkeys(out))
