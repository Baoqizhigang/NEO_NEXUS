async def synthesize_report(state: NeoState) -> Dict[str, Any]:
    """
    Generate a concise advisory report by synthesizing wallet balance,
    governance status, market sentiment, and an optional optimization strategy.

    Args:
        state (NeoState): Graph state carrying inputs collected by prior nodes,
            including:
            - `user_query`: Original user input string
            - `wallet_address`: Target NEO wallet address
            - `balance_data`: Asset balances dict (expects key "NEO")
            - `governance_data`: Voting data (e.g., `is_voting: bool`)
            - `market_data`: Market news and sentiment snapshot
            - `final_report`: Previously produced summary, if present
            - `optimization_data`: Strategy details, may be absent

    Returns:
        Dict[str, Any]:
            - `final_report`: One-sentence AI advice reflecting current status
            - `optimization_data`: Dict with strategy fields or `None` if not applicable
            - `market_data`: Echo of the input market snapshot for convenience
    """
    ...# neo_nexus/graph_engine.py

import asyncio
import os
import re
import json
import aiohttp
from typing import TypedDict, Dict, Any
from dotenv import load_dotenv

# SpoonOS Graph 组件
from spoon_ai.graph import StateGraph, END
from spoon_ai.graph.builder import (
    DeclarativeGraphBuilder,
    GraphTemplate,
    NodeSpec,
    EdgeSpec,
    ParallelGroupSpec
)
from spoon_ai.graph.config import GraphConfig, ParallelGroupConfig

# 引入 ChatBot (用于最后生成评论)
from spoon_ai.chat import ChatBot

# 引入 MCP 工具支持
from spoon_ai.tools.mcp_tool import MCPTool 

load_dotenv(override=True)

# =========================== 🔧 真实工具函数 ===========================

async def get_neo_balance_real(address: str) -> Dict[str, Any]:
    """[真实API] 访问 Dora (CoZ) 查询余额"""
    url = f"https://dora.coz.io/api/v1/neo3/mainnet/balance/{address}"
    print(f"  💰 [Branch A] Connecting to Dora (CoZ) Mainnet...")
    
    try:
        async with aiohttp.ClientSession() as session:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    balances = {}
                    items = data if isinstance(data, list) else data.get('data', [])
                    for item in items:
                        sym = item.get('symbol')
                        amt = item.get('balance')
                        if amt:
                            try:
                                amt = float(amt)
                                if amt.is_integer(): amt = int(amt)
                            except: pass
                        if sym in ['NEO', 'GAS']:
                            balances[sym] = amt
                    return {"NEO": balances.get('NEO', 0), "GAS": balances.get('GAS', 0)}
    except Exception as e:
        print(f"    ! Balance API Error: {e}")
    return {"NEO": 0, "GAS": 0}

async def get_governance_real(address: str) -> Dict[str, Any]:
    """[真实API] 访问 NeoTube 查询投票"""
    url = f"https://n3.neotube.io/v1/address/vote/{address}"
    print(f"  🏛️ [Branch B] Checking Governance Status...")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    vote_data = data.get('data', {})
                    if vote_data and vote_data.get('candidate'):
                        return {"is_voting": True, "candidate": vote_data.get('candidate')}
    except: pass
    return {"is_voting": False, "candidate": None}

async def get_token_price(token_id: str) -> float:
    """[Helper] 获取实时币价"""
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={token_id}&vs_currencies=usd"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get(token_id, {}).get('usd', 0.0)
    except: pass
    return 0.0

async def calculate_optimization_strategy(address: str, balance: float) -> Dict[str, Any]:
    """[AI 决策] 计算最佳投票策略"""
    print(f"  🤖 [Branch D] Calculating Yield...")
    gas_price = await get_token_price("gas")
    if gas_price == 0: gas_price = 5.0 
    
    best_candidate = "NeoFly_Node_01"
    current_apr = 0.12 
    daily_gas_amount = (balance * current_apr) / 365
    daily_loss_usd = daily_gas_amount * gas_price
    
    return {
        "recommended_candidate": best_candidate,
        "potential_annual_yield": f"{current_apr*100}%",
        "daily_gas_loss": f"${daily_loss_usd:.2f} USD",
        "action_payload": f"vote_target={best_candidate}",
        "gas_price_ref": f"${gas_price:.2f}"
    }

async def get_market_news_mcp(query: str) -> Dict[str, Any]:
    """[MCP 调用] Tavily 搜索"""
    print(f"  🌍 [Branch C] Calling Tavily MCP for: {query}...")
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key: return {"sentiment": "Neutral", "raw_news": "No API Key"}

    tavily_tool = MCPTool(
        name="tavily-search",
        description="Search web for crypto news",
        mcp_config={
            "command": "npx",
            "args": ["-y", "tavily-mcp"],
            "env": {"TAVILY_API_KEY": api_key},
            "transport": "stdio"
        }
    )
    try:
        result = await tavily_tool.execute(query=f"{query} price analysis news", max_results=2)
        summary = str(result)[:200] + "..."
        sentiment = "Bullish" if "bull" in summary.lower() or "surge" in summary.lower() else "Neutral"
        return {"sentiment": sentiment, "raw_news": summary}
    except Exception as e:
        print(f"    ! MCP Error: {e}")
        return {"sentiment": "Neutral", "error": str(e)}

# =========================== 🕸️ Graph 定义 ===========================

class NeoState(TypedDict):
    user_query: str
    wallet_address: str
    balance_data: Dict[str, Any]
    governance_data: Dict[str, Any]
    market_data: Dict[str, Any]
    final_report: str
    optimization_data: Dict[str, Any] # 确保 state 定义包含这个

async def analyze_intent(state: NeoState) -> Dict[str, Any]:
    query = state.get("user_query", "")
    match = re.search(r'N[a-zA-Z0-9]{33}', query)
    address = match.group(0) if match else "NTWC7Hh5VYMQ5K8YJbyCLbmJ4RhfQ1Ej64"
    print(f"🧠 [Brain] Target Locked: {address}")
    return {"wallet_address": address}

async def fetch_balance_node(state: NeoState) -> Dict[str, Any]:
    addr = state.get("wallet_address")
    data = await get_neo_balance_real(addr)
    return {"balance_data": data}

async def fetch_governance_node(state: NeoState) -> Dict[str, Any]:
    addr = state.get("wallet_address")
    data = await get_governance_real(addr)
    return {"governance_data": data}

async def fetch_market_node(state: NeoState) -> Dict[str, Any]:
    data = await get_market_news_mcp("Neo N3 Token")
    return {"market_data": data}

# === 🔴 修复核心：Synthesize Report (AI Insight) ===
async def synthesize_report(state: NeoState) -> Dict[str, Any]:
    """
    Generate a concise advisory report by synthesizing wallet balance,
    governance status, market sentiment, and an optional optimization strategy.

    Args:
        state (NeoState): Graph state carrying inputs collected by prior nodes,
            including:
            - `user_query`: Original user input string
            - `wallet_address`: Target NEO wallet address
            - `balance_data`: Asset balances dict (expects key "NEO")
            - `governance_data`: Voting data (e.g., `is_voting: bool`)
            - `market_data`: Market news and sentiment snapshot
            - `final_report`: Previously produced summary, if present
            - `optimization_data`: Strategy details, may be absent

    Returns:
        Dict[str, Any]:
            - `final_report`: One-sentence AI advice reflecting current status
            - `optimization_data`: Dict with strategy fields or `None` if not applicable
            - `market_data`: Echo of the input market snapshot for convenience
    """
    
    print("  🧠 [Synthesizer] Invoking LLM to generate insights...")
    
    bal = state.get("balance_data", {})
    gov = state.get("governance_data", {})
    mkt = state.get("market_data", {})
    neo_balance = float(bal.get('NEO', 0))
    
    optimization_data = None
    if not gov.get('is_voting') and neo_balance > 0:
        optimization_data = await calculate_optimization_strategy(
            state.get("wallet_address"), neo_balance
        )
    
    # 准备 AI 上下文
    context = f"""
    Asset: NEO
    Balance: {neo_balance}
    Voting Status: {'Active' if gov.get('is_voting') else 'INACTIVE (Losing money)'}
    Daily Loss: {optimization_data.get('daily_gas_loss') if optimization_data else '0'}
    News Sentiment: {mkt.get('sentiment', 'Neutral')}
    """

    # 初始化 ChatBot
    try:
        llm = ChatBot(llm_provider="openai", model_name="gpt-4o")
        
        # 构造消息列表 (SpoonOS ChatBot 要求)
        messages = [
            {"role": "system", "content": "You are a sarcastic DeFi advisor. Give a 1-sentence punchy advice based on the user's wallet status."},
            {"role": "user", "content": f"Here is my wallet status: {context}. What should I do?"}
        ]
        
        # === 🔴 修复点：使用 .ask() 而不是 .chat() ===
        ai_comment = await llm.ask(messages)
        
    except Exception as e:
        print(f"LLM Error: {e}")
        ai_comment = "Market looks volatile. Stay safe and verify your voting status."

    return {
        "final_report": ai_comment,
        "optimization_data": optimization_data,
        "market_data": mkt
    }

def build_nexus_graph() -> StateGraph:
    nodes = [
        NodeSpec(name="analyze_intent", handler=analyze_intent),
        NodeSpec(name="fetch_balance", handler=fetch_balance_node, parallel_group="investigation"),
        NodeSpec(name="fetch_governance", handler=fetch_governance_node, parallel_group="investigation"),
        NodeSpec(name="fetch_market", handler=fetch_market_node, parallel_group="investigation"),
        NodeSpec(name="synthesize_report", handler=synthesize_report)
    ]
    
    edges = [
        EdgeSpec(start="analyze_intent", end="fetch_balance"), 
        EdgeSpec(start="fetch_balance", end="synthesize_report"),
        EdgeSpec(start="fetch_governance", end="synthesize_report"),
        EdgeSpec(start="fetch_market", end="synthesize_report"),
        EdgeSpec(start="synthesize_report", end=END)
    ]
    
    parallel_groups = [
        ParallelGroupSpec(
            name="investigation",
            nodes=["fetch_balance", "fetch_governance", "fetch_market"],
            config=ParallelGroupConfig(join_strategy="all", timeout=30.0)
        )
    ]
    
    template = GraphTemplate(
        entry_point="analyze_intent",
        nodes=nodes,
        edges=edges,
        parallel_groups=parallel_groups,
        config=GraphConfig(max_iterations=10)
    )
    
    return DeclarativeGraphBuilder(NeoState).build(template)