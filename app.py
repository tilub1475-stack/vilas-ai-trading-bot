import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from engine import fetch_crypto, fetch_gold, make_signal, PaperBroker, load_state, save_state, reset_state

st.set_page_config(page_title='VILAS AI TRADING BOT', page_icon='📈', layout='wide')
st.title('📈 VILAS AI TRADING BOT V1')
st.caption('DUAL MARKET • PAPER TRADING ONLY • No real orders are sent')

state = load_state()
with st.sidebar:
    st.header('⚙️ Settings')
    initial = st.number_input('Virtual starting balance (USD)', min_value=100.0, max_value=1_000_000.0, value=float(state.get('initial_balance', 10000.0)), step=500.0)
    risk_pct = st.slider('Risk per trade (%)', 0.25, 2.0, 1.0, 0.25)
    timeframe = st.selectbox('Timeframe', ['1h', '4h', '1d'], index=0)
    crypto_symbols = st.multiselect('Crypto pairs', ['BTC/USDT','ETH/USDT','SOL/USDT','BNB/USDT','XRP/USDT'], default=['BTC/USDT','ETH/USDT','SOL/USDT'])
    refresh = st.button('🔄 Scan markets', type='primary', use_container_width=True)
    if st.button('Reset paper account', use_container_width=True):
        reset_state(initial)
        st.rerun()

if state.get('initial_balance') != initial:
    state['initial_balance'] = initial
    if not state.get('trades') and not state.get('positions'):
        state['cash'] = initial
    save_state(state)

broker = PaperBroker(state, risk_pct / 100)
rows = []
errors = []
if refresh or 'scan' not in st.session_state:
    with st.spinner('Fetching public market data and calculating signals...'):
        for symbol in crypto_symbols:
            try:
                df = fetch_crypto(symbol, timeframe)
                rows.append((symbol, 'CRYPTO', df, make_signal(df)))
            except Exception as e:
                errors.append(f'{symbol}: {e}')
        try:
            gold = fetch_gold(timeframe)
            rows.append(('XAUUSD', 'GOLD', gold, make_signal(gold)))
        except Exception as e:
            errors.append(f'XAUUSD: {e}')
    st.session_state['scan'] = rows
    st.session_state['scan_time'] = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
else:
    rows = st.session_state.get('scan', [])

if not rows:
    st.warning('No market data loaded yet. Press Scan markets. Internet access and the selected data provider must be available.')
else:
    # Mark positions to latest price and process conservative paper entries.
    for symbol, market, df, sig in rows:
        if not df.empty:
            broker.mark(symbol, float(df.close.iloc[-1]))
            if sig['signal'] in ('BUY', 'SELL'):
                broker.consider_entry(symbol, market, float(df.close.iloc[-1]), sig, risk_pct/100)
    save_state(state)

    equity = broker.equity()
    c1,c2,c3,c4 = st.columns(4)
    c1.metric('Virtual Equity', f"${equity:,.2f}")
    c2.metric('Available Cash', f"${state['cash']:,.2f}")
    c3.metric('Open Positions', str(len(state.get('positions',{}))))
    c4.metric('Closed Trades', str(len(state.get('trades',[]))))
    st.caption('Last scan: ' + st.session_state.get('scan_time','Not scanned'))

    st.subheader('Market Scanner')
    table=[]
    for symbol, market, df, sig in rows:
        table.append({'Market':market, 'Symbol':symbol, 'Last Price':round(float(df.close.iloc[-1]),5), 'Signal':sig['signal'], 'RSI':round(sig['rsi'],1), 'Trend':sig['trend'], 'Reason':sig['reason']})
    st.dataframe(pd.DataFrame(table), use_container_width=True, hide_index=True)

    st.subheader('Open Paper Positions')
    pos=state.get('positions',{})
    if pos:
        pdata=[]
        for s,p in pos.items():
            pdata.append({'Symbol':s,'Side':p['side'],'Entry':p['entry'],'Last':p['last'],'Stop':p['stop'],'Target':p['target'],'Qty':p['qty'],'Unrealized P/L':round(p.get('unrealized',0),2)})
        st.dataframe(pd.DataFrame(pdata),use_container_width=True,hide_index=True)
    else: st.info('No open positions. Signals do not guarantee profitable trades.')

    st.subheader('Closed Trade History')
    if state.get('trades'):
        st.dataframe(pd.DataFrame(state['trades'][-100:][::-1]),use_container_width=True,hide_index=True)
    else: st.info('No closed trades yet. Positions are paper simulations.')

if errors:
    with st.expander('Data provider messages'):
        for err in errors: st.write('• '+err)

st.divider()
st.caption('Strategy: EMA 20/50 trend filter + RSI confirmation. Educational paper simulator only; fees, slippage, spread, funding and broker-specific contract sizing are not fully modeled. Gold data is indicative Yahoo Finance XAUUSD=X data, not a broker quote.')
