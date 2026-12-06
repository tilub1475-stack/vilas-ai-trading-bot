# VILAS AI TRADING BOT — iPhone Cloud Edition (Paper Trading)

## iPhone se use
1. Is project ko GitHub repository mein upload karein (repository Public ya Private dono ho sakti hai; Streamlit Cloud account ke plan/permissions ke hisaab se availability check karein).
2. https://share.streamlit.io/ open karein aur GitHub se sign in karein.
3. **Create app** select karein.
4. Repository choose karein, branch `main`, aur Main file path `app.py` set karein.
5. **Deploy** dabayein. Build complete hone par Streamlit ek HTTPS app URL dega.
6. iPhone Safari mein us URL ko kholein. Share button → **Add to Home Screen** se icon bana sakte hain.

## GitHub par upload
- ZIP extract karein.
- GitHub par new repository banayein, e.g. `vilas-ai-trading-bot`.
- Extracted folder ke andar ki files upload karein; `app.py` repository ke root mein honi chahiye.
- `requirements.txt`, `engine.py`, `.streamlit/config.toml` bhi upload karein.

## Important limitations (please read)
- Yeh V1 deterministic EMA20/EMA50 + RSI rules use karta hai; trained AI model nahi hai.
- Crypto quotes Binance ke public market-data endpoint se aur Gold ka indicative quote Yahoo Finance `XAUUSD=X` se aata hai. Gold quote broker MT5 quote ki guarantee nahi hai.
- Is version mein background 24/7 scanner/scheduler nahi hai. App tabhi scan karta hai jab user dashboard kholta hai ya **Scan markets** dabata hai. Cloud deployment app ko host karta hai; iska matlab continuous background trading/scanning nahi.
- Streamlit Community Cloud local filesystem persistent database nahi hai. App restart/redeploy par `paper_state.json` reset/lost ho sakta hai. Is package mein cloud-safe durable database abhi configure nahi hai.
- Paper simulation simplified hai: fees, spread, slippage, funding, tax aur broker contract sizing fully model nahi hote.
- Live trading disabled. Koi exchange/broker API key, password, wallet seed ya secret add na karein.
- Public repo mein kabhi bhi secrets/passwords upload na karein.

## Local run (optional)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
