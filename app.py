import streamlit as st
import pandas as pd
import numpy as np
import time
import requests
from datetime import datetime
import matplotlib.pyplot as plt
import websocket
import json
import threading
from config import FINNHUB_API_KEY # (Must create this file first)

# --- CONFIGURATION & UI ---
st.set_page_config(layout="wide", page_title="Dual-Index Hedging Suite")
st.title("🛡️ Dual-Index Hedging Suite Dashboard")

# Initialize Session State (Persistent app memory)
if 'grdi_prices' not in st.session_state:
    st.session_state['grdi_prices'] = {"BINANCE:BTCUSDT": 0.0, "^VIX": 24.8, "CL=F": 82.5, "GC=F": 2350}
    st.session_state['paper_balance'] = 100000.0 # Starting $100k
    st.session_state['portfolio'] = {}
    st.session_state['trade_log'] = []

# --- BACKGROUND THREADING FOR WEBSOCKET ---
def _on_message(ws, message):
    data = json.loads(message)
    if data['type'] == 'trade':
        for trade in data['data']:
            s = trade['s']
            p = trade['p']
            if s in st.session_state['grdi_prices']:
                st.session_state['grdi_prices'][s] = p

def _run_ws():
    ws = websocket.WebSocketApp(
        f"wss://ws.finnhub.io?token={FINNHUB_API_KEY}",
        on_message=_on_message,
        on_open=lambda ws: ws.send(json.dumps({"type":"subscribe", "symbol":"BINANCE:BTCUSDT"})) # BTC for constant flickering
    )
    ws.run_forever()

# Start WebSocket thread (Run only once)
if 'ws_started' not in st.session_state:
    threading.Thread(target=_run_ws, daemon=True).start()
    st.session_state['ws_started'] = True


# ==============================================================================
# --- MAIN APPLICATION PANELS ---
# ==============================================================================
col_w, col_g = st.columns([1, 1], gap="medium")


# 🌐 GLOBAL RISK INDEX (GRDI) PANEL - Right Column
with col_g:
    st.header("Global Risk Index (GRDI)")
    
    # Placeholders for live elements
    live_score = st.empty()
    live_market_table = st.empty()
    live_chart = st.empty()
    
    # Trading Panel
    with st.expander("💼 GRDI Paper Trading Simulator", expanded=True):
        t1, t2, t3 = st.tabs(["📊 Balances", "⚡ Live Trade", "📜 Log"])
        
        with t1:
            st.metric("Paper Balance", f"${st.session_state['paper_balance']:,.2f}")
            if st.session_state['portfolio']:
                st.write("**Portfolio:**", st.session_state['portfolio'])
        
        with t2:
            st.write("Buy GRDI protection contracts (Trigger point 70.0).")
            shares = st.number_input("Shares to Hedge", min_value=10, value=100)
            
            c_buy, c_sell = st.columns(2)
            if c_buy.button("BUY Contract", type="primary", use_container_width=True):
                # Placeholder logic: real trades require a transaction database
                msg = f"MOCK BUY: {shares} GRDI Shares purchased."
                st.session_state['trade_log'].append(msg)
                st.toast(msg)
            
            if c_sell.button("SELL Contract", type="secondary", use_container_width=True):
                st.toast("MOCK SELL: Position closed.")
        
        with t3:
            st.write(pd.DataFrame(st.session_state['trade_log'], columns=["Activity"]).tail(5))



# 🌤️ WEATHER DERIVATIVES PANEL - Left Column
with col_w:
    st.header("Weather Derivatives (WDI)")
    
    # 1. Weather Inputs (Trigger manual update)
    with st.container():
        st.subheader("Simulate Location & Trigger")
        c1, c2, c3 = st.columns(3)
        lat = c1.number_input("Latitude", value=30.26)
        lon = c2.number_input("Longitude", value=-97.74)
        strike_temp = c3.slider("WDI Strike (°C)", 20, 45, 32)
        
        if st.button("Calculate Hedge Payout", use_container_width=True):
            # 2. Weather Payout Pricing Graph
            temp_range = np.linspace(20, 38, 20)
            payouts = np.maximum(0, temp_range - strike_temp) * 1000 # $1k per degree deviation
            
            fig, ax = plt.figure(facecolor='#121212'), plt.gca()
            ax.set_facecolor('#121212')
            ax.plot(temp_range, payouts, color='#FF5733', linewidth=3)
            ax.scatter([strike_temp], [0], color='cyan', s=100)
            ax.text(strike_temp + 0.5, 500, f"Strike: {strike_temp}°C", color='cyan')
            ax.set_title("WDI Derivative Pricing Graph ($)", color='white')
            ax.tick_params(colors='white')
            
            st.pyplot(fig)
            
    # 3. Simulated Static WDI Metrics (Like attached photo)
    w1, w2, w3, w4 = st.columns(4)
    w1.metric("Temperature", "32°C", help="Trigger at strike 30°C")
    w2.metric("Rainfall", "12 mm", help="If Rainfall < 10mm payout triggers")
    w3.metric("Wind Speed", "25 km/h", "+3km/h")
    w4.metric("Storm Risk", "High", delta_color="inverse")
    
    st.subheader("WDI Forecast & AI Analysis")
    st.info("AI Insight: Austin grid stress likely due to temperature deviation.")
    f1, f2, f3 = st.columns(3)
    f1.write("**Mon**\n☀️ 34°C")
    f2.write("**Tue**\n🌦️ 29°C")
    f3.write("**Wed**\n☀️ 33°C")



# ==============================================================================
# --- THE LIVE REFRESH LOOP (CRITICAL FOR LIVE DATA) ---
# ==============================================================================
try:
    # Historical GRDI Trend (Mock Data)
    trend_data = pd.DataFrame(np.random.uniform(65, 80, 50), index=pd.date_range(end='today', periods=50), columns=['GRDI'])

    while True:
        # 1. Receive and calculate GRDI (Weighted approach)
        divisor = 120 
        p = st.session_state['grdi_prices']
        
        # Formula: (BTC * 1.0 + VIX * 500 + Oil * 200) / Divisor
        grdi_raw = (p["BINANCE:BTCUSDT"] * 1.0 + p["^VIX"] * 1000 + p["CL=F"] * 500) / divisor
        # Normalize GRDI to 0-100 scale for this example
        grdi_score = min(100, max(0, (grdi_raw / 1000))) 

        # 2. Update Live Metrics (Right Column)
        live_score.metric("CURRENT GRDI SCORE", f"{grdi_score:,.1f}", help="Hedge trigger: 70.0")
        
        df_p = pd.DataFrame.from_dict(p, orient='index', columns=['Price'])
        live_market_table.write(df_p)

        # 3. Live GRDI Chart (Left Column)
        fig_g, ax_g = plt.figure(facecolor='#121212'), plt.gca()
        ax_g.set_facecolor('#121212')
        ax_g.plot(trend_data.index, trend_data['GRDI'], color='cyan')
        ax_g.set_title("GRDI Trend (Historical + Live)", color='white')
        
        # Add live point to chart
        ax_g.scatter([datetime.now()], [grdi_score], color='#FFD700', s=50)
        live_chart.pyplot(fig_g)
        
        # 4. Refresh Frequency
        time.sleep(1) # Live refresh every second

except Exception as e:
    # Catch breaks/errors if WebSocket drops
    st.write("---")
    st.error(f"Error in Live Stream: {e}")
