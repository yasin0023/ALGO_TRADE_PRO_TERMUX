#!/usr/bin/env python3
"""Animated, read-only Streamlit dashboard for the MT5 demo bot."""
import json, time
from pathlib import Path
import streamlit as st

BASE = Path(__file__).resolve().parent
DATA = BASE / "termux_demo_panel.json"
STATE = BASE / "termux_demo_state.json"

st.set_page_config(page_title="ALGO TRADE PRO", page_icon="📊", layout="wide")
st.markdown("""
<style>
.stApp{background:radial-gradient(ellipse at 50% 0%,#102b2b 0%,#101315 48%,#0b0d10 100%);color:#eef5f2}
.block-container{max-width:1100px;padding-top:1rem;padding-bottom:2rem}
[data-testid="stMetric"]{background:#151c20;border:1px solid #27343a;border-radius:15px;padding:14px}
[data-testid="stMetricLabel"]{color:#9eafb4}
div[data-testid="stDataFrame"]{border:1px solid #27373d;border-radius:14px;overflow:hidden}
.hero{display:flex;flex-direction:column;align-items:center;text-align:center;padding:12px 8px 20px}
.brand{font-size:clamp(25px,5vw,42px);font-weight:900;letter-spacing:1px}
.sub{color:#9aadb0;font-size:12px;letter-spacing:2px;text-transform:uppercase}
.ring{--tone:#9aa8ad;position:relative;width:min(72vw,310px);height:min(72vw,310px);border-radius:50%;display:grid;place-items:center;margin:18px auto;background:conic-gradient(from 0deg,var(--tone),#123c37 22%,#1aa9c6 45%,#123c37 67%,var(--tone));animation:spin 9s linear infinite;box-shadow:0 0 28px color-mix(in srgb,var(--tone) 35%,transparent),inset 0 0 18px #071012}
.ring:before{content:"";position:absolute;inset:12px;border-radius:50%;background:conic-gradient(from 180deg,transparent 0 20%,color-mix(in srgb,var(--tone) 45%,transparent) 24%,transparent 38% 60%,#12a9c7 70%,transparent 84%);animation:spin 5s linear infinite reverse}
.ring:after{content:"";position:absolute;inset:25px;border-radius:50%;background:#0d1519;border:2px solid #1d4549;box-shadow:inset 0 0 28px #000}
.core{position:relative;z-index:2;display:flex;flex-direction:column;align-items:center;gap:8px}
.mini{font-size:12px;color:#a8bec0;letter-spacing:2px;font-weight:700}
.amount{font-size:clamp(34px,7vw,52px);font-weight:900;line-height:1.05;color:var(--tone);text-shadow:0 0 18px color-mix(in srgb,var(--tone) 40%,transparent)}
.caption{font-size:12px;color:#a8bec0}
.badge{border:1px solid #31504b;background:#10231f;color:#70e9b6;border-radius:30px;padding:7px 15px;font-weight:700;font-size:11px;letter-spacing:1px}
.badge.off{border-color:#653b42;background:#2b171b;color:#ff8790}
.section{font-size:20px;font-weight:850;margin:22px 0 10px}
.tile{background:linear-gradient(145deg,#172126,#11171b);border:1px solid #29373d;border-radius:15px;padding:14px 16px;min-height:88px}
.tile .label{color:#91a5aa;font-size:11px;text-transform:uppercase;letter-spacing:1px}
.tile .value{font-size:21px;font-weight:800;margin-top:6px;overflow-wrap:anywhere}
.tile .hint{font-size:12px;color:#8ea0a5;margin-top:3px}
.trade{background:#151e22;border:1px solid #2b393e;border-radius:13px;padding:12px 14px;margin:7px 0}
.tradehead{display:flex;justify-content:space-between;gap:8px;font-weight:800}
.green{color:#36dfa0}.red{color:#ff6876}.muted{color:#8fa2a7;font-size:12px}
@keyframes spin{to{transform:rotate(360deg)}}
@media(prefers-reduced-motion:reduce){.ring,.ring:before{animation:none}}
</style>
""", unsafe_allow_html=True)

refresh = st.sidebar.selectbox("Otomatik yenileme", [0, 3, 5, 10, 30], index=2,
    format_func=lambda x: "Kapalı" if x == 0 else f"{x} saniye")
if not DATA.exists():
    st.warning("Panel veri dosyası bulunamadı. Demo botunun çalıştığından emin olun.")
    st.stop()
try:
    data = json.loads(DATA.read_text(encoding="utf-8"))
except Exception as e:
    st.error(f"Panel verisi okunamadı: {e}")
    st.stop()
try:
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
except Exception:
    state = {}

account = data.get("account") or {}
positions = data.get("positions") or []
orders = state.get("trades") or []
status = str(data.get("status", "UNKNOWN")).upper()
currency = str(account.get("currency", account.get("account_currency", "USD")))
def number(obj, *keys):
    for key in keys:
        try:
            v = obj.get(key) if isinstance(obj, dict) else None
            if v is not None: return float(v)
        except (TypeError, ValueError): pass
    return 0.0
def field(obj, *keys, default="-"):
    for key in keys:
        if isinstance(obj, dict) and obj.get(key) is not None: return obj[key]
    return default
def fmt(v):
    return f"{v:,.2f} {currency}"

open_pl = sum(number(x,"profit")+number(x,"swap")+number(x,"commission") for x in positions)
wins = sum(1 for x in positions if number(x,"profit")+number(x,"swap")+number(x,"commission") > 0)
losses = sum(1 for x in positions if number(x,"profit")+number(x,"swap")+number(x,"commission") < 0)
tone = "#22d889" if open_pl > 0.000001 else "#ff5968" if open_pl < -0.000001 else "#9aa8ad"
balance = number(account,"balance")
equity = number(account,"equity")
free_margin = number(account,"margin_free","free_margin")
status_text = "● ROBOT AKTİF" if status == "RUNNING" else "● ROBOT: " + status

st.markdown(f"""
<div class="hero">
 <div class="brand">📊 ALGO TRADE PRO</div>
 <div class="sub">MT5 DEMO • LIVE TRADING MONITOR</div>
 <div class="ring" style="--tone:{tone}">
  <div class="core">
   <div class="mini">AÇIK POZİSYON KÂR / ZARAR</div>
   <div class="amount">{open_pl:+,.2f}</div>
   <div class="caption">{currency} • {len(positions)} AÇIK POZİSYON</div>
   <div class="badge {'off' if status != 'RUNNING' else ''}">{status_text}</div>
  </div>
 </div>
 <div class="sub">Halka açık pozisyonların anlık net sonucu</div>
</div>
""", unsafe_allow_html=True)

st.markdown('<div class="section">💰 Hesap özeti</div>', unsafe_allow_html=True)
cols = st.columns(4)
cards = [
    ("BAKİYE",fmt(balance),"Hesap bakiyesi"),
    ("ÖZKAYNAK",fmt(equity),"Anlık hesap değeri"),
    ("SERBEST TEMİNAT",fmt(free_margin),"Kullanılabilir teminat"),
    ("AÇIK POZİSYON",str(len(positions)),f"{wins} kârda • {losses} zararda"),
]
for col,(label,value,hint) in zip(cols,cards):
    with col:
        st.markdown(f'<div class="tile"><div class="label">{label}</div><div class="value">{value}</div><div class="hint">{hint}</div></div>',unsafe_allow_html=True)

st.markdown('<div class="section">⚡ Açık demo işlemleri</div>', unsafe_allow_html=True)
if positions:
    rows=[]
    for x in positions:
        pl=number(x,"profit")+number(x,"swap")+number(x,"commission")
        rows.append({"Sembol":field(x,"symbol"),"Yön":field(x,"type","side","position_type"),
          "Lot":field(x,"volume"),"Açılış":field(x,"price_open","price"),
          "Anlık fiyat":field(x,"price_current","current_price"),
          "Kâr/Zarar":f"{pl:+.2f} {currency}","Stop Loss":field(x,"sl"),
          "Take Profit":field(x,"tp"),"Ticket":field(x,"ticket","id")})
    st.dataframe(rows,use_container_width=True,hide_index=True)
else:
    st.info("Şu anda açık MT5 demo pozisyonu yok. Bot yeni sinyal bekliyor olabilir.")

st.markdown('<div class="section">📚 Bot emir kayıtları</div>', unsafe_allow_html=True)
st.caption("Aşağıdaki liste botun kaydettiği emir gönderim kayıtlarıdır; kapanmış işlemlerin kesinleşmiş kâr/zarar geçmişi değildir.")
if orders:
    recent=list(reversed(orders[-15:]))
    for item in recent:
        side=str(field(item,"side",default="")).upper()
        cls="green" if side=="BUY" else "red" if side=="SELL" else "muted"
        st.markdown(f"""
        <div class="trade">
          <div class="tradehead"><span>{field(item,'symbol')} · <span class="{cls}">{side}</span></span>
          <span class="muted">{field(item,'volume')} lot</span></div>
          <div class="muted">{field(item,'time')} · Emir gönderimi kaydedildi</div>
        </div>""",unsafe_allow_html=True)
else:
    st.info("Henüz bot tarafından kaydedilmiş bir emir bulunmuyor.")

st.markdown('<div class="section">🛰️ Sistem durumu</div>', unsafe_allow_html=True)
a,b=st.columns(2)
with a:
    st.markdown(f'<div class="tile"><div class="label">SON BOT MESAJI</div><div class="value" style="font-size:16px">{data.get("note","-")}</div><div class="hint">Güncelleme: {data.get("updated_at","-")}</div></div>',unsafe_allow_html=True)
with b:
    st.markdown(f'<div class="tile"><div class="label">DEMO SUNUCUSU</div><div class="value" style="font-size:16px">{field(account,"server","server_name",default="MetaQuotes-Demo")}</div><div class="hint">{field(account,"company",default="")} • Salt okunur panel</div></div>',unsafe_allow_html=True)

st.caption("Panel yalnızca görüntüleme yapar; emir göndermez. Kâr/zarar değeri açık MT5 pozisyonlarından hesaplanır.")
if refresh:
    time.sleep(refresh)
    st.rerun()
