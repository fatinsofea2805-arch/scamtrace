"""SMS Scam Detection System - cybersecurity-themed web interface.

Run:  python -m streamlit run app.py
"""
import datetime as dt
import html as html_lib
import json
import time
from collections import Counter

import pandas as pd
import streamlit as st

import config as C
from src import auth, ui
from src.explain import Detector, available_models, best_model_name

st.set_page_config(page_title="ScamTrace", page_icon="🛡️", layout="wide")
auth.init_db()
ui.inject()
app_css = C.ROOT / "app.css"
if app_css.is_file():
    ui.html(f"<style>{app_css.read_text(encoding='utf-8')}</style>")

DEMO_SMS = "NOTIS MAYBANK: Akaun anda telah disekat. Sahkan segera di http://maybank-verify.xyz/ab12 dalam 24 jam."


@st.cache_resource(show_spinner="Loading model...")
def get_detector(name=None):
    return Detector(name)


def model_label(name):
    return f"{name}  ★ recommended" if name == best_model_name() else name


VERDICT_STYLE = {"scam": ("scam", "🚨", "#ff3b5c", "SCAM DETECTED"), "suspicious": ("warn", "⚠️", "#ffc857", "SUSPICIOUS - VERIFY"),
                 "legitimate": ("ok", "✅", "#00ff9d", "LOOKS LEGITIMATE")}


def result_label(row):
    """Readable result for a saved history row (older rows have no verdict column value)."""
    if row.get("verdict") == "suspicious":
        return "Suspicious - verify"
    if row["label"]:
        return row.get("category") or "Scam (type unclear)"
    return "Legitimate"


@st.cache_data
def dataset_stats():
    try:
        return json.loads(C.SUMMARY_JSON.read_text())
    except (OSError, ValueError):
        return {}


def go(page):
    """Button callback: jump to a page via the sidebar radio."""
    st.session_state["nav_user" if st.session_state.get("user") else "nav_pub"] = page


# ------------------------------------------------------------------ home
def typed_title(text, start=0, gradient=False):
    words = []
    index = 0
    length = len(text.replace(" ", ""))

    for word in text.split():
        letters = []
        for letter in word:
            delay = 250 + (start + index) * 70
            style = f"--type-at:{delay / 70:.2f}%"
            if gradient:
                progress = index / max(length - 1, 1)
                green = round(229 + (255 - 229) * progress)
                blue = round(255 + (157 - 255) * progress)
                style += f";color:rgb(0,{green},{blue})"
            letters.append(f'<span class="type-letter" style="{style}">{letter}</span>')
            index += 1
        words.append(f'<span class="type-word">{"".join(letters)}</span>')

    return " ".join(words)


def page_home(user=None):
    det = get_detector()
    ui.html('<div class="ticker"><div>' + " &nbsp;•&nbsp; ".join(
        f"<b>{t}</b>" for t in ["PHISHING LINKS", "OTP / TAC THEFT", "FAKE PRIZES", "BANK IMPERSONATION", "FAKE AUTHORITY NOTICES",
                                "LOAN SCAMS", "ENGLISH + BAHASA MELAYU", "EXPLAINABLE AI"] * 2) + "</div></div>")

    left, right = st.columns([1.1, 1], gap="large")
    with left:
        who = f"Welcome back, {user['name'].split()[0]}." if user else "Machine Learning + NLP for user safety"
        ui.html(f'<div class="hero"><p class="grad"><strong>ScamTrace</strong></p><span class="pill"><i></i>{who}</span>'
                '<h1 class="typing-title" aria-label="Detect SMS scams before they strike.">'
                '<span aria-hidden="true">'
                f'{typed_title("Detect SMS scams")} '
                f'{typed_title("before they strike.", start=14, gradient=True)}'
                '<span class="cur"></span></span></h1>'
                '<p>Paste any suspicious text message in English or Bahasa Melayu. Our trained classifier flags scams, '
                'shows how confident it is, highlights the exact words that raised the alarm and tells you what to do next.</p></div>')
        b1, b2, _ = st.columns([1.2, 1.2, 1])
        if user:
            b1.button("🔍 Scan an SMS", type="primary", on_click=go, args=("Scan SMS",), use_container_width=True)
            b2.button("📊 Dashboard", on_click=go, args=("Dashboard",), use_container_width=True)
        else:
            b1.button("🚀 Get started", type="primary", on_click=go, args=("Access Portal",), use_container_width=True)
            b2.button("🔐 Log in", on_click=go, args=("Access Portal",), use_container_width=True)
    with right:
        r = det.predict(DEMO_SMS)
        _, icon, col, name = VERDICT_STYLE[r["verdict"]]
        chips = "".join(
            f'<span class="chip">{c}</span>'
            for c in ([r["scam_type"]] if r["scam_type"] else []) + r["categories"]
        )
        sample_link = "http://maybank-verify.xyz/ab12"
        demo_message_html = det.highlight_html(DEMO_SMS, r["keywords"])
        link_button = (
            '<button type="button" class="demo-link-trigger" '
            'aria-controls="demo-link-note" aria-expanded="false">'
            f'{sample_link}</button>'
        )
        marked_link = f"<mark>{sample_link}</mark>"
        if marked_link in demo_message_html:
            demo_message_html = demo_message_html.replace(marked_link, link_button, 1)
        else:
            demo_message_html = demo_message_html.replace(sample_link, link_button, 1)

        ui.html(
            '<div class="term"><div class="term-bar">'
            '<i></i><i></i><i></i>live_scan.session</div>'
            '<div class="term-body"><div class="scan"></div>'
            '<div class="dim">$ analyse --incoming-sms</div>'
            f'<div class="msg">{demo_message_html}</div>'
            '<div class="demo-link-note" id="demo-link-note" hidden>'
            '<strong>🔗 Suspicious link</strong>'
            '<div>Alamat pautan menyerupai nama bank. '
            'Semak melalui aplikasi atau laman rasmi bank.</div>'
            '</div>' 
            '<div style="display:flex;gap:18px;align-items:center;margin-top:14px">'
            f'{ui.gauge(r["confidence"] * 100, col)}'
            f'<div><div style="color:{col};font-family:Orbitron;'
            f'font-weight:800;font-size:1.3rem">{icon} {name}</div>'
            f'<div class="dim" style="margin:4px 0">'
            f'model: {r["model"]} · real prediction</div>{chips}'
            '</div></div></div></div>'
        )

    app_js = C.ROOT / "app.js"
    if app_js.is_file():
        script = app_js.read_text(encoding="utf-8")
        st.html(f"<script>{script}</script>", unsafe_allow_javascript=True)

    ds = dataset_stats()
    ui.html('<div class="grid g4" style="margin-top:26px">'
            f'<div class="card stat"><b>{ds.get("total_messages", 0):,}</b><span>SYNTHETIC TRAINING MSGS</span></div>'
            f'<div class="card stat"><b>{len(C.CLASS_NAMES)}</b><span>CLASSES · LEGIT + 14 SCAM TYPES</span></div>'
            f'<div class="card stat"><b>{len(C.MODEL_NAMES)}</b><span>ML ALGORITHMS COMPARED</span></div>'
            '<div class="card stat"><b>EN · BM</b><span>+ CODE-MIXED MESSAGES</span></div></div>')

    ui.html('<div class="sec">Threat signals we look for</div><div class="sub">Seven classic warning signs, detected in every message.</div>'
            '<div class="grid g4">' + "".join(f'<div class="card"><div class="ic">{i}</div><h4>{t}</h4><p>{d}</p></div>' for i, t, d in [
                ("⏱️", "Urgency", "Pressure to act immediately or lose access."),
                ("🎁", "Reward / prize", "Unexpected winnings, bonuses and free gifts."),
                ("🔐", "Account / verification", "Fake suspension or 'verify now' notices."),
                ("🔑", "Sensitive info", "Requests for OTP/TAC, PIN, password or card."),
                ("🔗", "Suspicious link", "Shortened or lookalike URLs."),
                ("💸", "Money / payment", "Fees, transfers, refunds and loan offers."),
                ("🏛️", "Authority impersonation", "Fake police, court, tax or bank notices."),
                ("🧠", "Explainable AI", "Every verdict comes with its evidence.")]) + "</div>")

    with st.container(key="scam_guide_cta"):
        st.button(
            "View Scam Guide  →",
            icon=":material/menu_book:",
            on_click=go,
            args=("Scam Guide",),
        )

    ui.html(
        '<div class="sec">How it works</div>'
        '<div class="sub">From raw text to an explained verdict in milliseconds.</div>'
        '<div class="flow">'
        + "".join(
            f'<div class="card"><div class="ic">{icon}</div>'
            f'<h4>{title}</h4><p>{description}</p></div>'
            for icon, title, description in [
                ("📩", "Input", "Paste an SMS in English or Malay."),
                ("🧹", "Preprocess", "Clean, tokenise, normalise slang, mask links & numbers."),
                ("📐", "TF-IDF", "Convert words and word pairs into features."),
                ("🤖", "Classify", f"{det.name} model predicts scam or legitimate."),
                ("💡", "Explain", "Confidence, keywords and safety advice."),
            ]
        )
        + "</div>"
    )
    scenario_video = C.ROOT / "scam_scenario.mp4"
    if scenario_video.is_file():
        with st.expander("▶ Watch scam scenario · 25 sec"):
            st.video(str(scenario_video))
    ui.html(
        '<div class="sec">Model lab</div>'
        '<div class="sub">Macro-F1 across all 15 classes on '
        '<b>unseen message templates</b> (the strictest test). '
        'Scores on seen templates are 100% for every model, '
        'so this is the honest number.</div>'
    )

    if C.METRICS_CSV.exists():
        m = pd.read_csv(C.METRICS_CSV)
        ui.html(
            '<div class="card">'
            + ui.bars(list(zip(m.model, m.f1_unseen_templates)))
            + '</div>'
        )

    ui.html(
        '<div class="alert"><b>🚨 Already clicked or sent money?</b> '
        'Call the National Scam Response Centre (NSRC) on <b>997</b> '
        'and contact your bank immediately. Never share OTP/TAC, PIN '
        'or passwords with anyone.</div>'
              '<div class="foot">FYP Project · Nurfatin Sofea binti Juanda Ruha · UiTM</div>'
    )


# ------------------------------------------------------------------ login / register
def shield_art():
    g = "stroke='url(#g)'"
    return ("<svg viewBox='0 0 520 340' width='100%' style='max-width:460px;display:block;margin:0 auto'><defs>"
            "<linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#00e5ff'/><stop offset='1' stop-color='#00ff9d'/></linearGradient>"
            "<radialGradient id='r'><stop offset='0' stop-color='#00e5ff' stop-opacity='.35'/><stop offset='1' stop-color='#00e5ff' stop-opacity='0'/></radialGradient></defs>"
            "<circle cx='260' cy='160' r='170' fill='url(#r)'/>"
            "<g stroke='#00c8e6' stroke-width='2' fill='none'><path d='M30 110H110L140 140H175'/><path d='M20 190H100L130 215H175'/>"
            "<path d='M490 110H410L380 140H345'/><path d='M500 190H420L390 215H345'/></g>"
            "<g fill='#00e5ff'><circle cx='30' cy='110' r='5'/><circle cx='20' cy='190' r='5'/><circle cx='490' cy='110' r='5'/><circle cx='500' cy='190' r='5'/></g>"
            "<g class='glowring' fill='none' stroke='#00e5ff'><ellipse cx='260' cy='305' rx='135' ry='24' stroke-width='2'/><ellipse cx='260' cy='305' rx='100' ry='16' stroke-width='1.5' opacity='.7'/></g>"
            f"<g class='fl'><path d='M260 18 355 55V150C355 215 315 262 260 288 205 262 165 215 165 150V55Z' fill='rgba(0,229,255,.14)' {g} stroke-width='4'/>"
            "<path d='M260 40 335 68V148C335 200 305 240 260 262 215 240 185 200 185 148V68Z' fill='none' stroke='#00e5ff' stroke-width='1.5' opacity='.45'/>"
            f"<path d='M212 150 247 186 310 118' fill='none' {g} stroke-width='20' stroke-linecap='round' stroke-linejoin='round'/></g></svg>")
PORTAL_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
@property --pt-angle { syntax: '\\3C angle\\3E'; /* angle type, escaped */ initial-value: 0deg; inherits: false; }

:root {
  --pt-bg: #0a0f1f; --pt-card: rgba(16, 22, 42, .78); --pt-field: rgba(255, 255, 255, .05);
  --pt-text: #eef2ff; --pt-muted: #9aa6c4;
  --pt-c1: #00e5ff; --pt-c2: #8b5cf6; --pt-c3: #ff4fa3;
  --pt-grad: linear-gradient(120deg, var(--pt-c1), var(--pt-c2), var(--pt-c3));
}

/* dark navy background with small twinkling stars (only while the login page is open) */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background:
    radial-gradient(1.5px 1.5px at 12% 18%, #fff9, transparent), radial-gradient(1px 1px at 32% 72%, #fff8, transparent),
    radial-gradient(1.5px 1.5px at 58% 12%, #fff7, transparent), radial-gradient(1px 1px at 78% 64%, #fff9, transparent),
    radial-gradient(1px 1px at 88% 30%, #fff8, transparent), radial-gradient(1.5px 1.5px at 44% 90%, #fff6, transparent),
    radial-gradient(1px 1px at 22% 48%, #fff7, transparent), radial-gradient(1px 1px at 66% 44%, #fff5, transparent),
    radial-gradient(ellipse at top, #141b3a 0%, var(--pt-bg) 60%) !important;
}
[data-testid="stHeader"] { background: transparent !important; }

/* ---------- moving colour glows ---------- */
.portal-glows { position: fixed; inset: 0; overflow: hidden; pointer-events: none; z-index: 0; }
.portal-glows i { position: absolute; }
/* themed elements sit inside the login area and are placed beside the card */
.stApp .st-key-portal_scene { position: relative !important; container-type: inline-size; container-name: portal; }
.stApp .st-key-portal_scene *:has(.portal-fx) { position: static !important; transform: none !important; }
.portal-fx { position: absolute; inset: 0; pointer-events: none; z-index: 0; }
.portal-fx > * { position: absolute; pointer-events: none; }
.portal-glows .glow { width: 460px; height: 460px; border-radius: 50%; filter: blur(90px); opacity: .45; animation: ptDrift 18s ease-in-out infinite alternate; }
.portal-glows .glow.a { background: var(--pt-c1); top: -12%; left: 34%; }
.portal-glows .glow.b { background: var(--pt-c2); bottom: -18%; right: 4%; animation-delay: -6s; }
.portal-glows .glow.c { background: var(--pt-c3); top: 38%; left: 46%; width: 320px; height: 320px; opacity: .25; animation-delay: -12s; }
@keyframes ptDrift { 50% { transform: translate(80px, 40px) scale(1.15); } 100% { transform: translate(-40px, 70px) scale(.9); } }

/* ---------- themed 3D elements (they show what ScamTrace does) ---------- */
/* centred in the free space left / right of the 400px card (cqw = 1% of the login area width) */
.portal-fx { --sms: 220px; --radar: 150px; --shield: 110px; }
.portal-fx .sms.scam { left: calc(25cqw - 100px - var(--sms) / 2); }
.portal-fx .radar { left: calc(25cqw - 100px - var(--radar) / 2); }
.portal-fx .shield-wrap { right: calc(25cqw - 100px - var(--shield) / 2); }
.portal-fx .sms.safe { right: calc(25cqw - 100px - var(--sms) / 2); }

/* 1. SMS bubbles being scanned: one scam, one safe */
.portal-fx .sms {
  width: var(--sms); padding: 12px 14px 12px; border-radius: 16px 16px 16px 4px;
  background: rgba(20, 28, 54, .72); backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
  border: 1px solid rgba(255, 255, 255, .1); color: #dfe6ff; font: 500 .74rem/1.45 'Poppins', sans-serif;
  box-shadow: 0 24px 50px rgba(0, 0, 0, .45); overflow: hidden;
}
.portal-fx .sms small { display: block; margin-bottom: 4px; color: #8f9bbd; font-size: .64rem; letter-spacing: .3px; }
.portal-fx .sms u { color: #ffc857; text-decoration-color: #ffc85799; white-space: nowrap; }
.portal-fx .sms b {
  display: inline-block; margin-top: 8px; padding: 3px 9px; border-radius: 20px;
  font-size: .64rem; font-weight: 700; letter-spacing: .5px;
}
.portal-fx .sms.scam { top: 8%; border-color: rgba(255, 59, 92, .55);
  animation: ptCardL 8s ease-in-out infinite, ptDanger 2.4s ease-in-out infinite; }
.portal-fx .sms.scam b { background: rgba(255, 59, 92, .18); color: #ff6b84; border: 1px solid rgba(255, 59, 92, .5); }
.portal-fx .sms.safe { bottom: 8%; border-radius: 16px 16px 4px 16px; border-color: rgba(0, 255, 157, .45);
  animation: ptCardR 9s ease-in-out infinite; }
.portal-fx .sms.safe b { background: rgba(0, 255, 157, .14); color: #3dffb0; border: 1px solid rgba(0, 255, 157, .45); }
/* scanning beam that sweeps over the message */
.portal-fx .sms::after {
  content: ""; position: absolute; left: 0; right: 0; top: -30%; height: 30%;
  background: linear-gradient(180deg, transparent, rgba(0, 229, 255, .28), transparent);
  border-bottom: 1px solid rgba(0, 229, 255, .8); animation: ptBeam 3s ease-in-out infinite;
}
.portal-fx .sms.safe::after { animation-delay: -1.5s; }
@keyframes ptBeam { 0% { top: -30%; } 60%, 100% { top: 110%; } }
@keyframes ptCardL { 0%, 100% { transform: perspective(800px) rotateY(16deg) rotateX(4deg) translateY(0); }
                     50% { transform: perspective(800px) rotateY(10deg) rotateX(-2deg) translateY(-14px); } }
@keyframes ptCardR { 0%, 100% { transform: perspective(800px) rotateY(-16deg) rotateX(4deg) translateY(0); }
                     50% { transform: perspective(800px) rotateY(-10deg) rotateX(-2deg) translateY(-14px); } }
@keyframes ptDanger { 50% { box-shadow: 0 24px 50px rgba(0, 0, 0, .45), 0 0 26px rgba(255, 59, 92, .45); } }

/* 2. 3D security shield that turns slowly */
.portal-fx .shield-wrap { top: 8%; width: var(--shield); height: calc(var(--shield) * 1.15); perspective: 600px;
  filter: drop-shadow(0 0 22px rgba(0, 229, 255, .45)); animation: ptFloat 7s ease-in-out infinite; }
.portal-fx .shield { position: relative; width: 100%; height: 100%; transform-style: preserve-3d; animation: ptTurn 8s ease-in-out infinite; }
.portal-fx .shield::before, .portal-fx .shield::after { content: ""; position: absolute; inset: 0; }
.portal-fx .shield::before {
  background: radial-gradient(circle at 30% 20%, #ffffff88 0, transparent 30%), linear-gradient(150deg, var(--pt-c1), var(--pt-c2) 70%, #3b2378);
  -webkit-mask: __SHIELD__ center / contain no-repeat; mask: __SHIELD__ center / contain no-repeat;
}
.portal-fx .shield::after {
  inset: 28%; background: #fff; transform: translateZ(18px);
  -webkit-mask: __CHECK__ center / contain no-repeat; mask: __CHECK__ center / contain no-repeat;
}
@keyframes ptTurn { 0%, 100% { transform: rotateY(-28deg) rotateX(6deg); } 50% { transform: rotateY(28deg) rotateX(-4deg); } }
@keyframes ptFloat { 50% { transform: translateY(-16px); } }

/* 3. radar that keeps scanning */
.portal-fx .radar { bottom: 10%; width: var(--radar); text-align: center;
  transform: perspective(700px) rotateX(48deg); }
.portal-fx .radar .disc {
  position: relative; width: var(--radar); height: var(--radar); border-radius: 50%; overflow: hidden;
  border: 1.5px solid rgba(0, 229, 255, .55);
  background: repeating-radial-gradient(circle, transparent 0 24px, rgba(0, 229, 255, .22) 25px 26px), rgba(0, 229, 255, .04);
  box-shadow: 0 0 30px rgba(0, 229, 255, .25), inset 0 0 30px rgba(0, 229, 255, .15);
}
.portal-fx .radar .disc::before {
  content: ""; position: absolute; inset: 0; border-radius: 50%;
  background: conic-gradient(from 0deg, rgba(0, 229, 255, .55), transparent 70deg); animation: ptSweep 3s linear infinite;
}
.portal-fx .radar .disc i { position: absolute; width: 8px; height: 8px; border-radius: 50%; animation: ptBlip 3s ease-out infinite; }
.portal-fx .radar .disc i:nth-child(1) { top: 30%; left: 62%; background: var(--pt-c3); box-shadow: 0 0 10px var(--pt-c3); }
.portal-fx .radar .disc i:nth-child(2) { top: 64%; left: 28%; background: #3dffb0; box-shadow: 0 0 10px #3dffb0; animation-delay: -1.6s; }
.portal-fx .radar small { display: block; margin-top: 8px; color: var(--pt-c1); font: 600 .7rem 'Poppins', sans-serif; letter-spacing: 2px; }
@keyframes ptSweep { to { transform: rotate(360deg); } }
@keyframes ptBlip { 0%, 100% { opacity: 0; transform: scale(.5); } 15% { opacity: 1; transform: scale(1.3); } 60% { opacity: .6; transform: scale(1); } }

/* 4. small floating warning-sign icons (link, OTP key, warning) */
.portal-fx .chip {
  width: 42px; height: 42px; border-radius: 12px; display: flex; align-items: center; justify-content: center;
  font-size: 1.15rem; background: rgba(255, 255, 255, .06); border: 1px solid rgba(255, 255, 255, .12);
  box-shadow: 0 12px 24px rgba(0, 0, 0, .35); animation: ptFloat 6s ease-in-out infinite;
}
.portal-fx .chip.a { top: 46%; left: calc(50cqw - 270px); animation-delay: -2s; }
.portal-fx .chip.b { top: 42%; right: calc(50cqw - 270px); animation-delay: -4s; }
.portal-fx .chip.c { top: 54%; right: calc(25cqw - 150px); }

.stApp .st-key-portal_scene {
  width: 100% !important; min-height: calc(100vh - 7rem); display: flex !important;
  align-items: center !important; justify-content: center !important;
}

/* ---------- the card: glass + glowing colour border + gentle 3D tilt ---------- */
.stApp .st-key-portal_panel {
  position: relative; z-index: 1; overflow: visible !important;
  width: min(100%, 400px) !important; max-width: 400px !important; flex: 0 0 auto !important; margin: 0 auto !important;
  padding: 30px 34px !important; gap: 0 !important;
  background: var(--pt-card) !important; border: 0 !important; border-radius: 28px !important;
  backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);
  box-shadow: 0 40px 80px rgba(0, 0, 0, .55), 0 0 60px rgba(139, 92, 246, .18), inset 0 1px 0 rgba(255, 255, 255, .08) !important;
  transform-style: preserve-3d;
  animation: ptIn .8s cubic-bezier(.2, .8, .2, 1) both, ptTilt 9s ease-in-out .8s infinite;
}
.stApp .st-key-portal_panel::before {
  content: ""; position: absolute; inset: 0; border-radius: 28px; padding: 2px; pointer-events: none;
  background: conic-gradient(from var(--pt-angle), var(--pt-c1), var(--pt-c2), var(--pt-c3), var(--pt-c1));
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite: xor; mask-composite: exclude;
  animation: ptSpin 5s linear infinite;
}
@keyframes ptSpin { to { --pt-angle: 360deg; } }
@keyframes ptIn { from { opacity: 0; transform: perspective(1200px) translateY(40px) rotateX(18deg) scale(.94); } to { opacity: 1; transform: perspective(1200px); } }
@keyframes ptTilt { 0%, 100% { transform: perspective(1200px) rotateX(0) rotateY(0); } 30% { transform: perspective(1200px) rotateX(2deg) rotateY(-3deg); } 70% { transform: perspective(1200px) rotateX(-1.5deg) rotateY(3deg); } }
.stApp .st-key-portal_panel:focus-within { animation: ptIn .8s cubic-bezier(.2, .8, .2, 1) both; }
.stApp .st-key-portal_panel *:not([data-testid="stIconMaterial"]) { font-family: 'Poppins', sans-serif !important; }

/* lock badge: 3D gradient sphere with an orbiting ring */
.portal-lock {
  position: relative; width: 74px; height: 74px; margin: 2px auto 20px; border-radius: 50%;
  background: radial-gradient(circle at 30% 25%, #ffffff66 0, transparent 35%), var(--pt-grad);
  box-shadow: 0 14px 30px rgba(139, 92, 246, .5), inset -6px -8px 16px rgba(0, 0, 0, .3);
  display: flex; align-items: center; justify-content: center; perspective: 300px;
  animation: ptPulse 2.6s ease-in-out infinite;
}
.portal-lock::before {
  content: ""; width: 28px; height: 28px; background: #fff;
  -webkit-mask: __LOCK__ center / contain no-repeat; mask: __LOCK__ center / contain no-repeat;
  filter: drop-shadow(0 2px 3px rgba(0, 0, 0, .3));
}
.portal-lock .orbit {
  position: absolute; inset: -12px; border-radius: 50%; border: 2px solid rgba(0, 229, 255, .55);
  animation: ptOrbit 4s linear infinite;
}
.portal-lock .orbit::after {
  content: ""; position: absolute; top: -5px; left: 50%; width: 9px; height: 9px; margin-left: -4.5px;
  border-radius: 50%; background: var(--pt-c1); box-shadow: 0 0 12px var(--pt-c1);
}
@keyframes ptOrbit { from { transform: rotateX(68deg) rotateZ(0); } to { transform: rotateX(68deg) rotateZ(360deg); } }
@keyframes ptPulse { 50% { box-shadow: 0 14px 40px rgba(0, 229, 255, .55), inset -6px -8px 16px rgba(0, 0, 0, .3); } }

.stApp .st-key-portal_panel .portal-title {
  margin: 0 !important; padding: 0 !important; text-align: center; letter-spacing: 0 !important;
  font-size: 1.75rem !important; font-weight: 700 !important; text-shadow: none !important;
  background: linear-gradient(90deg, #ffffff, #8ff4ff, #c9b3ff, #ffffff) 0 0 / 300% 100% !important;
  -webkit-background-clip: text !important; background-clip: text !important;
  color: transparent !important; -webkit-text-fill-color: transparent !important;
  animation: ptShine 6s linear infinite;
}
@keyframes ptShine { to { background-position: 300% 0; } }
.stApp .st-key-portal_panel .portal-sub { margin: 4px 0 18px; text-align: center; color: var(--pt-muted); font-size: .8rem; }
.stApp .st-key-portal_panel [data-testid="stForm"] { border: 0 !important; padding: 0 !important; background: none !important; }

/* inputs: pressed-in fields; label floats up and the field glows while typing */
.stApp .st-key-portal_panel [data-testid="stTextInput"] { position: relative; margin: 14px 0 4px; }
.stApp .st-key-portal_panel [data-testid="stTextInput"] label {
  position: absolute; top: 5px; left: 15px; z-index: 2; min-height: 0 !important; margin: 0 !important;
  opacity: 0; transform: translateY(4px); transition: .2s ease; pointer-events: none;
}
.stApp .st-key-portal_panel [data-testid="stTextInput"]:focus-within input,
.stApp .st-key-portal_panel [data-testid="stTextInput"]:has(input:not(:placeholder-shown)) input { padding-top: 15px !important; }
.stApp .st-key-portal_panel [data-testid="stTextInput"] label p { color: var(--pt-c1) !important; font-size: .6rem !important; line-height: 1 !important; }
.stApp .st-key-portal_panel [data-testid="stTextInput"]:focus-within label,
.stApp .st-key-portal_panel [data-testid="stTextInput"]:has(input:not(:placeholder-shown)) label { opacity: 1; transform: none; }
.stApp .st-key-portal_panel [data-testid="stTextInputRootElement"] {
  position: relative; height: 50px; background: var(--pt-field) !important;
  border: 1px solid rgba(255, 255, 255, .08) !important; border-radius: 14px !important;
  box-shadow: inset 4px 4px 10px rgba(0, 0, 0, .45), inset -2px -2px 6px rgba(255, 255, 255, .04) !important;
  transition: border-color .25s ease, box-shadow .25s ease;
}
.stApp .st-key-portal_panel [data-testid="stTextInputRootElement"]:focus-within {
  border-color: rgba(0, 229, 255, .6) !important;
  box-shadow: inset 4px 4px 10px rgba(0, 0, 0, .45), 0 0 0 3px rgba(0, 229, 255, .12), 0 0 22px rgba(0, 229, 255, .2) !important;
}
.stApp .st-key-portal_panel [data-testid="stTextInputRootElement"] > div,
.stApp .st-key-portal_panel [data-testid="stTextInputRootElement"] button { background: transparent !important; border: 0 !important; }
.stApp .st-key-portal_panel [data-testid="stTextInputRootElement"] button,
.stApp .st-key-portal_panel [data-testid="stTextInputRootElement"] button * { color: var(--pt-muted) !important; fill: var(--pt-muted) !important; opacity: 1 !important; }
.stApp .st-key-portal_panel [data-testid="stTextInputRootElement"] input {
  background: transparent !important; color: var(--pt-text) !important; -webkit-text-fill-color: var(--pt-text) !important;
  caret-color: var(--pt-c1); font-size: .92rem !important; padding: 0 14px !important;
}
.stApp .st-key-portal_panel input::placeholder { color: var(--pt-muted) !important; -webkit-text-fill-color: var(--pt-muted) !important; opacity: 1 !important; }
.stApp .st-key-portal_panel input:-webkit-autofill { -webkit-box-shadow: 0 0 0 1000px #151c33 inset !important; }
.stApp .st-key-portal_panel [data-testid="stTextInputRootElement"]::after {
  content: ""; position: absolute; left: 12px; bottom: 4px; height: 2px; width: 0; border-radius: 2px;
  background: var(--pt-grad); transition: width .35s ease;
}
.stApp .st-key-portal_panel [data-testid="stTextInputRootElement"]:focus-within::after { width: 60%; }
.stApp .st-key-portal_panel [data-testid="InputInstructions"] { display: none !important; }
.stApp .st-key-portal_panel .portal-password-hint { margin: 8px 0 0 6px !important; padding: 0 !important; line-height: 1.4 !important; color: var(--pt-muted) !important; font-size: .72rem !important; }
/* keep the hint from sliding under the button (Streamlit gives markdown a negative bottom margin) */
.stApp .st-key-portal_panel [data-testid="stElementContainer"]:has(.portal-password-hint),
.stApp .st-key-portal_panel [data-testid="stMarkdownContainer"]:has(.portal-password-hint) { margin: 0 0 16px !important; height: auto !important; overflow: visible !important; }
.stApp [data-testid="stForm"]:has(.st-key-rg_n) .st-key-portal_submit,
.stApp [data-testid="stForm"]:has(.st-key-rp_c) .st-key-portal_submit,
.stApp [data-testid="stForm"]:has(.st-key-rp_p1) .st-key-portal_submit { margin-top: 6px !important; }
.stApp [data-testid="stForm"]:has(.st-key-fp_e) .st-key-portal_submit { margin-top: 16px !important; }
.stApp [data-testid="stForm"]:has(.st-key-fp_e) .st-key-portal_submit button { margin-top: 4px; }
.stApp .st-key-portal_panel .portal-note { margin: 4px 0 0 !important; text-align: center; color: var(--pt-muted) !important; font-size: .74rem !important; line-height: 1.5 !important; }
.stApp .st-key-portal_panel .portal-note b, .stApp .st-key-portal_panel .portal-sub b { color: var(--pt-c1); font-weight: 600; }
.stApp .st-key-portal_resend_row { margin-top: 10px !important; justify-content: center !important; gap: 6px !important; }
.stApp .st-key-portal_resend_row > [data-testid="stElementContainer"] { width: auto !important; flex: 0 0 auto !important; }
.stApp .st-key-portal_resend_row [data-testid="stCaptionContainer"],
.stApp .st-key-portal_resend_row [data-testid="stCaptionContainer"] p { color: var(--pt-muted) !important; opacity: 1 !important; font-size: .76rem !important; margin: 0 !important; }
.stApp .st-key-portal_resend button { background: none !important; border: 0 !important; box-shadow: none !important; padding: 0 !important; min-height: 0 !important; }
.stApp .st-key-portal_resend button p { color: var(--pt-c1) !important; font-size: .76rem !important; font-weight: 600 !important; }
.stApp .st-key-portal_resend button:disabled p { color: var(--pt-muted) !important; opacity: .7; }
.stApp .st-key-portal_panel [data-testid="stAlert"] { margin-top: 8px; }
.stApp .st-key-portal_panel [data-testid="stAlert"] p { font-size: .8rem !important; }

/* Remember me / Forgot Password? row (shown above the Login button) */
.stApp [data-testid="stForm"]:has(.st-key-li_e) [data-testid="stVerticalBlock"] { display: flex; flex-direction: column; }
.stApp .st-key-portal_options { order: 1; margin: 6px 0 14px !important; }
.stApp .st-key-portal_submit { order: 2; }
.stApp .st-key-portal_options [data-testid="stCheckbox"] label p { color: var(--pt-muted) !important; font-size: .8rem !important; }
.stApp .st-key-portal_options [data-testid="stCheckbox"] label > span + div {
  width: 14px !important; height: 14px !important; border-radius: 4px !important;
  border: 1.5px solid var(--pt-muted) !important; background-color: transparent !important; box-shadow: none !important;
}
.stApp .st-key-portal_options [data-testid="stCheckbox"] label:has(input:checked) > span + div {
  border-color: transparent !important; background: var(--pt-grad) !important; box-shadow: 0 0 10px rgba(0, 229, 255, .5) !important;
}
.stApp .st-key-portal_forgot button { background: none !important; border: 0 !important; box-shadow: none !important; padding: 0 !important; min-height: 0 !important; }
.stApp .st-key-portal_forgot button p { color: var(--pt-c1) !important; font-size: .8rem !important; font-weight: 500 !important; }
.stApp .st-key-portal_forgot button:hover p { text-decoration: underline; }

/* 3D gradient Login button with moving colours */
.stApp .st-key-portal_submit button {
  height: 50px !important; border-radius: 14px !important; border: 0 !important;
  background: linear-gradient(90deg, var(--pt-c1), var(--pt-c2), var(--pt-c3), var(--pt-c1)) 0 0 / 300% 100% !important;
  box-shadow: 0 6px 0 #3b2378, 0 14px 30px rgba(139, 92, 246, .45) !important;
  animation: ptShine 5s linear infinite; transition: transform .15s ease, box-shadow .15s ease;
}
.stApp .st-key-portal_submit button p { color: #fff !important; font-size: .95rem !important; font-weight: 700 !important; letter-spacing: .5px; text-shadow: 0 1px 2px rgba(0, 0, 0, .25); }
.stApp .st-key-portal_submit button:hover { transform: translateY(-2px); box-shadow: 0 8px 0 #3b2378, 0 18px 36px rgba(0, 229, 255, .45) !important; }
.stApp .st-key-portal_submit button:active { transform: translateY(5px); box-shadow: 0 1px 0 #3b2378, 0 6px 14px rgba(139, 92, 246, .4) !important; }

/* Don't have an account?  (+) */
.stApp .st-key-portal_switch_row { margin-top: 24px !important; justify-content: center !important; gap: 12px !important; }
.stApp .st-key-portal_switch_row > [data-testid="stElementContainer"] { width: auto !important; flex: 0 0 auto !important; }
.stApp .st-key-portal_switch_row [data-testid="stCaptionContainer"],
.stApp .st-key-portal_switch_row [data-testid="stCaptionContainer"] p { color: var(--pt-muted) !important; opacity: 1 !important; font-size: .8rem !important; margin: 0 !important; }
.stApp .st-key-portal_switch button {
  width: 44px !important; height: 44px !important; min-height: 0 !important; padding: 0 !important; border-radius: 50% !important; border: 0 !important;
  background: radial-gradient(circle at 30% 25%, #ffffff55 0, transparent 40%), var(--pt-grad) !important;
  box-shadow: 0 4px 0 #3b2378, 0 10px 22px rgba(255, 79, 163, .4) !important; transition: transform .2s ease;
}
.stApp .st-key-portal_switch button [data-testid="stMarkdownContainer"] { display: none !important; }
.stApp .st-key-portal_switch button, .stApp .st-key-portal_switch button * { text-decoration: none !important; }
.stApp .st-key-portal_switch button span { color: #fff !important; font-size: 1.4rem !important; margin: 0 !important; }
.stApp .st-key-portal_switch button:hover { transform: translateY(-2px) scale(1.1); }

/* ---------- fit the whole form on one screen (no scrolling) ---------- */
.stApp:has(.st-key-portal_scene) .block-container { padding-top: .75rem !important; padding-bottom: .75rem !important; }
/* the hidden style blocks before the card must not add empty gaps (they caused a small scroll) */
.stApp:has(.st-key-portal_scene) .block-container > [data-testid="stVerticalBlock"] { gap: 0 !important; }
.stApp .st-key-portal_scene { min-height: calc(100dvh - 2rem) !important; padding: .5rem !important; justify-content: center !important; }
.stApp .st-key-portal_panel { padding: 22px 30px 20px !important; }
.portal-lock { width: 60px; height: 60px; margin: 6px auto 12px; }
.portal-lock::before { width: 24px; height: 24px; }
.stApp .st-key-portal_panel .portal-title { font-size: 1.5rem !important; line-height: 1.25 !important; }
.stApp .st-key-portal_panel .portal-sub { margin: 4px 0 14px !important; }
/* Streamlit pulls markdown blocks up with a negative margin - keep the title block's own height */
.stApp .st-key-portal_panel [data-testid="stElementContainer"]:has(.portal-title),
.stApp .st-key-portal_panel [data-testid="stMarkdownContainer"]:has(.portal-title) { margin-bottom: 0 !important; height: auto !important; }
.stApp .st-key-portal_panel [data-testid="stTextInput"] { margin: 12px 0 0 !important; }
.stApp .st-key-portal_panel [data-testid="stTextInputRootElement"] { height: 46px !important; }
.stApp .st-key-portal_options { margin: 4px 0 10px !important; }
.stApp .st-key-portal_submit button { height: 46px !important; }
.stApp .st-key-portal_switch_row { margin-top: 14px !important; }
.stApp .st-key-portal_switch button { width: 40px !important; height: 40px !important; }

/* short screens (small laptops, zoomed browsers): make it tighter still */
@media (max-height: 760px) {
  .stApp:has(.st-key-portal_scene) .block-container { padding-top: .5rem !important; padding-bottom: .5rem !important; }
  .stApp .st-key-portal_panel { padding: 16px 28px 14px !important; }
  .portal-lock { width: 48px; height: 48px; margin: 8px auto 8px; }
  .portal-lock::before { width: 20px; height: 20px; }
  .portal-lock .orbit { inset: -8px; }
  .stApp .st-key-portal_panel .portal-title { font-size: 1.3rem !important; }
  .stApp .st-key-portal_panel .portal-sub { font-size: .74rem !important; margin-bottom: 10px !important; }
  .stApp .st-key-portal_panel [data-testid="stTextInput"] { margin-top: 8px !important; }
  .stApp .st-key-portal_panel [data-testid="stTextInputRootElement"] { height: 42px !important; }
  .stApp .st-key-portal_submit button { height: 42px !important; }
  .stApp .st-key-portal_panel [data-testid="stElementContainer"]:has(.portal-password-hint),
  .stApp .st-key-portal_panel [data-testid="stMarkdownContainer"]:has(.portal-password-hint) { margin-bottom: 10px !important; }
  .stApp .st-key-portal_switch_row { margin-top: 10px !important; }
}

/* not enough room beside the card: keep only the colour glows */
/* medium width (e.g. laptop with the sidebar open): smaller elements */
@container portal (max-width: 1100px) {
  .portal-fx { --sms: 172px; --radar: 112px; --shield: 82px; }
  .portal-fx .sms { padding: 9px 11px; font-size: .64rem; }
  .portal-fx .chip { width: 34px; height: 34px; font-size: .95rem; }
}
/* narrow (small laptop with sidebar open, zoomed browser): SMS bubbles shrink to just their verdict badge */
@container portal (max-width: 820px) {
  .portal-fx { --sms: 92px; --radar: 78px; --shield: 58px; }
  .portal-fx .sms { width: var(--sms); padding: 4px; border-radius: 12px; text-align: center; }
  .portal-fx .sms b { padding: 3px 6px; font-size: .56rem; letter-spacing: .2px; white-space: nowrap; }
  .portal-fx .sms small, .portal-fx .sms .txt, .portal-fx .sms br { display: none; }
  .portal-fx .sms b { margin: 0; }
  .portal-fx .radar small { font-size: .55rem; letter-spacing: 1px; white-space: nowrap; margin-left: -20px; margin-right: -20px; }
  .portal-fx .chip { width: 28px; height: 28px; font-size: .8rem; border-radius: 9px; }
  .portal-fx .chip.a { left: calc(50cqw - 245px); }
  .portal-fx .chip.b { right: calc(50cqw - 245px); }
  .portal-fx .chip.c { right: calc(25cqw - 114px); }
}
/* phone-size: no room beside the card at all, keep only the colour glows */
@container portal (max-width: 600px) {
  .portal-fx { display: none; }
}
@media (max-height: 520px) {
  .portal-fx { display: none; }
}
@media (max-width: 700px) {
  .stApp .st-key-portal_panel { padding: 26px 20px !important; }
}
@media (prefers-reduced-motion: reduce) {
  .portal-fx *, .portal-glows *, .stApp .st-key-portal_panel, .stApp .st-key-portal_panel * { animation: none !important; }
}
"""

LOCK_MASK = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath "
             "d='M18 8h-1V6A5 5 0 0 0 7 6v2H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10a2 2 0 0 0-2-2zM9 6a3 3 "
             "0 0 1 6 0v2H9z'/%3E%3C/svg%3E\")")

PORTAL_GLOWS = ('<div class="portal-glows" aria-hidden="true">'
                '<i class="glow a"></i><i class="glow b"></i><i class="glow c"></i></div>')

PORTAL_FX = (
    '<div class="portal-fx" aria-hidden="true">'
    '<div class="sms scam"><small>+60 11-2345 6789</small>'
    '<span class="txt">Akaun anda telah disekat. Sahkan segera di <u>bit.ly/sah-akaun</u></span>'
    '<br><b>🚨 SCAM · 97%</b></div>'
    '<div class="sms safe"><small>Mak</small><span class="txt">Dah sampai rumah? Jangan lupa makan ya 😊</span>'
    '<br><b>✅ SAFE</b></div>'
    '<div class="shield-wrap"><div class="shield"></div></div>'
    '<div class="radar"><div class="disc"><i></i><i></i></div><small>SCANNING SMS</small></div>'
    '<div class="chip a">🔗</div><div class="chip b">🔑</div><div class="chip c">⚠️</div>'
    '</div>'
)

SHIELD_MASK = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath "
               "d='M12 1.5 3.5 4.8v6.4c0 5.4 3.6 10.2 8.5 11.6 4.9-1.4 8.5-6.2 8.5-11.6V4.8z'/%3E%3C/svg%3E\")")
CHECK_MASK = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath "
              "d='M9.2 17.6 3.6 12l2.1-2.1 3.5 3.5 9.1-9.1 2.1 2.1z'/%3E%3C/svg%3E\")")


def portal_css():
    css = PORTAL_CSS.replace('__LOCK__', LOCK_MASK).replace('__SHIELD__', SHIELD_MASK).replace('__CHECK__', CHECK_MASK)
    return f"<style>{css}</style>"


PORTAL_TEXT = {
    "login": ("Welcome", "Login to continue your journey"),
    "register": ("Create Account", "Sign up to start scanning messages safely"),
    "forgot": ("Forgot Password", "Enter your email and we'll send you a 6-digit code"),
    "verify": ("Enter Code", ""),
    "reset": ("New Password", "Choose a new password for your account"),
}


def _go_portal(mode):
    st.session_state["portal_mode"] = mode
    if mode in ("login", "register"):
        for key in ("reset_email", "reset_demo_code", "reset_sent_at", "reset_code"):
            st.session_state.pop(key, None)


def _send_reset_code(email):
    """Ask auth to email a code; remember where it went. Returns True if it worked."""
    try:
        demo_code = auth.request_password_reset(email)
    except ValueError as error:
        st.error(str(error))
        return False
    st.session_state["reset_email"] = email.strip()
    st.session_state["reset_demo_code"] = demo_code
    st.session_state["reset_sent_at"] = time.time()
    return True


def auth_page():
    mode = st.session_state.get("portal_mode", "login")
    if mode not in PORTAL_TEXT:
        mode = "login"
    is_login = mode == "login"
    ui.html(portal_css())

    # "Remember me": fill in the last email again while this browser tab stays open
    if is_login and "remembered_email" in st.session_state and "li_e" not in st.session_state:
        st.session_state["li_e"] = st.session_state["remembered_email"]

    ui.html(PORTAL_GLOWS)

    with st.container(key="portal_scene"):
        ui.html(PORTAL_FX)

        with st.container(key="portal_panel"):
            title, subtitle = PORTAL_TEXT[mode]
            if mode == "verify":
                where = html_lib.escape(auth.mask_email(st.session_state.get("reset_email", "")))
                subtitle = f"We sent a 6-digit code to <b>{where}</b> (if it has an account)"
            ui.html(
                '<div class="portal-lock"><span class="orbit"></span></div>'
                f'<h1 class="portal-title">{title}</h1><p class="portal-sub">{subtitle}</p>'
            )

            if is_login and st.session_state.pop("portal_account_created", False):
                st.success("Account created. You can now log in.")
            if is_login and st.session_state.pop("portal_password_reset", False):
                st.success("Password updated. You can now log in with your new password.")

            if mode in ("login", "register"):
                _login_register_form(is_login)
            elif mode == "forgot":
                _forgot_form()
            elif mode == "verify":
                _verify_form()
            else:
                _reset_form()

            with st.container(
                key="portal_switch_row",
                horizontal=True,
                horizontal_alignment="center",
                vertical_alignment="center",
                gap="xxsmall",
            ):
                st.caption({"login": "Don't have an account?", "register": "Already have an account?"}
                           .get(mode, "Remember your password?"))
                st.button(
                    "Register" if is_login else "Login",
                    icon=":material/add:" if is_login else ":material/arrow_back:",
                    key="portal_switch",
                    on_click=_go_portal,
                    args=("register" if is_login else "login",),
                )


def _login_register_form(is_login):
    form_key = "portal_login_form" if is_login else "portal_register_form"
    remember = forgot = False

    with st.form(form_key, border=False):
        if not is_login:
            name = st.text_input("Full name", placeholder="Full Name", key="rg_n")

        email = st.text_input("Email", placeholder="Email Address", key="li_e" if is_login else "rg_e")
        password = st.text_input("Password", type="password", placeholder="Password",
                                 key="li_p" if is_login else "rg_p")

        if not is_login:
            ui.html('<p class="portal-password-hint">At least 8 characters</p>')

        # Login comes first in the code so that pressing Enter logs in;
        # CSS shows the Remember me / Forgot Password? row above it, like the design.
        submitted = st.form_submit_button(
            "Login" if is_login else "Create account",
            key="portal_submit",
            type="primary",
            use_container_width=True,
        )

        if is_login:
            with st.container(key="portal_options", horizontal=True,
                              horizontal_alignment="distribute", vertical_alignment="center"):
                remember = st.checkbox("Remember me", key="li_remember",
                                       value="remembered_email" in st.session_state)
                forgot = st.form_submit_button("Forgot Password?", key="portal_forgot", type="tertiary")

    if forgot:
        st.session_state["fp_e"] = (email or "").strip()
        _go_portal("forgot")
        st.rerun()
    elif submitted:
        try:
            if is_login:
                st.session_state.user = auth.login(email, password)
                if remember:
                    st.session_state["remembered_email"] = email.strip()
                else:
                    st.session_state.pop("remembered_email", None)
                st.session_state["nav_user"] = "Home"
            else:
                auth.register(name, email, password)
                _go_portal("login")
                st.session_state["portal_account_created"] = True
            st.rerun()
        except ValueError as error:
            st.error(str(error))


def _forgot_form():
    with st.form("portal_forgot_form", border=False):
        email = st.text_input("Email", placeholder="Email Address", key="fp_e")
        submitted = st.form_submit_button("Send Code", key="portal_submit", type="primary",
                                          use_container_width=True)
    if submitted and _send_reset_code(email):
        _go_portal("verify")
        st.rerun()


def _clear_reset_state():
    for key in ("reset_email", "reset_demo_code", "reset_sent_at", "reset_code", "rp_c", "rp_p1", "rp_p2"):
        st.session_state.pop(key, None)


def _verify_form():
    """Step 2 of 3: type the 6-digit code from the email."""
    email = st.session_state.get("reset_email", "")
    if not email:
        _go_portal("forgot")
        st.rerun()

    demo_code = st.session_state.get("reset_demo_code")
    if demo_code:
        st.info(f"Demo mode (email not used): your code is {demo_code}")

    with st.form("portal_verify_form", border=False):
        code = st.text_input("6-digit code", placeholder="6-digit code", key="rp_c", max_chars=auth.OTP_DIGITS)
        ui.html(f'<p class="portal-password-hint">The code expires in {auth.OTP_MINUTES} minutes. '
                'Check your spam folder too.</p>')
        submitted = st.form_submit_button("Verify Code", key="portal_submit", type="primary",
                                          use_container_width=True)
    if submitted:
        try:
            auth.verify_reset_code(email, code)
            st.session_state["reset_code"] = code.strip()
            _go_portal("reset")
            st.rerun()
        except ValueError as error:
            st.error(str(error))

    wait = int(auth.OTP_RESEND_SECONDS - (time.time() - st.session_state.get("reset_sent_at", 0)))
    with st.container(key="portal_resend_row", horizontal=True, horizontal_alignment="center",
                      vertical_alignment="center", gap="xxsmall"):
        st.caption("Didn't get the code?")
        if st.button("Resend code" if wait <= 0 else f"Resend in {wait}s", key="portal_resend",
                     type="tertiary", disabled=wait > 0):
            if _send_reset_code(email):
                st.success("A new code has been sent.")


def _reset_form():
    """Step 3 of 3: choose the new password (only reachable after the code was correct)."""
    email, code = st.session_state.get("reset_email", ""), st.session_state.get("reset_code", "")
    if not (email and code):
        _go_portal("forgot")
        st.rerun()

    with st.form("portal_reset_form", border=False):
        new_password = st.text_input("New password", type="password", placeholder="New Password", key="rp_p1")
        confirm = st.text_input("Confirm password", type="password", placeholder="Confirm New Password", key="rp_p2")
        ui.html('<p class="portal-password-hint">At least 8 characters</p>')
        submitted = st.form_submit_button("Reset Password", key="portal_submit", type="primary",
                                          use_container_width=True)

    if submitted:
        if new_password != confirm:
            st.error("The two passwords do not match.")
        else:
            try:
                auth.reset_password(email, code, new_password)
                _clear_reset_state()
                st.session_state["li_e"] = email
                st.session_state["portal_password_reset"] = True
                _go_portal("login")
                st.rerun()
            except ValueError as error:
                # code expired while choosing a password: start again
                st.error(str(error))


# ------------------------------------------------------------------ pages
def page_analyse(user):
    ui.header("Scan SMS", "Paste a suspicious message (English or Bahasa Melayu).")
    ui.html('<div class="note">ℹ️ Research prototype trained on <b>synthetic</b> (template-generated) messages. It can miss new scam wording '
            'and can flag genuine messages. Always verify through official channels - the result is guidance, not a guarantee.</div>')
    models = available_models()
    c_model, c_cmp = st.columns([3, 2], gap="large")
    with c_model:
        choice = st.selectbox("Algorithm used to check the message", models, format_func=model_label, key="algo",
                              help="★ = the model selected by the evaluation (best on unseen + hand-written tests). "
                                   "See Model Lab for how each algorithm performed.")
    with c_cmp:
        st.write(""); st.write("")
        compare = st.checkbox("Also compare all algorithms on this message", key="compare_all")
    det = get_detector(choice)
    text = st.text_area("Message", height=130, max_chars=1000, label_visibility="collapsed",
                        placeholder="e.g. Your account has been blocked. Send your password and OTP immediately.  /  Akaun anda disekat. Sahkan segera di http://...")
    if st.button("⚡ Analyse message", type="primary"):
        if not text.strip():
            st.warning("Please enter a message.")
        else:
            try:
                r = det.predict(text)
                auth.save_analysis(user["id"], text.strip(), r)
                st.session_state.last = (text.strip(), r)
                st.session_state.compare = None
                if compare:
                    rows = []
                    for n in models:
                        x = get_detector(n).predict(text)
                        rows.append({"Algorithm": model_label(n), "Verdict": x["verdict_name"], "P(scam)": f'{x["p_scam"]*100:.1f}%',
                                     "Scam category": x["scam_type"] or ("unclear" if x["label"] else "-"),
                                     "Top term": x["keywords"][0][0] if x["keywords"] else "-"})
                    st.session_state.compare = pd.DataFrame(rows)
            except ValueError as e:
                st.error(str(e))
    if "last" in st.session_state:
        msg, r = st.session_state.last
        r.setdefault("verdict", "scam" if r["label"] else "legitimate"); r.setdefault("red_flags", [])
        cls, icon, col, title = VERDICT_STYLE[r["verdict"]]
        if r["verdict"] == "scam":
            kind = (f'Category: <b style="color:#fff">{r["scam_type"]}</b> ({r["type_confidence"]*100:.0f}% of scam probability)'
                    if r["scam_type"] else "Category: <b style=\"color:#fff\">unclear</b> - the warning signs fit several scam types")
            sub = f'{kind} · P(scam) {r["p_scam"]*100:.0f}% · model: {r["model"]}'
        elif r["verdict"] == "suspicious":
            sub = f'P(scam) {r["p_scam"]*100:.0f}% · model: {r["model"]} - the model is unsure. Treat this message with caution and verify it independently.'
        else:
            sub = f'P(scam) {r["p_scam"]*100:.0f}% · model: {r["model"]} · The confidence score shows certainty, not a guarantee.'
        gauge = r["p_scam"] * 100 if r["verdict"] != "legitimate" else r["confidence"] * 100
        ui.html(f'<div class="res {cls}">{ui.gauge(gauge, col)}<div><h3>{icon} {title}</h3><span>{sub}</span></div></div>')
        if st.session_state.get("compare") is not None:
            cmp = st.session_state.compare
            st.markdown("**All algorithms on this message**")
            st.dataframe(cmp, hide_index=True)
            n_scam = int(cmp.Verdict.isin(["Scam"]).sum())
            st.caption(f"{n_scam} of {len(cmp)} algorithms say Scam. When they disagree, treat the message as suspicious and verify it.")
        if r["red_flags"]:
            st.markdown("**🚩 Red flags found by rule checks**")
            ui.html("".join(f'<span class="chip flag">{f}</span>' for f in r["red_flags"]))
            if r["verdict"] == "legitimate":
                st.caption("The model thinks this looks legitimate, but the rule checks found warning signs. Verify before acting.")
        c1, c2 = st.columns([3, 2], gap="large")
        with c1:
            st.markdown("**Message with highlighted keywords**")
            ui.html(f'<div class="msg">{det.highlight_html(msg, r["keywords"])}</div>')
            if r["top_types"]:
                st.markdown("**Most likely scam categories**")
                ui.html("".join(f'<span class="chip">{n} · {p*100:.0f}%</span>' for n, p in r["top_types"]))
            if r["categories"]:
                st.markdown("**Warning-sign categories (keyword match)**")
                ui.html("".join(f'<span class="chip">{c}</span>' for c in r["categories"]))
        with c2:
            st.markdown("**Most influential terms**")
            if r["keywords"]:
                st.dataframe(pd.DataFrame(r["keywords"], columns=["Term", "Influence"]), hide_index=True)
            else:
                st.caption("No single term stood out.")
        st.markdown("**🛡️ Safety recommendations**")
        for a in r["advice"]:
            st.markdown(f"- {a}")


def page_dashboard(user):
    ui.header("Dashboard", "Your personal threat overview.")
    rows = auth.history(user["id"])
    if not rows:
        st.info("No analyses yet. Scan a message to populate your dashboard.")
        return
    df = pd.DataFrame(rows)
    df["result"] = [result_label(x) for x in rows]
    sus = int((df.verdict == "suspicious").sum())
    scam = int(((df.label == 1) & (df.verdict != "suspicious")).sum())
    legit = len(df) - scam - sus
    a, b, c, d, e = st.columns(5)
    a.metric("Messages analysed", len(df)); b.metric("Scam detected", scam); c.metric("Suspicious", sus)
    d.metric("Legitimate", legit); e.metric("Average confidence", f"{df.confidence.mean()*100:.1f}%")
    l, r = st.columns(2, gap="large")
    with l:
        st.markdown("**Scam vs suspicious vs legitimate**")
        st.bar_chart(pd.DataFrame({"Messages": [scam, sus, legit]}, index=["Scam", "Suspicious", "Legitimate"]), color="#00e5ff")
    with r:
        st.markdown("**Most frequently detected scam keywords**")
        cnt = Counter(k for ks, lab in zip(df.keywords, df.label) if lab == 1 for k in ks)
        if cnt:
            st.bar_chart(pd.DataFrame(cnt.most_common(8), columns=["Keyword", "Count"]).set_index("Keyword"), color="#ff3b5c")
        else:
            st.caption("No scam keywords yet.")
    if "category" in df and (df.category != "").any():
        st.markdown("**Scam categories detected**")
        st.bar_chart(df[df.category != ""].category.value_counts(), color="#ffc857", horizontal=True)
    st.markdown("**Recent analysis history**")
    show = df.head(8).assign(Result=lambda x: x.result, Confidence=lambda x: (x.confidence * 100).round(1).astype(str) + "%",
                             When=lambda x: x.created_at.map(lambda t: dt.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M")),
                             Message=lambda x: x.message.str.slice(0, 90))
    st.dataframe(show[["When", "Message", "Result", "Confidence"]], hide_index=True)


def page_history(user):
    ui.header("History", "Every scan, private to your account.")
    rows = auth.history(user["id"])
    if not rows:
        st.info("Your history is empty.")
        return
    if st.button("Clear entire history"):
        auth.clear_history(user["id"]); st.rerun()
    for r in rows:
        with st.container(border=True):
            c1, c2 = st.columns([6, 1])
            when = dt.datetime.fromtimestamp(r["created_at"]).strftime("%Y-%m-%d %H:%M")
            icon = "⚠️" if r.get("verdict") == "suspicious" else ("🚨" if r["label"] else "✅")
            algo = f" · {r['model']}" if r.get("model") else ""
            c1.markdown(f"{icon} **{result_label(r)}** ({r['confidence']*100:.1f}%) · {when}{algo}")
            c1.write(r["message"])
            if c2.button("Delete", key=f"del{r['id']}"):
                auth.delete_record(user["id"], r["id"]); st.rerun()


def page_evaluation(_user):
    ui.header("Model Lab", "15 classes (Legitimate + 14 scam categories): Naive Bayes vs SVM vs Random Forest on identical TF-IDF features and split.")
    st.write(f"**Model selection rule:** {C.SELECTION_RULE}. The selected model is then refit on all generated data for deployment.")
    st.warning("The training data is synthetic (hand-written building blocks recombined). Scores on templates the model has seen are 100% and meaningless. "
               "Use the 'unseen' and 'external' results as the honest guide. See README.md.")
    R = C.REPORT_DIR
    if (R / "two_stage_summary.csv").exists():
        st.markdown("**Two-stage results of the selected model** - stage 1: scam vs legitimate · stage 2: which scam category (on correctly detected scams)")
        st.dataframe(pd.read_csv(R / "two_stage_summary.csv").round(3), hide_index=True)
    if (R / "external_bootstrap_ci.csv").exists():
        st.markdown("**Hand-written external set - 95% bootstrap confidence intervals** (only 57 messages, so the ranges are wide)")
        st.dataframe(pd.read_csv(R / "external_bootstrap_ci.csv").round(3), hide_index=True)
    if C.METRICS_CSV.exists():
        m = pd.read_csv(C.METRICS_CSV)
        ui.html('<div class="card"><b>Macro-F1 on unseen templates</b>' + ui.bars(list(zip(m.model, m.f1_unseen_templates))) + "</div>")
        with st.expander("All metrics for all models"):
            st.dataframe(m.round(4), hide_index=True)
    for f, cap in [("confusion_matrices.png", "Confusion matrix on unseen templates"), ("model_comparison.png", "Accuracy by test set"),
                   ("reliability_diagram.png", "Calibration: do the probabilities mean what they say?"),
                   ("confidence_analysis.png", "Confidence score analysis")]:
        if (C.FIG_DIR / f).exists():
            st.image(str(C.FIG_DIR / f), caption=cap)
    for f, cap in [("per_class_report_unseen.csv", "Per-category results on unseen templates"),
                   ("grouped_cv_results.csv", "Situation-grouped 5-fold cross-validation (less strict: calls-to-action are shared across folds)"),
                   ("external_test_predictions.csv", "Hand-written external test: predictions"),
                   ("deployed_model_external.csv", "All 3 deployed (refit) models on the hand-written external test"),
                   ("deployed_external_predictions.csv", "Deployed model on the external test")]:
        if (R / f).exists():
            with st.expander(cap):
                st.dataframe(pd.read_csv(R / f).round(3), hide_index=True)


def page_account(user):
    ui.header("Account", "Your profile and password.")
    st.markdown(f"**Name:** {user['name']}  \n**Email:** {user.get('email', '')}")
    st.markdown("**🔑 Change password**")
    with st.form("change_password_form"):
        current = st.text_input("Current password", type="password", key="cp_old")
        new_password = st.text_input("New password", type="password", key="cp_new", help="At least 8 characters")
        confirm = st.text_input("Confirm new password", type="password", key="cp_new2")
        submitted = st.form_submit_button("Update password", type="primary")
    if submitted:
        if new_password != confirm:
            st.error("The two new passwords do not match.")
        else:
            try:
                auth.change_password(user["id"], current, new_password)
                st.success("Your password has been changed.")
            except ValueError as error:
                st.error(str(error))
    st.caption("Forgot your current password? Log out and use **Forgot Password?** on the login page "
               "to get a reset code by email.")


def page_scam_guide(_user=None):
    ui.header(
        "Scam Guide",
        "Learn the warning signs of suspicious SMS before you reply or tap a link.",
    )

    signals = [
        (
            "⏱️", "Urgency",
            "Akaun anda akan disekat dalam 24 jam. Sahkan segera.",
            "Pause and check the claim through the organisation’s official app or website.",
        ),
        (
            "🎁", "Reward or prize",
            "Tahniah! Anda menang hadiah. Bayar yuran untuk tuntut hadiah.",
            "Verify the promotion through the organiser’s official channel before paying.",
        ),
        (
            "🔐", "Account verification",
            "Akses akaun digantung. Sahkan maklumat anda sekarang.",
            "Open the official app directly to check your account status.",
        ),
        (
            "🔑", "Sensitive information",
            "Balas SMS ini dengan kod OTP anda untuk pengesahan.",
            "Keep your OTP, TAC, PIN and password private.",
        ),
        (
            "🔗", "Suspicious link",
            "Bungkusan anda ditahan. Klik pautan untuk kemas kini alamat.",
            "Check the delivery status in the courier’s official tracking app or website.",
        ),
        (
            "💸", "Unexpected payment",
            "Bayar RM10 sekarang untuk lepaskan bungkusan anda.",
            "Verify any fee with the company through its official contact details.",
        ),
        (
            "🏛️", "Impersonation",
            "Ini notis rasmi. Hubungi nombor ini untuk elak tindakan.",
            "Find the organisation’s official number independently to verify the notice.",
        ),
    ]

    ui.html(
        '<div class="grid g3">'
        + "".join(
            f'<div class="card"><div class="ic">{icon}</div>'
            f'<h4>{title}</h4>'
            f'<p><b>Example SMS</b><br>{example}</p>'
            f'<p><b>What to do</b><br>{action}</p></div>'
            for icon, title, example, action in signals
        )
        + '</div>'
    )


PAGES = {
    "Home": page_home,
    "Scan SMS": page_analyse,
    "Dashboard": page_dashboard,
    "History": page_history,
    "Model Lab": page_evaluation,
    "Scam Guide": page_scam_guide,
    "Account": page_account,
}

user = st.session_state.get("user")
nav_key = "nav_user" if user else "nav_pub"
menu = (
    {
        "Home": "⌂",
        "Scan SMS": "⌕",
        "Dashboard": "▦",
        "History": "◷",
        "Model Lab": "◇",
        "Scam Guide": "ⓘ",
        "Account": "⚙",
    }
    if user
    else {"Home": "⌂", "Scam Guide": "ⓘ", "Access Portal": "⇥"}
)
choice = st.session_state.get(nav_key, "Home")
if choice not in menu:
    choice = "Home"

with st.sidebar:
    ui.html(
        f'<div class="brand">{ui.LOGO}<div>'
        '<span style="font-size:1.3rem;">ScamTrace</span>'
        '<small>AI THREAT SHIELD</small></div></div>'
    )
    if user:
        st.markdown(f"👤 **{user['name']}**")

    for page, icon in menu.items():
        st.button(
            f"{icon}  {page}",
            key=f"sidebar_{page}",
            type="primary" if page == choice else "secondary",
            use_container_width=True,
            on_click=go,
            args=(page,),
        )

    if user and st.button("↪  Log out", use_container_width=True):
        for key in ("user", "last", "nav_user", "nav_pub"):
            st.session_state.pop(key, None)
        st.rerun()

if user:
    PAGES[choice](user)
elif choice in ("Home", "Scam Guide"):
    PAGES[choice]()
else:
    auth_page()