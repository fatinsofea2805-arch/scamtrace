"""Cybersecurity-themed UI helpers (CSS + small HTML components) for the Streamlit app."""
import streamlit as st

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=JetBrains+Mono:wght@400;600&display=swap');
:root{--bg:#070b14;--panel:#0e1626;--line:#1d2b45;--cyan:#00e5ff;--green:#00ff9d;--red:#ff3b5c;--amber:#ffc857;--text:#d6e2f5;--muted:#7c8fae;--mono:'JetBrains Mono',Consolas,monospace;--disp:'Orbitron','Segoe UI',sans-serif}
.stApp{background:radial-gradient(1000px 520px at 85% -10%,rgba(0,229,255,.13),transparent 60%),radial-gradient(800px 480px at -10% 5%,rgba(0,255,157,.08),transparent 60%),
linear-gradient(rgba(0,229,255,.035) 1px,transparent 1px) 0 0/44px 44px,linear-gradient(90deg,rgba(0,229,255,.035) 1px,transparent 1px) 0 0/44px 44px,#070b14;background-attachment:fixed}
[data-testid="stHeader"]{background:transparent}
.block-container{padding-top:1.4rem;max-width:1180px}
[data-testid="stSidebar"]{background:#0a1120;border-right:1px solid var(--line)}
h1,h2,h3{font-family:var(--disp)!important;letter-spacing:.5px}
.brand{display:flex;align-items:center;gap:10px;font-family:var(--disp);font-weight:800;color:#fff;font-size:.95rem;line-height:1.1;margin:4px 0 14px}
.brand small{display:block;color:var(--cyan);font-family:var(--mono);font-weight:400;font-size:.62rem;letter-spacing:2px}
.ticker{overflow:hidden;white-space:nowrap;border:1px solid var(--line);border-radius:8px;background:rgba(14,22,38,.8);padding:7px 0;margin-bottom:22px}
.ticker div{display:inline-block;padding-left:100%;animation:tick 38s linear infinite;font-family:var(--mono);font-size:.74rem;color:var(--muted);letter-spacing:1.5px}
.ticker b{color:var(--cyan);font-weight:600}
@keyframes tick{to{transform:translateX(-100%)}}
.pill{display:inline-block;font-family:var(--mono);font-size:.72rem;color:var(--green);border:1px solid rgba(0,255,157,.4);background:rgba(0,255,157,.07);padding:4px 12px;border-radius:20px;letter-spacing:1px}
.pill i{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--green);margin-right:7px;animation:pulse 1.6s infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(0,255,157,.7)}100%{box-shadow:0 0 0 9px transparent}}
.hero h1{font-size:2.7rem;line-height:1.12;margin:16px 0 12px;color:#fff;font-weight:800}
.grad{background:linear-gradient(90deg,var(--cyan),var(--green));-webkit-background-clip:text;background-clip:text;color:transparent}
.hero p{color:var(--muted);font-size:1.03rem;line-height:1.65;max-width:520px}
.cur{display:inline-block;width:10px;height:1em;background:var(--cyan);vertical-align:-3px;animation:blink 1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.term{border:1px solid rgba(0,229,255,.35);border-radius:12px;background:#080e1b;box-shadow:0 0 40px rgba(0,229,255,.12);overflow:hidden;position:relative}
.term-bar{display:flex;gap:6px;align-items:center;padding:9px 12px;background:#0d1628;border-bottom:1px solid var(--line);font-family:var(--mono);font-size:.7rem;color:var(--muted)}
.term-bar i{width:10px;height:10px;border-radius:50%;background:#ff5f56}.term-bar i:nth-child(2){background:#ffbd2e}.term-bar i:nth-child(3){background:#27c93f;margin-right:8px}
.term-body{padding:16px;position:relative;font-family:var(--mono);font-size:.84rem}
.scan{position:absolute;left:0;right:0;height:46px;background:linear-gradient(transparent,rgba(0,229,255,.16),transparent);animation:scan 3.4s ease-in-out infinite;pointer-events:none}
@keyframes scan{0%{top:-46px}100%{top:100%}}
.dim{color:var(--muted);margin-bottom:8px}
.msg{background:rgba(255,255,255,.03);border:1px solid var(--line);border-radius:8px;padding:12px 14px;line-height:1.8;color:#e8f0ff;font-family:var(--mono);font-size:.86rem}
mark{background:rgba(255,200,87,.2);color:var(--amber);padding:1px 4px;border-radius:3px;border-bottom:1px solid var(--amber)}
.chip{display:inline-block;border:1px solid rgba(0,229,255,.4);color:var(--cyan);background:rgba(0,229,255,.07);padding:3px 11px;border-radius:14px;margin:3px 5px 3px 0;font-size:.78rem;font-family:var(--mono)}
.gauge{--p:50;--c:#00e5ff;width:116px;height:116px;border-radius:50%;background:conic-gradient(var(--c) calc(var(--p)*1%),#1a2740 0);display:grid;place-items:center;position:relative;flex:none;filter:drop-shadow(0 0 10px var(--c))}
.gauge::before{content:"";position:absolute;inset:9px;background:#0a1220;border-radius:50%}
.gauge div{position:relative;text-align:center;font-family:var(--disp);font-weight:800;font-size:1.3rem;color:#fff}.gauge small{display:block;font-family:var(--mono);font-weight:400;font-size:.58rem;color:var(--muted);letter-spacing:1px}
.res{display:flex;gap:22px;align-items:center;border-radius:12px;padding:18px 22px;margin:8px 0 16px;background:var(--panel);border:1px solid var(--line);border-left:6px solid var(--c,#00e5ff)}
.res.scam{--c:#ff3b5c;box-shadow:0 0 30px rgba(255,59,92,.14)}.res.warn{--c:#ffc857;box-shadow:0 0 30px rgba(255,200,87,.12)}
.chip.flag{border-color:rgba(255,59,92,.5);color:#ffb3c0;background:rgba(255,59,92,.08)}
.note{border:1px dashed var(--line);border-radius:10px;padding:10px 14px;color:var(--muted);font-size:.85rem;margin:6px 0 14px}.res.ok{--c:#00ff9d;box-shadow:0 0 30px rgba(0,255,157,.10)}
.res h3{margin:0 0 6px;color:var(--c);font-size:1.5rem}.res span{color:var(--muted);font-family:var(--mono);font-size:.82rem}
.sec{font-family:var(--disp);color:#fff;font-size:1.25rem;margin:44px 0 4px}.sec:before{content:"// ";color:var(--cyan)}
.sub{color:var(--muted);margin-bottom:16px}
.grid{display:grid;gap:14px}.g4{grid-template-columns:repeat(4,1fr)}.g3{grid-template-columns:repeat(3,1fr)}
.card{background:linear-gradient(160deg,rgba(17,28,48,.95),rgba(10,17,30,.95));border:1px solid var(--line);border-radius:12px;padding:16px 18px;transition:.25s}
.card:hover{border-color:var(--cyan);transform:translateY(-3px);box-shadow:0 8px 28px rgba(0,229,255,.12)}
.card .ic{font-size:1.5rem}.card h4{margin:8px 0 4px;color:#fff;font-size:.98rem}.card p{margin:0;color:var(--muted);font-size:.85rem;line-height:1.5}
.stat b{display:block;font-family:var(--disp);font-size:1.9rem;color:var(--cyan)}.stat span{color:var(--muted);font-family:var(--mono);font-size:.74rem;letter-spacing:1px}
.flow{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;counter-reset:s}
.flow .card{position:relative;text-align:center}.flow .card:before{counter-increment:s;content:"0" counter(s);font-family:var(--mono);color:var(--cyan);font-size:.72rem}
.bar{display:flex;align-items:center;gap:12px;margin:10px 0;font-family:var(--mono);font-size:.8rem;color:var(--text)}
.bar em{flex:none;width:120px;font-style:normal}.bar div{flex:1;height:10px;border-radius:6px;background:#15213a;overflow:hidden}.bar div i{display:block;height:100%;border-radius:6px;background:linear-gradient(90deg,var(--cyan),var(--green))}
.alert{border:1px solid rgba(255,59,92,.5);background:rgba(255,59,92,.07);border-radius:12px;padding:16px 20px;color:#ffc2cc;margin-top:34px}.alert b{color:#fff;font-family:var(--disp)}
.foot{margin-top:30px;padding-top:14px;border-top:1px solid var(--line);color:var(--muted);font-family:var(--mono);font-size:.72rem;text-align:center}
.stButton>button,.stFormSubmitButton>button{border-radius:8px;font-family:var(--mono);border:1px solid var(--line);background:#0f1a2e;color:var(--text);transition:.2s}
.stButton>button:hover{border-color:var(--cyan);color:var(--cyan);box-shadow:0 0 14px rgba(0,229,255,.25)}
button[data-testid="stBaseButton-primary"],.stButton>button[kind="primary"]{background:linear-gradient(90deg,#00b8d4,#00e5a0);color:#021018;font-weight:700;border:none}
button[data-testid="stBaseButton-primary"]:hover{color:#021018;box-shadow:0 0 22px rgba(0,229,255,.5)}
.stTextArea textarea,.stTextInput input{background-color:#0a1220!important;border:1px solid var(--line)!important;color:#e8f0ff!important;font-family:var(--mono)!important}
.stTextArea textarea:focus,.stTextInput input:focus{border-color:var(--cyan)!important;box-shadow:0 0 0 1px var(--cyan),0 0 16px rgba(0,229,255,.25)!important}
[data-testid="stMetric"]{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
[data-testid="stMetricValue"]{font-family:var(--disp);color:var(--cyan)}
button[data-baseweb="tab"]{font-family:var(--mono)}

.st-key-authcard{border:1.5px solid var(--cyan);border-radius:28px;padding:22px 30px 26px;background:linear-gradient(170deg,rgba(8,20,34,.92),rgba(5,12,22,.95));box-shadow:0 0 50px rgba(0,229,255,.14),inset 0 0 40px rgba(0,229,255,.04)}
.authhead{text-align:center}.authhead h2{font-size:2.1rem;margin:8px 0 4px;color:#fff}.authhead p{color:var(--text);margin:0 0 14px}
.st-key-authmode div[role="radiogroup"]{display:flex;gap:4px;border:1px solid var(--line);border-radius:14px;padding:4px;background:#0a1220}
.st-key-authmode div[role="radiogroup"] label{flex:1;justify-content:center;border-radius:10px;padding:9px 0;margin:0;cursor:pointer}
.st-key-authmode div[role="radiogroup"] label>div:first-child{display:none}
.st-key-authmode div[role="radiogroup"] label:has(input:checked){background:linear-gradient(90deg,#00e5ff,#00e5c0)}
.st-key-authmode div[role="radiogroup"] label:has(input:checked) p{color:#021018!important;font-weight:700}
.st-key-authmode p{color:var(--muted);font-weight:600;font-size:1rem}
.st-key-li_e input,.st-key-rg_e input{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='%237c8fae' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='5' width='18' height='14' rx='2'/%3E%3Cpath d='m3 7 9 6 9-6'/%3E%3C/svg%3E")!important;background-repeat:no-repeat!important;background-position:14px center!important;padding-left:48px!important}
.st-key-li_p input,.st-key-rg_p input{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='%237c8fae' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='5' y='11' width='14' height='9' rx='2'/%3E%3Cpath d='M8 11V8a4 4 0 0 1 8 0v3'/%3E%3C/svg%3E")!important;background-repeat:no-repeat!important;background-position:14px center!important;padding-left:48px!important}
.st-key-authcard .stTextInput input{height:3rem;border-radius:12px!important}
.st-key-authcard button[kind="primary"],.st-key-authcard button[data-testid="stBaseButton-primary"]{height:3.2rem;width:100%;border-radius:16px;font-size:1.1rem;font-family:var(--disp);box-shadow:0 0 24px rgba(0,229,200,.3)}
.authnote{border-top:1px solid var(--line);margin-top:18px;padding-top:16px;text-align:center;color:var(--muted);font-size:.92rem}
.authleft h1{font-size:3.3rem;line-height:1.1;margin:10px 0 12px;color:#fff;font-weight:800}
.authleft .tag{font-size:1.1rem;color:var(--text)}
.authleft .stay{font-family:var(--disp);font-size:1.35rem;color:#fff;text-align:center;margin:6px 0 18px}
.fl{animation:fl 4s ease-in-out infinite}@keyframes fl{50%{transform:translateY(-9px)}}
.glowring{animation:gl 2.6s ease-in-out infinite}@keyframes gl{50%{opacity:.35}}
.pills{display:flex;gap:10px;flex-wrap:wrap;justify-content:center}.pills span{border:1px solid rgba(0,229,255,.55);border-radius:14px;padding:8px 14px;color:#e8f0ff;font-size:.82rem;background:rgba(0,229,255,.05)}
.tagline{display:flex;align-items:center;gap:18px;justify-content:center;color:var(--muted);font-style:italic;margin-top:26px}.tagline:before,.tagline:after{content:"";height:1px;width:160px;background:var(--line)}
@media(max-width:850px){.g4,.g3,.flow{grid-template-columns:1fr 1fr}.hero h1{font-size:2rem}.res{flex-direction:column;text-align:center}}
"""

LOGO = ('<svg width="34" height="34" viewBox="0 0 24 24" fill="none"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">'
        '<stop stop-color="#00e5ff"/><stop offset="1" stop-color="#00ff9d"/></linearGradient></defs>'
        '<path d="M12 2 4 5v6c0 5 3.4 9.3 8 11 4.6-1.7 8-6 8-11V5l-8-3Z" stroke="url(#lg)" stroke-width="1.6"/>'
        '<path d="m8.5 12 2.4 2.4 4.6-4.8" stroke="url(#lg)" stroke-width="1.8" stroke-linecap="round"/></svg>')


def html(s: str):
    """Render HTML safely through markdown (strip indentation / newlines so it is not parsed as a code block)."""
    st.markdown("".join(l.strip() for l in s.splitlines()), unsafe_allow_html=True)


def inject():
    html(f"<style>{CSS}</style>")


def brand():
    html(f'<div class="brand">{LOGO}<div>ScamTrace<small>AI THREAT SHIELD</small></div></div>')


def header(title, sub=""):
    html(f'<span class="pill"><i></i>SYSTEM ONLINE</span><h2 style="margin:10px 0 2px;color:#fff">{title}</h2>'
         f'<div class="sub">{sub}</div>')


def gauge(pct, color):
    return f'<div class="gauge" style="--p:{pct:.0f};--c:{color}"><div>{pct:.0f}%<small>CONFIDENCE</small></div></div>'


def bars(rows):
    """rows: [(label, value 0-1)]"""
    return "".join(f'<div class="bar"><em>{l}</em><div><i style="width:{v*100:.1f}%"></i></div><span>{v*100:.1f}%</span></div>' for l, v in rows)
