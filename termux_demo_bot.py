#!/usr/bin/env python3
"""Guarded MT5 Web Terminal demo trader for Termux.
Separate state file; never touches the existing paper portfolio.
"""
import os, json, time, asyncio, inspect, math
from datetime import datetime, timezone, timedelta
from pathlib import Path
from pymt5 import MT5WebClient

BASE_DIR = Path(__file__).resolve().parent
STATE = BASE_DIR / "termux_demo_state.json"
LOG = BASE_DIR / "termux_demo_bot.log"
PANEL_OUT = BASE_DIR / "termux_demo_panel.json"
RISK = float(os.getenv("BOT_RISK_PCT", "0.25")) / 100.0
DAILY_STOP = float(os.getenv("BOT_DAILY_STOP_PCT", "1.0")) / 100.0
MAX_POSITIONS = int(os.getenv("BOT_MAX_POSITIONS", "2"))
INTERVAL = int(os.getenv("BOT_INTERVAL", "60"))
MAX_SPREAD_POINTS = float(os.getenv("BOT_MAX_SPREAD_POINTS", "35"))
SYMBOLS = [s.strip() for s in os.getenv("BOT_SYMBOLS", "EURUSD,GBPUSD,USDJPY,XAUUSD,BTCUSD,ETHUSD").split(",") if s.strip()]
MAGIC = 20261220

def log(msg):
    line = f"{datetime.now().astimezone().isoformat(timespec='seconds')} | {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f: f.write(line + "\n")

def as_map(obj):
    if isinstance(obj, dict): return obj
    for method in ("model_dump", "dict", "to_dict"):
        fn=getattr(obj, method, None)
        if callable(fn):
            try:
                data=fn()
                if isinstance(data, dict): return data
            except Exception: pass
    try: return vars(obj)
    except Exception: return {}

def val(obj, *names, default=None):
    data=as_map(obj)
    for n in names:
        if n in data: return data[n]
        if hasattr(obj, n):
            try: return getattr(obj, n)
            except Exception: pass
    return default

def truthy(x):
    if isinstance(x, bool): return x
    if isinstance(x, (int,float)): return x != 0
    if isinstance(x, str): return x.strip().lower() in ("1","true","yes","on","allowed")
    return False

def clean_value(x):
    if isinstance(x, (str,int,float,bool)) or x is None: return x
    if isinstance(x, dict): return {str(k):clean_value(v) for k,v in x.items()}
    if isinstance(x, (list,tuple)): return [clean_value(v) for v in x]
    try: return {str(k):clean_value(v) for k,v in vars(x).items() if not str(k).startswith('_')}
    except Exception: return str(x)

def write_panel_snapshot(account, positions, status='RUNNING', note=''):
    snapshot={'updated_at':datetime.now(timezone.utc).isoformat(),'status':status,'note':note,
              'account':clean_value(account),'positions':[clean_value(p) for p in (positions or [])],
              'source':'MT5 Web Terminal demo'}
    tmp=PANEL_OUT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(snapshot,ensure_ascii=False,indent=2,default=str))
    tmp.replace(PANEL_OUT)
def load_state():
    if STATE.exists():
        try: return json.loads(STATE.read_text())
        except Exception: pass
    return {"date": datetime.now(timezone.utc).date().isoformat(), "day_start": None, "trades": []}

def save_state(s): STATE.write_text(json.dumps(s, indent=2))

def ema(xs, period):
    k=2/(period+1); out=xs[0]
    for x in xs[1:]: out=x*k+out*(1-k)
    return out

def signal_from_rates(rates):
    if not rates or len(rates) < 230: return None
    closes=[float(val(x,"close",default=0)) for x in rates]
    highs=[float(val(x,"high",default=0)) for x in rates]
    lows=[float(val(x,"low",default=0)) for x in rates]
    if not all(closes[-220:]): return None
    fast, slow = ema(closes[-220:],50), ema(closes[-220:],200)
    prior_high=max(highs[-21:-1]); prior_low=min(lows[-21:-1])
    last=closes[-1]
    if fast > slow and last > prior_high: return "BUY"
    if fast < slow and last < prior_low: return "SELL"
    return None

async def main():
    uri=os.environ["PYMT5_SERVER"]
    login=int(os.environ["PYMT5_LOGIN"])
    password=os.environ["PYMT5_PASSWORD"]
    state=load_state()
    async with MT5WebClient(uri=uri) as c:
        await c.login(login, password)
        # pymt5 1.1.x documents account_info() as a dict and terminal_info()
        # as the best-effort source for server/trading-right metadata.
        account=await c.account_info()
        terminal={}
        try:
            terminal=await c.terminal_info()
        except Exception as e:
            log(f"terminal_info alınamadı: {type(e).__name__}: {e}")
        account_map=as_map(account)
        terminal_map=as_map(terminal)
        demo_flag=val(account,"demo","is_demo","demo_account",default=False)
        account_server=str(val(account,"server","server_name",default="") or "")
        terminal_server=str(val(terminal,"server","server_name",default="") or "")
        mode=str(val(account,"trade_mode","account_mode","account_type",default="") or "").upper()
        combined_server=(account_server+" "+terminal_server).upper()
        is_demo=truthy(demo_flag) or "DEMO" in mode or "DEMO" in combined_server
        if not is_demo:
            safe_account={k:v for k,v in account_map.items() if any(t in str(k).lower() for t in
                ("demo","mode","server","trade_allowed","balance","equity","currency","login"))}
            safe_terminal={k:v for k,v in terminal_map.items() if any(t in str(k).lower() for t in
                ("demo","mode","server","trade_allowed","tradeapi","connected"))}
            log(f"Demo doğrulaması başarısız. account_info={safe_account}; terminal_info={safe_terminal}")
            raise RuntimeError("GÜVENLİK KİLİDİ: Sunucu MetaQuotes-Demo/demo olarak doğrulanmadı; emir gönderilmeyecek.")
        allowed=val(terminal,"trade_allowed","trade_allowed_flag","trading_allowed",
                    default=val(account,"trade_allowed","trade_allowed_flag","trading_allowed",default=True))
        if not truthy(allowed):
            raise RuntimeError("Hesapta işlem izni kapalı. Emir gönderilmeyecek.")
        balance=float(val(account,"balance",default=0) or 0)
        equity=float(val(account,"equity",default=balance) or balance)
        log(f"DEMO bağlantısı doğrulandı | bakiye={balance:.2f} {val(account,'currency',default='')} | özsermaye={equity:.2f}")
        try:
            initial_positions=await c.positions_get() or []
            write_panel_snapshot(account,initial_positions,'RUNNING','Demo bağlantısı aktif; tarama sürüyor.')
        except Exception as pe:
            log(f'Panel ilk verisi yazılamadı: {pe}')
        while True:
            today=datetime.now(timezone.utc).date().isoformat()
            if state.get("date") != today:
                state={"date":today,"day_start":equity,"trades":[]}
            if state.get("day_start") is None: state["day_start"]=equity
            day_loss=max(0.0, float(state["day_start"])-equity)
            if day_loss >= float(state["day_start"])*DAILY_STOP:
                log("GÜNLÜK ZARAR SINIRI doldu; yeni emirler durduruldu.")
                await asyncio.sleep(INTERVAL); continue
            try:
                positions=await c.positions_get()
                positions=positions or []
                if len(positions) >= MAX_POSITIONS:
                    log(f"Açık pozisyon sınırı: {len(positions)}/{MAX_POSITIONS}")
                else:
                    for symbol in SYMBOLS:
                        if len(positions) >= MAX_POSITIONS: break
                        if any(str(val(p,"symbol",default=""))==symbol for p in positions): continue
                        try:
                            info=await c.get_full_symbol_info(symbol)
                            rates=None
                            rate_errors=[]
                            for fmt in ("standard","extended"):
                                try:
                                    candidate=await c.get_rates(symbol, 15, int(time.time())-60*60*24*12, int(time.time()), bar_format=fmt)
                                    # Reject structurally implausible decodes rather than trading on guessed data.
                                    if candidate and len(candidate)>=230:
                                        ts=[int(val(x,"time",default=0) or 0) for x in candidate[-20:]]
                                        px=[float(val(x,"close",default=0) or 0) for x in candidate[-20:]]
                                        now=int(time.time())
                                        sane=(all(1_400_000_000 < t <= now+86400 for t in ts)
                                              and all(p>0 and math.isfinite(p) for p in px)
                                              and all(ts[i] < ts[i+1] for i in range(len(ts)-1)))
                                        if sane:
                                            rates=candidate
                                            log(f"{symbol}: {fmt} mum formatı makul veriyle doğrulandı")
                                            break
                                        rate_errors.append(f"{fmt}: veri tutarlılık kontrolü başarısız")
                                    else:
                                        rate_errors.append(f"{fmt}: yetersiz bar")
                                except Exception as re:
                                    rate_errors.append(f"{fmt}: {type(re).__name__}: {re}")
                            if rates is None:
                                log(f"{symbol}: mum verisi güvenle çözülemedi; {rate_errors}")
                                continue
                            side=signal_from_rates(rates)
                            if not side: continue
                            tick=await c.get_tick(symbol)
                            bid=float(val(tick,"bid",default=0) or 0); ask=float(val(tick,"ask",default=0) or 0)
                            point=float(val(info,"point",default=0) or 0)
                            digits=int(val(info,"digits",default=5) or 5)
                            if not bid or not ask or ask < bid: continue
                            spread=(ask-bid)/point if point else 0
                            if point and spread > MAX_SPREAD_POINTS:
                                log(f"{symbol}: spread yüksek ({spread:.1f}); atlandı"); continue
                            atrs=[abs(float(val(r,"high",default=0))-float(val(r,"low",default=0))) for r in rates[-15:]]
                            atr=sum(atrs)/len(atrs)
                            entry=ask if side=="BUY" else bid
                            sl_dist=max(atr*2, point*30 if point else atr*2)
                            sl=round(entry-sl_dist if side=="BUY" else entry+sl_dist,digits)
                            tp=round(entry+sl_dist*1.5 if side=="BUY" else entry-sl_dist*1.5,digits)
                            # Conservative fixed minimum lot; broker validation remains mandatory.
                            min_lot=float(val(info,"volume_min","volume_minimum",default=0.01) or 0.01)
                            step=float(val(info,"volume_step",default=min_lot) or min_lot)
                            volume=max(min_lot, math.floor(min_lot/step)*step)
                            request={"action":"deal","symbol":symbol,"volume":volume,
                                     "type":"buy" if side=="BUY" else "sell",
                                     "price":entry,"sl":sl,"tp":tp,"deviation":20,
                                     "comment":"ALGO_TRADE_PRO_DEMO","magic":MAGIC}
                            check=await c.order_check(request)
                            if val(check,"success",default=False) is not True and int(val(check,"retcode",default=-1) or -1)!=0:
                                log(f"{symbol}: ön kontrol reddetti: {check}"); continue
                            result=await (c.buy_market(symbol,volume,sl=sl,tp=tp,comment="ALGO_TRADE_PRO_DEMO") if side=="BUY"
                                          else c.sell_market(symbol,volume,sl=sl,tp=tp,comment="ALGO_TRADE_PRO_DEMO"))
                            log(f"{symbol} {side} {volume} lot | SL={sl} TP={tp} | sonuç={result}")
                            if val(result,"success",default=False):
                                state["trades"].append({"time":datetime.now(timezone.utc).isoformat(),"symbol":symbol,"side":side,"volume":volume})
                                save_state(state)
                                # Reconcile broker state after successful acknowledgement.
                                positions=await c.positions_get() or []
                        except Exception as e:
                            log(f"{symbol}: atlandı/hata: {type(e).__name__}: {e}")
                save_state(state)
                try:
                    fresh_account=await c.account_info()
                    fresh_positions=await c.positions_get() or []
                    write_panel_snapshot(fresh_account,fresh_positions,'RUNNING','Son tarama tamamlandı.')
                except Exception as pe:
                    log(f'Panel güncelleme hatası: {type(pe).__name__}: {pe}')
            except Exception as e:
                log(f"Döngü hatası: {type(e).__name__}: {e}")
            await asyncio.sleep(INTERVAL)

if __name__=="__main__":
    try: asyncio.run(main())
    except KeyboardInterrupt: log("Kullanıcı durdurdu.")
    except Exception as e: log(f"BOT DURDU: {type(e).__name__}: {e}")
