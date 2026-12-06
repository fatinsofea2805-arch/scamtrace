"""User accounts, scan history and password reset (email OTP) for ScamTrace.

Everything is stored in a small SQLite database file next to app.py (scamtrace_users.db).
Passwords and reset codes are never stored as plain text - only salted hashes.

Email settings for the reset code go in  .streamlit/secrets.toml :

    [smtp]
    email = "yourname@gmail.com"          # the Gmail account that sends the code
    app_password = "abcd efgh ijkl mnop"  # a Gmail *App Password*, not your normal password
    # host = "smtp.gmail.com"             # optional, these are the defaults
    # port = 465
    # demo_mode = false                   # true = also show the code on screen (offline demo only)
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import smtplib
import sqlite3
import ssl
import time
from email.message import EmailMessage
from pathlib import Path

import config as C

DB_PATH = Path(getattr(C, "USERS_DB", C.ROOT / "scamtrace_users.db"))

MIN_PASSWORD = 8
OTP_DIGITS = 6
OTP_MINUTES = 10          # a code stops working after this many minutes
OTP_MAX_TRIES = 5         # wrong guesses allowed before the code is cancelled
OTP_RESEND_SECONDS = 60   # wait time before another code can be sent
PBKDF2_ROUNDS = 200_000

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ------------------------------------------------------------------ database
def _conn():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with _conn() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL,
                email      TEXT NOT NULL UNIQUE,
                pw_hash    TEXT NOT NULL,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS analyses (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                message    TEXT NOT NULL,
                label      INTEGER NOT NULL,
                confidence REAL NOT NULL,
                verdict    TEXT,
                category   TEXT DEFAULT '',
                keywords   TEXT DEFAULT '[]',
                model      TEXT DEFAULT '',
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS password_resets (
                email      TEXT PRIMARY KEY,
                code_hash  TEXT NOT NULL,
                expires_at REAL NOT NULL,
                attempts   INTEGER NOT NULL DEFAULT 0,
                sent_at    REAL NOT NULL
            );
            """
        )


# ------------------------------------------------------------------ helpers
def _clean_email(email):
    return (email or "").strip().lower()


def _check_email(email):
    if not EMAIL_RE.match(email):
        raise ValueError("Please enter a valid email address.")


def _check_password(password):
    if len(password or "") < MIN_PASSWORD:
        raise ValueError(f"Password must be at least {MIN_PASSWORD} characters.")


def _hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ROUNDS)
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt.hex()}${digest.hex()}"


def _verify_password(password, stored):
    try:
        _, rounds, salt, digest = stored.split("$")
        test = hashlib.pbkdf2_hmac("sha256", (password or "").encode(), bytes.fromhex(salt), int(rounds))
        return hmac.compare_digest(test.hex(), digest)
    except (ValueError, AttributeError):
        return False


def _hash_code(email, code):
    return hashlib.sha256(f"{email}:{code}".encode()).hexdigest()


def mask_email(email):
    """a***@gmail.com - shown on screen so the user knows where the code went."""
    name, _, domain = _clean_email(email).partition("@")
    return f"{name[:1]}***@{domain}" if domain else email


# ------------------------------------------------------------------ accounts
def register(name, email, password):
    name, email = (name or "").strip(), _clean_email(email)
    if not name:
        raise ValueError("Please enter your full name.")
    _check_email(email)
    _check_password(password)
    try:
        with _conn() as con:
            con.execute(
                "INSERT INTO users (name, email, pw_hash, created_at) VALUES (?, ?, ?, ?)",
                (name, email, _hash_password(password), time.time()),
            )
    except sqlite3.IntegrityError:
        raise ValueError("An account with this email already exists.") from None


def login(email, password):
    email = _clean_email(email)
    with _conn() as con:
        row = con.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not row or not _verify_password(password, row["pw_hash"]):
        raise ValueError("Invalid email or password.")
    return {"id": row["id"], "name": row["name"], "email": row["email"]}


def change_password(user_id, current_password, new_password):
    """Logged-in user changes their own password (needs the current one)."""
    with _conn() as con:
        row = con.execute("SELECT pw_hash FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row or not _verify_password(current_password, row["pw_hash"]):
        raise ValueError("Your current password is incorrect.")
    _check_password(new_password)
    if _verify_password(new_password, row["pw_hash"]):
        raise ValueError("The new password must be different from the current one.")
    with _conn() as con:
        con.execute("UPDATE users SET pw_hash = ? WHERE id = ?", (_hash_password(new_password), user_id))


# ------------------------------------------------------------------ forgot password (email OTP)
def _smtp_settings():
    cfg = {}
    try:
        import streamlit as st
        cfg = dict(st.secrets.get("smtp", {}))
    except Exception:  # no secrets.toml - fall back to environment variables
        pass
    demo = cfg.get("demo_mode", os.getenv("OTP_DEMO_MODE", "false"))
    return {
        "email": cfg.get("email") or os.getenv("SMTP_EMAIL", ""),
        "password": cfg.get("app_password") or os.getenv("SMTP_APP_PASSWORD", ""),
        "host": cfg.get("host") or os.getenv("SMTP_HOST", "smtp.gmail.com"),
        "port": int(cfg.get("port") or os.getenv("SMTP_PORT", 465)),
        "demo": str(demo).lower() in ("1", "true", "yes"),
    }


def _send_code_email(cfg, to_email, name, code):
    msg = EmailMessage()
    msg["Subject"] = f"ScamTrace password reset code: {code}"
    msg["From"] = f"ScamTrace <{cfg['email']}>"
    msg["To"] = to_email
    msg.set_content(
        f"Hi {name},\n\n"
        f"Your ScamTrace password reset code is: {code}\n\n"
        f"It expires in {OTP_MINUTES} minutes. Enter it on the Reset Password screen.\n\n"
        "If you did not ask to reset your password, you can ignore this email - your password will not change.\n"
        "ScamTrace will never ask you for this code by phone, SMS or WhatsApp.\n"
    )
    msg.add_alternative(
        f"""<div style="font-family:Arial,sans-serif;max-width:460px;margin:auto;padding:24px;
                 border-radius:14px;background:#0f1630;color:#e8ecff">
              <h2 style="margin:0 0 8px;color:#00e5ff">ScamTrace</h2>
              <p>Hi {name},</p>
              <p>Your password reset code is:</p>
              <p style="font-size:32px;font-weight:bold;letter-spacing:8px;margin:12px 0;color:#ffffff">{code}</p>
              <p>It expires in <b>{OTP_MINUTES} minutes</b>.</p>
              <p style="color:#9aa6c4;font-size:13px">If you did not ask to reset your password, ignore this email.
                 ScamTrace will never ask you for this code by phone, SMS or WhatsApp.</p>
            </div>""",
        subtype="html",
    )
    context = ssl.create_default_context()
    if cfg["port"] == 465:
        with smtplib.SMTP_SSL(cfg["host"], cfg["port"], context=context, timeout=20) as server:
            server.login(cfg["email"], cfg["password"])
            server.send_message(msg)
    else:
        with smtplib.SMTP(cfg["host"], cfg["port"], timeout=20) as server:
            if server.has_extn("starttls"):
                server.starttls(context=context)
            if cfg["password"] and server.has_extn("auth"):
                server.login(cfg["email"], cfg["password"])
            server.send_message(msg)


def request_password_reset(email):
    """Send a 6-digit code to the email.

    Returns the code only when demo_mode is on (for an offline demo), otherwise None.
    For safety it does not say whether the email has an account.
    """
    email = _clean_email(email)
    _check_email(email)
    now = time.time()
    with _conn() as con:
        last = con.execute("SELECT sent_at FROM password_resets WHERE email = ?", (email,)).fetchone()
        user = con.execute("SELECT name FROM users WHERE email = ?", (email,)).fetchone()
    if last and now - last["sent_at"] < OTP_RESEND_SECONDS:
        wait = int(OTP_RESEND_SECONDS - (now - last["sent_at"])) + 1
        raise ValueError(f"Please wait {wait} seconds before asking for another code.")
    if not user:
        return None  # same message on screen as for a real account

    cfg = _smtp_settings()
    if not (cfg["email"] and cfg["password"]) and not cfg["demo"]:
        raise ValueError("Password reset by email is not set up yet. "
                         "Please ask the administrator to add the email settings.")

    code = f"{secrets.randbelow(10 ** OTP_DIGITS):0{OTP_DIGITS}d}"
    with _conn() as con:
        con.execute(
            "INSERT OR REPLACE INTO password_resets (email, code_hash, expires_at, attempts, sent_at) "
            "VALUES (?, ?, ?, 0, ?)",
            (email, _hash_code(email, code), now + OTP_MINUTES * 60, now),
        )
    if cfg["email"] and cfg["password"]:
        try:
            _send_code_email(cfg, email, user["name"], code)
        except (smtplib.SMTPException, OSError):
            with _conn() as con:
                con.execute("DELETE FROM password_resets WHERE email = ?", (email,))
            raise ValueError("We couldn't send the email right now. "
                             "Check your internet connection and try again.") from None
    return code if cfg["demo"] else None


def verify_reset_code(email, code):
    """Step 2: check the emailed code (wrong guesses are counted). Raises ValueError if it is wrong."""
    email, code = _clean_email(email), (code or "").strip().replace(" ", "")
    if not re.fullmatch(rf"\d{{{OTP_DIGITS}}}", code):
        raise ValueError(f"Please enter the {OTP_DIGITS}-digit code from your email.")
    with _conn() as con:
        row = con.execute("SELECT * FROM password_resets WHERE email = ?", (email,)).fetchone()
    if not row or time.time() > row["expires_at"]:
        raise ValueError("This code has expired or is not valid. Please ask for a new code.")
    if row["attempts"] >= OTP_MAX_TRIES:
        with _conn() as con:
            con.execute("DELETE FROM password_resets WHERE email = ?", (email,))
        raise ValueError("Too many wrong attempts. Please ask for a new code.")
    if not hmac.compare_digest(_hash_code(email, code), row["code_hash"]):
        left = OTP_MAX_TRIES - row["attempts"] - 1
        with _conn() as con:
            if left <= 0:
                con.execute("DELETE FROM password_resets WHERE email = ?", (email,))
            else:
                con.execute("UPDATE password_resets SET attempts = attempts + 1 WHERE email = ?", (email,))
        if left <= 0:
            raise ValueError("Too many wrong attempts. Please ask for a new code.")
        raise ValueError(f"Incorrect code. You have {left} attempt{'s' if left != 1 else ''} left.")
    return True


def reset_password(email, code, new_password):
    """Step 3: set the new password (the code is checked again, then used up)."""
    _check_password(new_password)
    verify_reset_code(email, code)
    email = _clean_email(email)
    with _conn() as con:
        updated = con.execute("UPDATE users SET pw_hash = ? WHERE email = ?",
                              (_hash_password(new_password), email)).rowcount
        con.execute("DELETE FROM password_resets WHERE email = ?", (email,))
    if not updated:
        raise ValueError("This code has expired or is not valid. Please ask for a new code.")


# ------------------------------------------------------------------ scan history
def save_analysis(user_id, message, r):
    label = int(r.get("label", 0))
    keywords = [k[0] if isinstance(k, (list, tuple)) else str(k) for k in r.get("keywords", [])]
    with _conn() as con:
        con.execute(
            "INSERT INTO analyses (user_id, message, label, confidence, verdict, category, keywords, model, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, message, label, float(r.get("confidence", 0)),
             r.get("verdict") or ("scam" if label else "legitimate"),
             r.get("scam_type") or "", json.dumps(keywords), r.get("model", ""), time.time()),
        )


def history(user_id):
    with _conn() as con:
        rows = con.execute("SELECT * FROM analyses WHERE user_id = ? ORDER BY created_at DESC, id DESC",
                           (user_id,)).fetchall()
    out = []
    for row in rows:
        item = dict(row)
        try:
            item["keywords"] = json.loads(item.get("keywords") or "[]")
        except ValueError:
            item["keywords"] = []
        out.append(item)
    return out


def delete_record(user_id, record_id):
    with _conn() as con:
        con.execute("DELETE FROM analyses WHERE id = ? AND user_id = ?", (record_id, user_id))


def clear_history(user_id):
    with _conn() as con:
        con.execute("DELETE FROM analyses WHERE user_id = ?", (user_id,))