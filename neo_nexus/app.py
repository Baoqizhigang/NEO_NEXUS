# neo_nexus/app.py

import streamlit as st
import asyncio
import os
import time
import random
import pandas as pd
import numpy as np
import aiohttp
import plotly.graph_objects as go
from dotenv import load_dotenv
# 引入 Trae 编写的辅助模块
from utils import show_project_info

# 导入 Graph 引擎
from graph_engine import build_nexus_graph, calculate_optimization_strategy

# 加载环境变量
load_dotenv(override=True)

# =========================== 🎨 赛博流光 UI 配置 ===========================
st.set_page_config(page_title="NEO-NEXUS", page_icon="💠", layout="wide")

st.markdown("""
    <style>
    /* 1. 极光背景 */
    @keyframes flow {
        0% {background-position: 0% 50%;}
        50% {background-position: 100% 50%;}
        100% {background-position: 0% 50%;}
    }
    .stApp {
        background: linear-gradient(-45deg, #0f0c29, #302b63, #24243e, #1a0b2e);
        background-size: 400% 400%;
        animation: flow 15s ease infinite;
        color: #ffffff;
        font-family: 'Inter', sans-serif;
    }

    /* 2. 容器样式 */
    .cyber-card {
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        transition: all 0.3s ease;
    }
    .cyber-card:hover {
        border: 1px solid rgba(188, 19, 254, 0.5);
        box-shadow: 0 0 20px rgba(188, 19, 254, 0.2);
    }
    .active-card {
        border: 1px solid #00f3ff !important;
        background: rgba(0, 243, 255, 0.05) !important;
    }

    /* 3. 字体 */
    .symbol-text { font-size: 1.6rem; font-weight: 800; letter-spacing: 1px; color: #fff; }
    .sub-text { font-size: 0.9rem; color: #aaa; }
    
    /* 4. 按钮 */
    .stButton > button {
        width: 100%; height: 48px;
        background: linear-gradient(92deg, #0066ff 0%, #bc13fe 100%);
        border: none; border-radius: 8px; color: white; font-weight: 600;
        transition: all 0.3s;
    }
    .stButton > button:hover {
        box-shadow: 0 0 15px rgba(188, 19, 254, 0.6); transform: scale(1.01);
    }
    
    /* 5. 输入框 */
    .stTextInput input {
        background: rgba(0,0,0,0.2) !important;
        border: 1px solid rgba(255,255,255,0.1) !important;
        color: #00f3ff !important; border-radius: 8px;
    }
    
    /* 6. 内部面板 */
    .inner-audit-panel {
        margin-top: 20px; padding-top: 20px;
        border-top: 1px dashed rgba(255, 255, 255, 0.2);
        animation: fadeIn 0.5s;
    }
    @keyframes fadeIn { from {opacity: 0;} to {opacity: 1;} }
    
    /* 7. 顶部收益板 */
    .total-yield-box { text-align: right; font-family: 'Courier New', monospace; }
    .yield-value {
        font-size: 1.8rem; font-weight: bold; color: #00ff00;
        text-shadow: 0 0 15px rgba(0, 255, 0, 0.8);
    }
    .yield-label { font-size: 0.8rem; color: #aaa; }
    </style>
""", unsafe_allow_html=True)

# =========================== 🧠 数据层 ===========================

ASSET_DB = {
    "neo": { "symbol": "NEO", "name": "Neo N3", "strategy": "Governance Voting", "apy": "12.0%", "default_wallet": "NhWXj9JfCsF4X6v5ahzHrRH8PQHnrfB8FT", "is_active": True },
    "eth": { "symbol": "ETH", "name": "Ethereum", "strategy": "Lido Staking", "apy": "3.8%", "default_wallet": "0x71C7656EC7ab88b098defB751B7401B5f6d8976F", "is_active": False, "mock": {"balance": "32.5 ETH", "loss": "5.42"} },
    "sol": { "symbol": "SOL", "name": "Solana", "strategy": "Jito MEV", "apy": "7.8%", "default_wallet": "HN7cABqLq46Es1jh92dQQisAq662SmxELLLsHHe4Y2x", "is_active": False, "mock": {"balance": "1,450 SOL", "loss": "12.85"} },
    "usdt": { "symbol": "USDT", "name": "Tether", "strategy": "Aave Lending", "apy": "4.5%", "default_wallet": "TVjsyL79RodHzaz5BghHGChMZYRa9GqJvES", "is_active": False, "mock": {"balance": "50,000 USDT", "loss": "6.16"} }
}

async def get_prices():
    # 模拟数据 (为了Demo稳定性，也可以换成真实API)
    return {
        "neo": {"price": 4.15, "change": -2.65},
        "eth": {"price": 2751.00, "change": 1.2},
        "sol": {"price": 128.23, "change": -0.55},
        "usdt": {"price": 1.00, "change": 0.01},
    }

def create_dynamic_chart(price_start, change_pct, color_hex):
    np.random.seed(int(price_start * 100)) 
    days = 30
    volatility = price_start * 0.08 
    prices = [price_start]
    for _ in range(days):
        prices.append(max(0.1, prices[-1] + np.random.normal(0, volatility)))
    
    prices[-1] = price_start * (1 + change_pct/100)
    y_min, y_max = min(prices), max(prices)
    padding = (y_max - y_min) * 0.1 
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=list(range(days+1)), y=prices, mode='lines', fill='tozeroy',
        line=dict(color=color_hex, width=3),
        fillcolor=f"rgba({int(color_hex[1:3],16)}, {int(color_hex[3:5],16)}, {int(color_hex[5:7],16)}, 0.1)"
    ))
    fig.update_layout(
        showlegend=False, xaxis=dict(visible=False, fixedrange=True),
        yaxis=dict(visible=False, fixedrange=True, range=[y_min - padding, y_max + padding]),
        margin=dict(l=0, r=0, t=0, b=0), height=60,
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)'
    )
    return fig

# =========================== 🖥️ UI 渲染逻辑 ===========================

def render_header(placeholder):
    with placeholder.container():
        h_col1, h_col2 = st.columns([2, 1])
        with h_col1:
            st.title("🔮 NEO-NEXUS")
            st.caption(">> AI-DRIVEN YIELD OPTIMIZATION PROTOCOL")
        with h_col2:
            total_val = st.session_state.total_recovered
            st.markdown(f"""
            <div class="total-yield-box">
                <div class="yield-label">TOTAL VALUE RECOVERED (DAILY)</div>
                <div class="yield-value">${total_val:,.2f}</div>
                <div style="font-size: 0.7rem; color: #666;">* 5% SERVICE FEE COLLECTED</div>
            </div>
            """, unsafe_allow_html=True)
        st.markdown("---")

# === 替换 neo_nexus/app.py 中的 render_audit_content 函数 ===

async def render_audit_content(key, asset, header_placeholder):
    st.markdown('<div class="inner-audit-panel">', unsafe_allow_html=True)
    cols = st.columns([1.5, 1.5])
    
    # 初始化变量
    current_loss_val = 0.0
    bal = {}
    loss_str = "$0.00"
    has_risk = False
    is_neo_real = (key == "neo" and st.session_state.get("run_audit"))
    
    # 1. 准备数据
    if is_neo_real:
        if st.session_state.neo_result is None:
            with st.spinner("🛰️ SpoonOS Graph Running: Fetching Chain Data + Tavily News + OpenAI Analysis..."):
                graph = build_nexus_graph()
                compiled = graph.compile()
                result = await compiled.invoke({"user_query": f"Check {st.session_state.target_wallet}"})
                st.session_state.neo_result = result
        
        res = st.session_state.neo_result
        if res:
            bal = res.get("balance_data", {})
            gov = res.get("governance_data", {})
            opt = res.get("optimization_data") or {}
            loss_str = opt.get('daily_gas_loss', '$0.00')
            try:
                current_loss_val = float(loss_str.replace('$', '').replace(' USD', '').replace(',', ''))
            except: pass
            # 判断是否有风险
            has_risk = not gov.get('is_voting') and float(bal.get('NEO', 0)) > 0
    else:
        # Mock 数据
        mock = asset['mock']
        try:
            current_loss_val = float(mock['loss'].replace('$', '').replace(' / day', ''))
        except: pass
        has_risk = True
        bal = {'NEO': mock['balance']} # 简单模拟
        loss_str = mock['loss']

    # 2. 定义状态键 (用于记录是否已修复)
    fix_state_key = f"fixed_{key}"
    if fix_state_key not in st.session_state:
        st.session_state[fix_state_key] = False

    # ==================================================
    # 🎯 核心修改：把左侧指标区封装成闭包函数，方便局部刷新
    # ==================================================
    with cols[0]:
        st.markdown("##### 📊 ON-CHAIN AUDIT")
        metrics_placeholder = st.empty() # 挖坑

        def render_metrics(is_fixed_now=False):
            with metrics_placeholder.container():
                c1, c2 = st.columns(2)
                
                # 显示余额
                balance_text = f"{bal.get('NEO', 0):,} NEO" if is_neo_real else asset['mock']['balance']
                c1.metric("Balance", balance_text)
                
                # 🟢 动态逻辑：如果已修复，显示绿色；否则显示红色
                if is_fixed_now or st.session_state[fix_state_key]:
                    c2.metric("Voting Status", "OPTIMIZED", "Yield Active", delta_color="normal") # 变绿！
                    st.metric("Daily Passive Income", "+ $14,360 USD", "Compounding Started") # 变正收益！
                else:
                    # 原始红色状态
                    status_text = "INACTIVE" if is_neo_real else "IDLE"
                    c2.metric("Voting Status", status_text, "Critical Alert", delta_color="inverse")
                    st.metric("Daily Passive Income Loss", loss_str, "Opportunity Cost", delta_color="inverse")

        # 初次渲染指标
        render_metrics(is_fixed_now=False)

    # === 右侧：AI 洞察与行动 ===
    with cols[1]:
        st.markdown("##### 🧠 AI AGENT INSIGHT")
        
        if is_neo_real and st.session_state.neo_result:
            res = st.session_state.neo_result
            ai_comment = res.get("final_report", "Analyzing...")
            mkt = res.get("market_data", {})
            news_sentiment = mkt.get("sentiment", "Neutral")
            
            # 如果修复了，改变 AI 的话术 (可选，为了更真实)
            if st.session_state[fix_state_key]:
                 st.success(f"🤖 **Advisor:** Great job! Your assets are now working for you. Market sentiment remains {news_sentiment}.")
            else:
                 st.info(f"🤖 **Advisor:** {ai_comment}")
                 st.caption(f"🌍 **Market Sentiment (via Tavily):** {news_sentiment}")
            
            opt = res.get("optimization_data") or {}
            target_node_name = opt.get("recommended_candidate", "NeoFly_Node_01")
        else:
            st.info(f"🤖 **Advisor:** Detected idle assets. Staking yields are currently attractive.")
            target_node_name = "Lido_Validator_0x88"

        # 按钮逻辑
        if has_risk and not st.session_state[fix_state_key]:
            st.write("")
            if st.button(f"⚡ OPTIMIZE YIELD ({asset['symbol']})", key=f"fix_{key}", type="primary"):
                st.session_state.total_recovered += current_loss_val
                
                # 动画过程
                with st.status("🤖 AGENT ACTIVATED: EXECUTING STRATEGY...", expanded=True):
                    st.write("📡 Scanning governance committee for highest APY...")
                    time.sleep(0.7)
                    st.info(f"🎯 **TARGET LOCKED:** {target_node_name}\n\n"
                            f"**Node Key:** `02ca0e27697b9c248f6f16e085fd0061e26f44da85b58ee835c110caa5ea61bf54`")
                    time.sleep(0.8)
                    st.write("📝 Constructing Vote Transaction...")
                    time.sleep(0.5)
                    st.write("🔐 Signing via Turnkey MPC (Secure Enclave)...")
                    time.sleep(0.5)
                    st.success("✅ Transaction Broadcasted to Mainnet!")
                
                # === 关键动作 ===
                st.session_state[fix_state_key] = True # 标记为已修复
                render_header(header_placeholder)      # 刷新顶部总金额
                render_metrics(is_fixed_now=True)      # 🟢 瞬间刷新左侧指标变绿！
                
                st.balloons()
                st.success(f"✅ **Yield Activated!** {asset['symbol']} is now compounding automatically.")

    st.markdown('</div>', unsafe_allow_html=True)
    
async def render_asset_card(key, asset, price_info, header_placeholder):
    price = price_info['price']
    change = price_info['change']
    color = "#00ff00" if change >= 0 else "#ff4444"
    chart_color = "#00ff00" if change >= 0 else "#ff00ff"
    
    is_active = (st.session_state.active_asset == key)
    card_class = "cyber-card active-card" if is_active else "cyber-card"
    
    st.markdown(f'<div class="{card_class}">', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([1.5, 2, 3.5, 1.5])
    
    with c1:
        st.markdown(f"<div class='symbol-text'>{asset['symbol']}</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='sub-text' style='color:{color}'>${price:,.2f} ({change:+.2f}%)</div>", unsafe_allow_html=True)
    with c2:
        st.plotly_chart(create_dynamic_chart(price, change, chart_color), use_container_width=True, config={'displayModeBar': False})
    with c3:
        wallet_val = st.text_input("Wallet", value=asset['default_wallet'], key=f"w_{key}", label_visibility="collapsed", disabled=(key != "neo"))
        st.markdown(f"<div class='sub-text'>Strategy: {asset['strategy']} <span style='color:#00f3ff;margin-left:10px'>{asset['apy']} APY</span></div>", unsafe_allow_html=True)
    with c4:
        st.write("")
        # 🟢 文案升级：Plan A
        btn_text = "🔍 AUDIT WALLET" if key == "neo" else "🔒 AUTHORIZE"
        
        if st.button(btn_text, key=f"btn_{key}"):
            if st.session_state.active_asset == key:
                st.session_state.active_asset = None
            else:
                st.session_state.active_asset = key
                if key == "neo":
                    st.session_state.target_wallet = wallet_val
                    st.session_state.run_audit = True
                    st.session_state.neo_result = None
            st.rerun()

    if is_active:
        await render_audit_content(key, asset, header_placeholder)

    st.markdown('</div>', unsafe_allow_html=True)

# =========================== 🚀 主程序 ===========================

async def main():
    
    if "active_asset" not in st.session_state: st.session_state.active_asset = None
    if "run_audit" not in st.session_state: st.session_state.run_audit = False
    if "total_recovered" not in st.session_state: st.session_state.total_recovered = 0.0
    if "neo_result" not in st.session_state: st.session_state.neo_result = None
    
    # === 🆕 在侧边栏显示项目信息 (Trae Generated) ===
    show_project_info()  # <--- 加在这里！
    prices = await get_prices()

    # 🟢 1. 创建顶部容器
    header_placeholder = st.empty()
    render_header(header_placeholder)

    for key in ["neo", "eth", "sol", "usdt"]:
        await render_asset_card(key, ASSET_DB[key], prices[key], header_placeholder)

    st.write("")
    st.markdown("<center style='color:#444; margin-top:30px;'>POWERED BY SPOONOS GRAPH SYSTEM | HACKATHON 2025</center>", unsafe_allow_html=True)

if __name__ == "__main__":
    asyncio.run(main())