"""Build the REAL-message training set and complete the real test set (v6).

Source: Mishra & Soni (2022) SMS Phishing Dataset, Mendeley Data, CC BY 4.0 (data/raw/mendeley/Dataset_5971.csv).

1. Real TEST set (data/raw/real_test_messages.csv)
   - keeps the 72 hand-picked, hand-labelled real scam messages (71 Mendeley + 1 Malaysian PDRM SMS)
   - adds REAL_TEST_HAM real legitimate messages (category 0) so the real test can also measure false alarms
2. Real TRAINING set (data/raw/real_train_messages.csv)
   - the remaining "smishing" rows, labelled with the 14 scam categories by keyword rules (KEYWORD_RULES below);
     rows that fit no category (dating spam, phone-upgrade adverts, unclear) are dropped
   - REAL_TRAIN_HAM real legitimate messages
   - anything that is a near-copy of a test message is removed (token Jaccard similarity >= NEAR_DUP), so the
     test stays unseen. Labels in the training set are automatic and may contain some noise; the test labels are manual.
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C
from src.preprocess import preprocess

SRC = C.RAW_DIR / "mendeley" / "Dataset_5971.csv"
REAL_TRAIN_CSV = C.RAW_DIR / "real_train_messages.csv"
CITATION = "Mendeley SMS Phishing Dataset (Mishra & Soni, 2022), CC BY 4.0"
NEAR_DUP = 0.5
REAL_TEST_HAM, REAL_TRAIN_HAM = 150, 300

# first matching rule wins; None = drop the message (not a scam category used in this project)
KEYWORD_RULES = [
    (None, r"\bsex|sexy|flirt|admirer|\bdate\b|dating|horny|xxx|babe|blonde|lonely|fancies you|fantas|ringtone|\btones?\b|polyphonic|"
           r"video phone|video handset|camera phone|line rental|upgrade|mobilesdirect|network mins|500 free|free text|auction|"
           r"inviting you to be|reality fantasy|subscription service|unsubscribe|vocabulary|newsletter|nokia|motorola|camcorder|bluetooth"),
    (11, r"\b(hi mum|hi mom|hi dad|new number|my phone (is )?broke|lost my phone)\b"),
    (12, r"donat|charity|relief fund|orphan|victims"),
    (6, r"\bloan|credit score|bad credit|debt consolidat|borrow|finance arranged"),
    (5, r"invest|bitcoin|crypto|trading|forex|strong-buy|\bstocks?\b|nasdaq"),
    (1, r"\bjob\b|hiring|work from home|part.?time|recruit|vacanc|shortlisted|\bcv\b"),
    (7, r"\birs\b|hmrc|tax refund|tax rebate|\btax\b|government|gov\.uk|\bgov\b|police|\bcourt\b|\bwarrant\b|stimulus|covid|corona|"
        r"social security|\bdmv\b|federal|customs|immigration"),
    (4, r"\bwon\b|\bwin\b|winner|prize|award|lucky|\bdraw\b|jackpot|bonus caller|congratulation"),
    (14, r"toll|\bfine\b|penalt|overdue|unpaid|outstanding (balance|payment)|\bdebt\b|collection agency"),
    (3, r"parcel|package|delivery|deliver\b|shipment|courier|usps|fedex|dhl|royal mail|hermes|evri|tracking"),
    (8, r"refund|was charged|charged on your|billed|payment (failed|declined|was unsuccessful)|reimburs|direct debit|cashback"),
    (13, r"vodafone|\borange\b|\bo2\b|t-?mobile|verizon|at&t|airtel|\bjio\b|\bsim\b|s\. ?i\. ?m\.|voicemail|new message|mobile (account|bill)|recharge"),
    (2, r"\bbank|\batm\b|debit card|credit card|card (has been|is) (blocked|locked|suspended)|chase|wells fargo|barclays|hsbc|lloyds|"
        r"natwest|santander|\bbmo\b|\bnab\b|commbank|netbank|citi|paypal|unusual activit|suspicious (activity|login)|online banking"),
    (10, r"verify|verification|confirm your (details|identity|account)|apple ?(id|1d)|icloud|netflix|amazon|password|log ?in|\bkyc\b|"
         r"k\.y\.c|pan card|update your (details|information)|account will block|registration"),
    (9, r"\border\b|purchase|shopping|gift card|voucher|walmart|costco|ebay|discount"),
    (4, r"claim|reward|selected|\bcash\b|holiday|cruise|free gift|guaranteed"),
]
_RX = [(c, re.compile(r, re.I)) for c, r in KEYWORD_RULES]


def keyword_category(text):
    for c, rx in _RX:
        if rx.search(text):
            return c
    return None


def tidy(t):
    t = re.sub("�(?=\\d)", "£", str(t)).replace("�", " ")
    return re.sub(r"\s+", " ", t).strip()


def tokens(t):
    return set(preprocess(t).split())


def near_any(tok, pool):
    return any(len(tok & p) / max(len(tok | p), 1) >= NEAR_DUP for p in pool)


def main():
    raw = pd.read_csv(SRC, encoding_errors="replace")
    raw["TEXT"] = raw.TEXT.map(tidy); raw["LABEL"] = raw.LABEL.str.lower().str.strip()
    raw = raw[raw.TEXT.str.len() > 0].drop_duplicates("TEXT")

    test = pd.read_csv(C.REAL_TEST_CSV)
    test = test[test[C.CLASS_COL] > 0]                                   # keep the hand-labelled scam rows; ham is rebuilt below
    ham = raw[raw.LABEL == "ham"].sample(frac=1, random_state=C.RANDOM_STATE)
    ham_test = ham.head(REAL_TEST_HAM)
    test = pd.concat([test, pd.DataFrame({"message": ham_test.TEXT, C.CLASS_COL: 0, "source": CITATION + ", ham"})], ignore_index=True)
    test.to_csv(C.REAL_TEST_CSV, index=False)
    test_tok = [tokens(t) for t in test.message]

    rows, dropped = [], {"no category": 0, "near-copy of test": 0}
    for t in raw[raw.LABEL == "smishing"].TEXT:
        c = keyword_category(t)
        if c is None:
            dropped["no category"] += 1; continue
        if near_any(tokens(t), test_tok):
            dropped["near-copy of test"] += 1; continue
        rows.append((t, c, CITATION + ", smishing (keyword-labelled)"))
    n_ham = 0
    for t in ham.TEXT.iloc[REAL_TEST_HAM:]:
        if n_ham >= REAL_TRAIN_HAM:
            break
        if near_any(tokens(t), test_tok):
            dropped["near-copy of test"] += 1; continue
        rows.append((t, 0, CITATION + ", ham")); n_ham += 1
    tr = pd.DataFrame(rows, columns=["message", C.CLASS_COL, "source"])
    tr.to_csv(REAL_TRAIN_CSV, index=False)
    print(f"real test: {len(test)} ({(test[C.CLASS_COL] > 0).sum()} scam + {(test[C.CLASS_COL] == 0).sum()} legitimate)")
    print(f"real train: {len(tr)} ({(tr[C.CLASS_COL] > 0).sum()} scam + {(tr[C.CLASS_COL] == 0).sum()} legitimate); dropped {dropped}")
    print(tr[C.CLASS_COL].map(lambda i: C.CLASS_NAMES[i]).value_counts().to_string())


if __name__ == "__main__":
    main()
