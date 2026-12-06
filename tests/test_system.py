"""Run:  python -m pytest tests -q   (or: python tests/test_system.py)"""
import sqlite3, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C
from src import auth
from src.explain import Detector, available_models, best_model_name
from src.preprocess import preprocess
from src.rules import red_flags
from src.scam_generator import generate_class

_DET = None


def det():
    global _DET
    _DET = _DET or Detector()
    return _DET


# One clear, hand-written Malaysian example per scam category (not produced by the generator).
SCAM_EXAMPLES = {
    "Job / Part-Time Job Scam": "Kerja sambilan dari rumah! Gaji RM250 sehari hanya like video. WhatsApp kami di 012-3456789 untuk mula.",
    "Banking / Account Scam": "CIMB: Your account has been suspended due to unusual activity. Log in at http://cimb-secure.xyz/k3 to restore access.",
    "Parcel / Delivery Scam": "J&T: Your parcel could not be delivered. Pay the RM2.50 redelivery fee at jnt-track.top/a1 within 24 hours.",
    "Prize / Lottery Scam": "Tahniah! Nombor anda menang RM10,000 dalam cabutan bertuah Shopee. Tuntut hadiah di shopee-hadiah.xyz",
    "Investment Scam": "Invest RM500 today and get guaranteed 30% profit in 7 days. Join our Telegram VIP group now.",
    "Loan Scam": "Pinjaman segera RM20,000 diluluskan tanpa semakan kredit. Bayar yuran proses RM300 dahulu untuk keluarkan dana.",
    "Government / Authority Impersonation": "PDRM NOTICE: an arrest warrant has been issued under your name. Call officer Ahmad at 013-2223344 immediately.",
    "Payment / Refund Scam": "You are eligible for a refund of RM89 from Touch 'n Go due to a billing error. Claim it at tng-refund.info/x9",
    "Online Shopping Scam": "Seller here: I can give you extra discount if you pay by bank transfer outside the Carousell app.",
    "Account / Identity Verification Scam": "Your Facebook account will be deleted. Reply with your password and the OTP code you receive.",
    "Family / Friend Impersonation": "Hi mum, this is my new number. My phone fell in the water. Can you transfer RM800 to this account today?",
    "Charity / Donation Scam": "Flood victims have lost everything. Donate now to Flood Victims Fund at banjir-derma.online/d2",
    "Mobile / Telco Scam": "Celcom: your SIM card will be suspended in 24 hours due to incomplete registration. Verify at celcom-sim.cc/r",
    "Debt / Fine Scam": "JPJ: you have 3 unpaid summonses totalling RM450. Pay at jpj-saman.xyz/p today to remove the blacklist.",
}
LEGIT_EXAMPLES = [
    "Your Maybank OTP is 203120. It is valid for 5 minutes. Do not share it with anyone.",
    "Mak, sy balik lewat malam ni. Jgn tunggu makan ya.",
    "Meeting moved to 3pm in room 12. Please bring your laptop.",
    "Your parcel MY123456789 will be delivered today between 2pm and 5pm.",
    # v4: these two were false alarms before the courier / promotion messages were added
    "Shopee Express: Your parcel SPX123456789 is out for delivery today. Please keep your phone reachable.",
    "Watsons: Enjoy 20% off all skincare this weekend in store. Reply STOP to unsubscribe.",
]


def test_preprocess_masking():
    out = preprocess("Pay RM17,206 now: http://bit.ly/a call 012-3717864 sy nk x dpt")
    assert "urltoken" in out and "moneytoken" in out and "phonetoken" in out
    assert "nak" in out and "tak" in out and "dapat" in out


def test_scam_examples_detected():
    """Stage 1 (scam vs legitimate) must catch every clear example. The category is reported, not asserted,
    because category accuracy is known to be imperfect (see README)."""
    hits = 0
    for true_type, msg in SCAM_EXAMPLES.items():
        r = det().predict(msg)
        assert r["verdict"] in ("scam", "suspicious"), (true_type, r["p_scam"], msg)
        assert 0 <= r["p_scam"] <= 1 and r["advice"]
        hits += r["scam_type"] == true_type
    print(f"  category correct on {hits}/{len(SCAM_EXAMPLES)} hand-written examples")
    assert hits >= len(SCAM_EXAMPLES) // 2


def test_legitimate_examples():
    for msg in LEGIT_EXAMPLES:
        r = det().predict(msg)
        assert r["verdict"] == "legitimate", (r["p_scam"], msg)
        assert r["scam_type"] is None


def test_verdict_bands_consistent():
    for msg in list(SCAM_EXAMPLES.values()) + LEGIT_EXAMPLES:
        r = det().predict(msg)
        p = r["p_scam"]
        expected = "suspicious" if C.UNCERTAIN_LOW <= p < C.UNCERTAIN_HIGH else ("scam" if p >= 0.5 else "legitimate")
        assert r["verdict"] == expected
        if r["scam_type"]:
            assert r["type_confidence"] >= C.TYPE_MIN_CONF


def test_red_flags():
    f = red_flags("NOTIS MAYBANK: Akaun anda telah disekat. Sahkan segera di http://maybank-verify.xyz/ab12 dalam 24 jam.")
    assert any("Look-alike" in x for x in f)
    assert red_flags("Your Maybank OTP is 203120. Do not share it with anyone.") == []      # genuine OTP warning
    assert any("OTP" in x for x in red_flags("Reply with your password and the OTP code you receive."))
    assert any("Shortened" in x for x in red_flags("Track your parcel at bit.ly/3xYz"))


def test_generator_no_empty_brand():
    rows = generate_class(11, 500, False, 42, preprocess)          # Family / Friend has no brand pool
    assert not any("[]" in r[0] or r[0].rstrip().endswith("-") for r in rows)


def test_all_three_algorithms_selectable():
    names = available_models()
    assert sorted(names) == sorted(C.MODEL_NAMES), names
    assert names[0] == best_model_name()                     # recommended model listed first
    scam = SCAM_EXAMPLES["Banking / Account Scam"]
    for n in names:
        d = Detector(n)
        assert d.name == n
        r = d.predict(scam)
        assert r["model"] == n and r["verdict"] in ("scam", "suspicious"), (n, r["p_scam"])
        assert r["keywords"], n                               # every algorithm gives an explanation


def test_empty_message_rejected():
    try:
        det().predict("   !!! ")
        assert False
    except ValueError:
        pass


def test_auth_isolation_and_hashing():
    C.DB_PATH = Path(tempfile.mkdtemp()) / "t.db"
    auth.init_db()
    a = auth.register("Alice A", "a@x.com", "password-A1")
    b = auth.register("Bob B", "b@x.com", "password-B1")
    r = {"label": 1, "confidence": 0.9, "keywords": [("urgent", 1.0)], "verdict": "scam", "model": "Random Forest"}
    auth.save_analysis(a["id"], "msg of alice", r)
    assert len(auth.history(a["id"])) == 1 and auth.history(b["id"]) == []
    assert auth.history(a["id"])[0]["verdict"] == "scam"
    assert auth.history(a["id"])[0]["model"] == "Random Forest"
    rid = auth.history(a["id"])[0]["id"]
    auth.delete_record(b["id"], rid)                      # Bob cannot delete Alice's record
    assert len(auth.history(a["id"])) == 1
    auth.clear_history(a["id"]); assert auth.history(a["id"]) == []
    raw = sqlite3.connect(C.DB_PATH).execute("select pw_hash from users").fetchall()
    assert all(b"password" not in bytes(x[0]) for x in raw)
    try:
        auth.login("a@x.com", "wrong-pass"); assert False
    except ValueError:
        pass
    assert auth.login("A@X.com", "password-A1")["id"] == a["id"]


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("PASS", n)
