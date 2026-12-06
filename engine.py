import json, os
from pathlib import Path
import pandas as pd
import numpy as np

STATE_FILE = Path(__file__).with_name('paper_state.json')

def load_state():
    if STATE_FILE.exists():
        try: return json.loads(STATE_FILE.read_text())
        except Exception: pass
    return {'initial_balance':10000.0,'cash':10000.0,'positions':{},'trades':[]}

def save_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2))

def reset_state(balance):
    save_state({'initial_balance':float(balance),'cash':float(balance),'positions':{},'trades':[]})

def fetch_crypto(symbol, timeframe='1h'):
    import ccxt
    ex=ccxt.binance({'enableRateLimit':True})
    data=ex.fetch_ohlcv(symbol, timeframe=timeframe, limit=180)
    if not data: raise RuntimeError('No candles returned by Binance public market data')
    return pd.DataFrame(data,columns=['timestamp','open','high','low','close','volume'])

def fetch_gold(timeframe='1h'):
    import yfinance as yf
    interval={'1h':'1h','4h':'1h','1d':'1d'}[timeframe]
    period='60d' if interval=='1h' else '2y'
    df=yf.download('XAUUSD=X',period=period,interval=interval,progress=False,auto_adjust=True)
    if df.empty: raise RuntimeError('Yahoo Finance returned no XAUUSD=X data')
    if isinstance(df.columns,pd.MultiIndex): df.columns=df.columns.get_level_values(0)
    df=df.rename(columns={c:str(c).lower() for c in df.columns})
    df=df.reset_index()
    # Normalize expected columns; Yahoo may name the time column Datetime/Date.
    required=['open','high','low','close']
    if not all(c in df.columns for c in required): raise RuntimeError('Unexpected gold data columns')
    if 'volume' not in df.columns: df['volume']=0
    return df.dropna(subset=['close'])

def make_signal(df):
    d=df.copy()
    close=pd.to_numeric(d['close'],errors='coerce').dropna()
    if len(close)<55: raise RuntimeError('Need at least 55 candles for indicators')
    ema20=close.ewm(span=20,adjust=False).mean(); ema50=close.ewm(span=50,adjust=False).mean()
    delta=close.diff(); gain=delta.clip(lower=0).ewm(alpha=1/14,adjust=False).mean(); loss=(-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
    rs=gain/(loss.replace(0,np.nan)); rsi=100-(100/(1+rs)); rv=float(rsi.iloc[-1]) if pd.notna(rsi.iloc[-1]) else 50.0
    up=ema20.iloc[-1]>ema50.iloc[-1]
    trend='UP' if up else 'DOWN'
    # Conservative confirmation: trend + RSI crossing out of neutral zone.
    if up and 50 < rv < 68: signal='BUY'; reason='EMA20 above EMA50; RSI confirms upward momentum'
    elif (not up) and 32 < rv < 50: signal='SELL'; reason='EMA20 below EMA50; RSI confirms downward momentum'
    else: signal='HOLD'; reason='Trend/RSI conditions not aligned'
    return {'signal':signal,'rsi':rv,'trend':trend,'reason':reason}

class PaperBroker:
    def __init__(self,state,risk_fraction): self.s=state; self.risk=max(0.0025,min(risk_fraction,0.02))
    def equity(self): return float(self.s['cash'])+sum(float(p.get('margin_value',0))+float(p.get('unrealized',0)) for p in self.s['positions'].values())
    def mark(self,symbol,price):
        p=self.s['positions'].get(symbol)
        if not p: return
        p['last']=price
        direction=1 if p['side']=='BUY' else -1
        p['unrealized']=(price-p['entry'])*p['qty']*direction
        hit_stop=(price<=p['stop']) if p['side']=='BUY' else (price>=p['stop'])
        hit_target=(price>=p['target']) if p['side']=='BUY' else (price<=p['target'])
        if hit_stop or hit_target:
            exit_price=p['stop'] if hit_stop else p['target']
            pnl=(exit_price-p['entry'])*p['qty']*direction
            self.s['cash']+=p['margin_value']+pnl
            self.s['trades'].append({'symbol':symbol,'side':p['side'],'entry':p['entry'],'exit':round(exit_price,6),'qty':round(p['qty'],8),'pnl':round(pnl,2),'result':'STOP' if hit_stop else 'TARGET'})
            del self.s['positions'][symbol]
    def consider_entry(self,symbol,market,price,sig,risk_fraction):
        if symbol in self.s['positions'] or sig['signal'] not in ('BUY','SELL'): return
        # Generic 1.5% price stop; this is a simplified cross-market simulator, not broker contract sizing.
        stop_distance=price*0.015
        risk_cash=max(0,self.equity())*min(max(risk_fraction,0.0025),0.02)
        qty=risk_cash/stop_distance if stop_distance else 0
        notional=qty*price
        margin=notional/1.0  # fully funded spot-style simulation, no leverage
        if qty<=0 or margin>self.s['cash']: return
        side=sig['signal']; stop=price-stop_distance if side=='BUY' else price+stop_distance
        target=price+2*stop_distance if side=='BUY' else price-2*stop_distance
        self.s['cash']-=margin
        self.s['positions'][symbol]={'market':market,'side':side,'entry':price,'last':price,'stop':stop,'target':target,'qty':qty,'margin_value':margin,'unrealized':0.0}
