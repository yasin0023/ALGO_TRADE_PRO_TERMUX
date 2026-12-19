#!/usr/bin/env python3
"""Read-only Streamlit panel for Termux MT5 demo bot."""
import json, time
from pathlib import Path
import streamlit as st

st.set_page_config(page_title='ALGO TRADE PRO • Demo',page_icon='📊',layout='wide')
st.title('📊 ALGO TRADE PRO')
st.caption('Termux MT5 Demo • Salt okunur izleme paneli')
p=Path(__file__).with_name('termux_demo_panel.json')
refresh=st.sidebar.selectbox('Yenileme',[0,5,10,30],index=2,format_func=lambda x:'Kapalı' if x==0 else f'{x} saniye')
if not p.exists():
    st.warning('Henüz bot veri dosyası oluşturmadı. Önce termux_demo_bot.py çalışıyor olmalı.')
    st.stop()
try: data=json.loads(p.read_text(encoding='utf-8'))
except Exception as e:
    st.error(f'Panel verisi okunamadı: {e}')
    st.stop()
account=data.get('account') or {}
positions=data.get('positions') or []
status=data.get('status','UNKNOWN')
st.success('Bot çalışıyor' if status=='RUNNING' else f'Bot durumu: {status}')
st.caption(f"Son güncelleme: {data.get('updated_at','-')} | {data.get('note','')}")
def pick(d,*keys,default='-'):
    for k in keys:
        if isinstance(d,dict) and d.get(k) is not None: return d[k]
    return default
a,b,c,d=st.columns(4)
a.metric('Bakiye',f"{pick(account,'balance'):,.2f} {pick(account,'currency',default='')}")
b.metric('Özkaynak',f"{pick(account,'equity'):,.2f} {pick(account,'currency',default='')}")
c.metric('Serbest teminat',str(pick(account,'margin_free','free_margin')))
d.metric('Açık pozisyon',str(len(positions)))
st.subheader('Açık demo işlemleri')
if positions:
    rows=[]
    for x in positions:
        rows.append({'Sembol':pick(x,'symbol'),'Yön':pick(x,'type','side','position_type'),'Lot':pick(x,'volume'),
          'Açılış':pick(x,'price_open','price'),'Anlık fiyat':pick(x,'price_current','current_price'),
          'Kâr/Zarar':pick(x,'profit'),'Stop Loss':pick(x,'sl'),'Take Profit':pick(x,'tp'),'Ticket':pick(x,'ticket','id')})
    st.dataframe(rows,use_container_width=True,hide_index=True)
else: st.info('Şu anda açık MT5 demo pozisyonu yok. Bot sinyal bekliyor olabilir.')
st.subheader('Hesap bilgileri')
st.json({k:v for k,v in account.items() if not any(s in k.lower() for s in ('password','token','secret'))})
st.caption('Bu panel emir göndermez; yalnızca Termux botunun yazdığı MT5 demo verilerini gösterir.')
if refresh:
    time.sleep(refresh)
    st.rerun()
