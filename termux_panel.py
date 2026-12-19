#!/usr/bin/env python3
"""Animated, read-only Streamlit dashboard for the MT5 demo account."""
import json, time
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="ALGO TRADE PRO", page_icon="📊", layout="wide")
st.markdown("""
<style>
:root{color-scheme:dark}
.stApp{background:radial-gradient(ellipse at 50% 0%,#102b2b 0%,#101315 48%,#0b0d10 100%);color:#eef5f2}
.block-container{max-width:1100px;padding-top:1.1rem}
[data-testid="stMetric"]{background:#151c20;border:1px solid #27343a;border-radius:15px;padding:15px}
[data-testid="stMetricLabel"]{color:#9eafb4}
div[data-testid="stDataFrame"]{border:1px solid #27343a;border-radius:14px;overflow:hidden}
.hero{display:flex;flex-direction:column;align-items:center;text-align:center;padding:14px 8px 22px}
.brand{font-size:clamp(25px,5vw,42px);font-weight:900;letter-spacing:1px;margin:2px 0 4px}
.sub{color:#9aadb0;font-size:13px;letter-spacing:2px;text-transform:uppercase}
.ring{--tone:#22d889;position:relative;width:min(76vw,330px);height:min(76vw,330px);border-radius:50%;display:grid;place-items:center;margin:20px auto 14px;background:conic-gradient(from 0deg,var(--tone),#123c37 22%,#1aa9c6 45%,#123c37 67%,var(--tone));animation:spin 9s linear infinite;box-shadow:0 0 28px color-mix(in srgb,var(--tone) 35%,transparent),inset 0 0 18px #071012}
.ring:before{content:"";position:absolute;inset:12px;border-radius:50%;background:conic-gradient(from 180deg,transparent 0 20%,color-mix(in srgb,var(--tone) 45%,transparent) 24%,transparent 38% 60%,#12a9c7 70%,transparent 84%);animation:spin 5s linear infinite reverse}
.ring:after{content:"";position:absolute;inset:25px;border-radius:50%;background:#0d1519;border:2px solid #1d4549;box-shadow:inset 0 0 28px #000}
.core{position:relative;z-index:2;display:flex;flex-direction:column;align-items:center;gap:7px}
.core .mini{font-size:13px;color:#a8bec0;letter-spacing:2px;font-weight:700}
.core .amount{font-size:clamp(34px,7vw,54px);font-weight:900;line-height:1.05;color:var(--tone);text-shadow:0 0 18px color-mix(in srgb,var(--tone) 40%,transparent)}
.core .caption{font-size:12px;color:#a8bec0}
.pill{display:inline-block;border:1px solid #31504b;background:#10231f;color:#70e9b6;border-radius:30px;padding:7px 16px;font-weight:700;font-size:12px;letter-spacing:1px}
.pill.bad{border-color:#653b42;background:#2b171b;color:#ff8790}
.pill.idle{border-color:#46545b;background:#20272c;color:#b8c4c9}
.section{font-size:20px;font-weight:800;margin:18px 0 10px}
.tile{background:linear-gradient(145deg,#172126,#11171b);border:1px solid #29373d;border-radius:15px;padding:14px 16px;height:100%}
.tile .label{color:#91a5aa;font-size:12px;text-transform:uppercase;letter-spacing:1px}
.tile .value{font-size:22px;font-weight:800;margin-top:5px}
.tile .hint{font-size:12px;color:#8ea0a5;margin-top:2px}
@keyframes spin{to{transform:rotate(360deg)}}
@media(prefers-reduced-motion:reduce){.ring,.ring:before{animation:none}}
</style>
""", unsafe_allow_html=True)

p = Path(__file__).with_name("termux_demo_panel.json")
refresh = st.sidebar.selectbox("Otomatik yenileme", [0, 3, 5, 10, 30], index=2,
    format_func=lambda x: "Kapalı" if x == 0 else f"{x} saniye")
if not p.exists():
    st.warning("Panel veri dosyası henüz oluşmadı. termux_demo_bot.py çalışıyor olmalı.")
    st.stop()
try:
    data = json.loads(p.read_text(encoding="utf-8"))
except Exception as e:
    st.error(f"Panel verisi okunamadı: {e}")
    st.stop()

account = data.get("account") or {}
positions = data.get("positions") or []
status = str(data.get("status", "UNKNOWN")).upper()
currency = str(account.get("currency", account.get("account_currency", "USD")))
def num(obj, *keys):
    for key in keys:
        try:
            value = obj.get(key) if isinstance(obj, dict) else None
            if value is not None: return float(value)
        except (TypeError, ValueError): pass
    return 0.0
def field(obj, *keys, default="-"):
    for key in keys:
        if isinstance(obj, dict) and obj.get(key) is not None: return obj[key]
    return default

profit = sum(num(x, "profit") + num(x, "swap") + num(x, "commission") for x in positions)
wins = sum(1 for x in positions if num(x, "profit") + num(x, "swap") + num(x, "commission") > 0)
losses = sum(1 for x in positions if num(x, "profit") + num(x, "swap") + num(x, "commission") < 0)
tone = "#22d889" if profit > 0.000001 else "#ff5968" if profit < -0.000001 else "#9aa8ad"
sign = "+" if profit > 0 else ""
ring_class = "pill" if status == "RUNNING" else "pill bad"
status_text = "● ROBOT AKTİF" if status == "RUNNING" else "● ROBOT DURUMU: " + status

st.markdown(f"""
<div class="hero">
 <div class="brand">📊 ALGO TRADE PRO</div>
 <div class="sub">MT5 DEMO • LIVE TRADING MONITOR</div>
 <div class="ring" style="--tone:{tone}">
  <div class="core">
   <div class="mini">TOPLAM AÇIK K/Z</div>
   <div class="amount">{sign}{profit:,.2f}</div>
   <div class="caption">{currency} • {len(positions)} AÇIK POZİSYON</div>
   <div class="pill {'bad' if status != 'RUNNING' else ''}">{status_text}</div>
  </div>
 </div>
 <div class="sub">Açık pozisyonların anlık net sonucu</div>
</div>
""", unsafe_allow_html=True)

balance = num(account, "balance")
equity = num(account, "equity")
margin_free = num(account, "margin_free", "free_margin")
cols = st.columns(4)
cards = [
    ("BAKİYE", f"{balance:,.2f} {currency}", "Hesap bakiyesi"),
    ("ÖZKAYNAK", f"{equity:,.2f} {currency}", "Anlık hesap değeri"),
    ("KÂRDA / ZARARDA", f"{wins} / {losses}", "Açık işlemler"),
    ("SERBEST TEMİNAT", f"{margin_free:,.2f} {currency}", "Kullanılabilir teminat"),
]
for col, (label, value, hint) in zip(cols, cards):
    with col:
        st.markdown(f'<div class="tile"><div class="label">{label}</div><div class="value">{value}</div><div class="hint">{hint}</div></div>', unsafe_allow_html=True)

st.markdown('<div class="section">⚡ Açık demo işlemleri</div>', unsafe_allow_html=True)
if positions:
    rows = []
    for x in positions:
        pl = num(x, "profit") + num(x, "swap") + num(x, "commission")
        rows.append({
            "Sembol": field(x, "symbol"),
            "Yön": field(x, "type", "side", "position_type"),
            "Lot": field(x, "volume"),
            "Açılış": field(x, "price_open", "price"),
            "Anlık fiyat": field(x, "price_current", "current_price"),
            "Kâr/Zarar": f"{pl:+.2f} {currency}",
            "SL": field(x, "sl"), "TP": field(x, "tp"),
            "Ticket": field(x, "ticket", "id")
        })
    st.dataframe(rows, use_container_width=True, hide_index=True)
else:
    st.info("Şu anda açık MT5 demo pozisyonu yok. Bot sinyal bekliyor olabilir.")

st.markdown('<div class="section">🛰️ Bot ve hesap durumu</div>', unsafe_allow_html=True)
left, right = st.columns(2)
with left:
    st.markdown(f'<div class="tile"><div class="label">SON BOT MESAJI</div><div class="value" style="font-size:16px">{data.get("note","-")}</div><div class="hint">Son güncelleme: {data.get("updated_at","-")}</div></div>', unsafe_allow_html=True)
with right:
    st.markdown(f'<div class="tile"><div class="label">HESAP / SUNUCU</div><div class="value" style="font-size:16px">{field(account,"server","server_name",default="MetaQuotes-Demo")}</div><div class="hint">{field(account,"company",default="")} • Salt okunur panel</div></div>', unsafe_allow_html=True)
with st.expander("Hesap ayrıntıları"):
    st.json({k:v for k,v in account.items() if not any(s in k.lower() for s in ("password","token","secret"))})
st.caption("Gösterilen K/Z, MT5 açık pozisyonlarından alınır. Panel emir göndermez; halka açık pozisyonların net sonucuna göre renk değiştirir.")
if refresh:
    time.sleep(refresh)
    st.rerun()
