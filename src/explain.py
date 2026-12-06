"""Prediction + interpretability (report 3.6.4): three-way verdict (scam / suspicious / legitimate),
confidence score, keyword highlighting, rule-based red flags and safety recommendations.
Any of the 3 trained algorithms can be loaded by name. Keyword influence: linear weight x TF-IDF value for
SVM / Naive Bayes; occlusion (remove the term and measure the drop in probability) for Random Forest."""
import html
import re

import joblib
import numpy as np

import config as C
from src.preprocess import clean_text, normalise_tokens, preprocess
from src.rules import red_flags

# Warning-sign categories (urgency, reward, account verification, suspicious demands ...)
CATEGORIES = {
    "Urgency": r"urgent|immediately|segera|sekarang|hari ini|within|dalam masa|final notice|expire|tamat|terhad|limited",
    "Reward / prize": r"won|win|winner|prize|lottery|tahniah|congratulations|menang|hadiah|bonus|free|percuma|cabutan",
    "Account / verification": r"verify|account|akaun|sahkan|kemaskini|update|suspend|blocked|disekat|digantung|dikunci|kyc|login|log in",
    "Sensitive info request": r"password|kata laluan|otp|tac|pin|cvv|card|kad|kad pengenalan|bank details",
    "Suspicious link": r"urltoken|http|www|bit ly|tinyurl|xyz|link|klik|click",
    "Money / payment": r"moneytoken|pay|bayar|fee|yuran|caj|transfer|pinjaman|loan|refund",
    "Authority impersonation": r"pdrm|lhdn|polis|police|mahkamah|court|waran|warrant|hmrc|bank negara|jpj|arrest",
}
_CAT = {k: re.compile(v, re.I) for k, v in CATEGORIES.items()}

ADVICE_SCAM = [
    "Do not click any link in this message.",
    "Do not share passwords, OTP/TAC, PIN or card details with anyone.",
    "Verify by contacting the organisation through its official app or hotline, not the number in the SMS.",
    "If money was lost, call the National Scam Response Centre (NSRC) at 997 and report to your bank immediately.",
    "Delete the message and block the sender.",
]
ADVICE_UNCERTAIN = [
    "The model is unsure about this message - treat it as suspicious until you have verified it.",
    "Do not click links or reply. Contact the sender through an official app, website or a number you already know.",
    "Never share OTP/TAC, passwords, PIN or card details, whoever the message claims to be from.",
    "If you are unsure, call the National Scam Response Centre (NSRC) at 997 for advice.",
]
ADVICE_LEGIT = [
    "This looks legitimate, but the model can be wrong - stay cautious.",
    "Avoid clicking links you did not expect, even in messages that look normal.",
    "Never share OTP/TAC or passwords, even with someone claiming to be from your bank.",
]


TYPE_ADVICE = {
    "Job / Part-Time Job Scam": "Real employers never ask you to pay a deposit or fee to start work, and 'easy daily income' tasks are a classic trap.",
    "Banking / Account Scam": "Banks never ask you to update details or log in through an SMS link. Open your bank's official app yourself.",
    "Parcel / Delivery Scam": "Check the tracking number in the courier's official app. Never pay 'redelivery' or 'customs' fees through an SMS link.",
    "Prize / Lottery Scam": "You cannot win a contest you never entered. Genuine prizes never require a fee to claim.",
    "Investment Scam": "Guaranteed or very high returns are a red flag. Check the company on the Securities Commission's Investor Alert List.",
    "Loan Scam": "Legitimate lenders do not charge upfront 'processing' or 'insurance' fees before releasing a loan.",
    "Government / Authority Impersonation": "Police, tax and court officers never demand money or personal details by SMS or phone. Call the agency using its official number.",
    "Payment / Refund Scam": "Do not re-enter card details from an SMS. Check payments and refunds directly in your app or bank statement.",
    "Online Shopping Scam": "Pay only inside the platform. Be wary of sellers who ask for bank transfers or to chat outside the app.",
    "Account / Identity Verification Scam": "Never reply with passwords, OTP/TAC or IC numbers. No genuine service asks for them by SMS.",
    "Family / Friend Impersonation": "Call the person on their old, saved number before sending any money. Ask a question only they can answer.",
    "Charity / Donation Scam": "Verify the charity through its official website or registered channels. Avoid transferring to personal accounts.",
    "Mobile / Telco Scam": "Check your SIM status and points in your telco's official app. Telcos do not request personal details through links.",
    "Debt / Fine Scam": "Check summonses and bills on the official portal or app (e.g. MyBayar / your provider). Do not pay through a link in an SMS.",
}


def best_model_name():
    f = C.MODEL_DIR / "best_model_name.txt"
    return f.read_text().strip() if f.exists() else "SVM"


def available_models():
    """Algorithms with a deployed model file, recommended model first."""
    best = best_model_name()
    names = [n for n in C.MODEL_NAMES if C.model_file(n).exists()]
    return sorted(names, key=lambda n: n != best)


class Detector:
    """15-class detector: class 0 = Legitimate, 1..14 = the scam categories (C.CLASS_NAMES)."""

    def __init__(self, model_name=None, vec_path=C.VECTORIZER_FILE):
        """model_name: one of config.MODEL_NAMES, or None for the recommended (selected) model."""
        best = best_model_name()
        self.name = model_name or best
        path = C.model_file(self.name)
        if not path.exists():                                   # older model folder: fall back to the selected model
            path, self.name = C.BEST_MODEL_FILE, best
        self.model = joblib.load(path)
        self.vec = joblib.load(vec_path)
        self.recommended = self.name == best
        self.inv = {i: t for t, i in self.vec.vocabulary_.items()}

    def _weights(self):
        """(n_classes, n_features) weight matrix for linear models / Naive Bayes; None for Random Forest."""
        if hasattr(self, "_w"):
            return self._w
        w, m = None, self.model
        if hasattr(m, "feature_log_prob_"):                       # Multinomial NB: class vs mean of the others
            lp = m.feature_log_prob_
            w = lp - (lp.sum(0) - lp) / (lp.shape[0] - 1)
        elif hasattr(m, "calibrated_classifiers_"):               # calibrated LinearSVC (one-vs-rest)
            ws = [cc.estimator.coef_ for cc in m.calibrated_classifiers_ if hasattr(cc.estimator, "coef_")]
            w = np.mean(ws, axis=0) if ws else None
        elif hasattr(m, "coef_"):
            w = m.coef_
        self._w = w
        return w

    @staticmethod
    def _pretty(term):
        return (term.replace("urltoken", "[link]").replace("moneytoken", "[amount]").replace("phonetoken", "[phone no.]"))

    def predict(self, text: str, top_k=8) -> dict:
        clean = preprocess(text)
        if not clean:
            raise ValueError("Message is empty after cleaning - enter a longer SMS.")
        X = self.vec.transform([clean]).tocsr()
        P = self.model.predict_proba(X)[0]
        p_scam = float(1 - P[0])
        label = int(p_scam >= 0.5)
        # verdict: three-way decision so the app does not force a yes/no when the model is unsure
        verdict = "suspicious" if C.UNCERTAIN_LOW <= p_scam < C.UNCERTAIN_HIGH else ("scam" if label else "legitimate")
        order = np.argsort(-P[1:])[:3] + 1
        top_types = [(C.CLASS_NAMES[i], round(float(P[i] / max(p_scam, 1e-9)), 3)) for i in order]
        best_type = int(order[0])
        type_conf = top_types[0][1]
        # only name a category when the model is reasonably sure which scam type it is
        scam_type = C.CLASS_NAMES[best_type] if (label and type_conf >= C.TYPE_MIN_CONF) else None
        cid = best_type if (label or verdict == "suspicious") else 0   # explain the scam side when unsure
        conf = p_scam if label else float(P[0])
        w = self._weights()
        contrib = {}
        for j, v in zip(X.indices, X.data):
            term = self.inv[j]
            if "numtoken" in term:
                continue
            if w is not None:
                score = float(w[cid][j]) * float(v)
            else:                                                   # Random Forest: occlusion on the predicted class
                X2 = X.copy(); X2[0, j] = 0
                score = float(P[cid] - self.model.predict_proba(X2)[0][cid]) if X2.nnz else 0.0
            contrib[term] = score
        ranked = sorted(contrib.items(), key=lambda kv: -kv[1])
        keywords = [(self._pretty(t), round(sc, 4)) for t, sc in ranked if sc > 1e-3][:top_k]
        cats = [k for k, rx in _CAT.items() if rx.search(clean) or rx.search(text.lower())]
        if verdict == "suspicious":
            advice = ADVICE_UNCERTAIN
        elif label:
            advice = ([TYPE_ADVICE[scam_type]] if scam_type else []) + ADVICE_SCAM
        else:
            advice = ADVICE_LEGIT
        verdict_name = {"scam": "Scam", "suspicious": "Suspicious - verify", "legitimate": "Legitimate"}[verdict]
        return dict(label=label, label_name=C.LABELS[label], verdict=verdict, verdict_name=verdict_name,
                    p_scam=round(p_scam, 4), confidence=round(conf, 4),
                    scam_type=scam_type, type_confidence=round(type_conf, 3) if label else None,
                    top_types=top_types if label or verdict == "suspicious" else [],
                    keywords=keywords, categories=cats if (label or verdict == "suspicious") else [],
                    red_flags=red_flags(text), advice=advice, model=self.name)

    @staticmethod
    def highlight_html(text: str, keywords) -> str:
        """Wrap original words that match influential terms in <mark> tags."""
        raw = {t for t, _ in keywords}
        words = {w for t in raw for w in t.replace("[link]", "urltoken").replace("[amount]", "moneytoken")
                 .replace("[phone no.]", "phonetoken").split()}
        def repl(m):
            w = m.group(0)
            core = w.strip(".,;:!?()[]\"'")
            if not core:
                return html.escape(w)
            cl = clean_text(core)
            toks = normalise_tokens(cl.split()) if cl else []
            hit = any(t in words for t in toks)
            esc = html.escape(core)
            return html.escape(w).replace(esc, f"<mark>{esc}</mark>", 1) if hit else html.escape(w)
        return re.sub(r"\S+", repl, text)
