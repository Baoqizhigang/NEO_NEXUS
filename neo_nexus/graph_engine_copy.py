'''

# neo_nexus/graph_engine.py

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

# 引入 MCP 工具支持 (这是今天的重头戏)
# 我们使用 stdio 方式调用 Tavily MCP
from spoon_ai.tools.mcp_tool import MCPTool 

load_dotenv(override=True)

# =========================== 🔧 真实工具函数 ===========================

async def get_neo_balance_real(address: str) -> Dict[str, Any]:
    """[真实API] 访问 Dora (CoZ) 查询余额 - 更稳定版"""
    # 使用 City of Zion 的官方 Explorer API
    url = f"https://dora.coz.io/api/v1/neo3/mainnet/balance/{address}"
    print(f"  💰 [Branch A] Connecting to Dora (CoZ) Mainnet...")
    
    try:
        async with aiohttp.ClientSession() as session:
            # 关键修正：添加 User-Agent 伪装成浏览器
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    balances = {}
                    
                    # Dora 的 API 直接返回一个列表，或者包含在 data 里
                    # 我们做一个兼容处理
                    items = data if isinstance(data, list) else data.get('data', [])
                    
                    for item in items:
                        # Dora 的字段通常是 'symbol' 和 'balance'
                        sym = item.get('symbol')
                        amt = item.get('balance')
                        
                        # 某些 API 返回的 balance 是字符串，需要转换
                        if amt:
                            # 简单的格式化，去掉多余的小数点
                            try:
                                amt = float(amt)
                                if amt.is_integer():
                                    amt = int(amt)
                            except:
                                pass

                        if sym in ['NEO', 'GAS']:
                            balances[sym] = amt
                    
                    # 如果余额字典是空的，打印原始数据看看（调试用）
                    if not balances:
                        print(f"    ! Debug: API returned valid response but no NEO/GAS found. Raw data snippet: {str(data)[:100]}")
                        
                    return {"NEO": balances.get('NEO', 0), "GAS": balances.get('GAS', 0)}
                else:
                    print(f"    ! API Connection Failed: Status {response.status}")
    except Exception as e:
        print(f"    ! Balance API Error: {e}")
    
    return {"NEO": 0, "GAS": 0} # 出错时返回0，保证流程不崩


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
    except:
        pass
    return {"is_voting": False, "candidate": None}

async def get_token_price(token_id: str) -> float:
    """[Helper] 获取实时币价 (USD)"""
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={token_id}&vs_currencies=usd"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get(token_id, {}).get('usd', 0.0)
    except:
        pass
    return 0.0

async def calculate_optimization_strategy(address: str, balance: float) -> Dict[str, Any]:
    """[AI 决策] 计算最佳投票策略 (实时价格版)"""
    print(f"  🤖 [Branch D] Calculating Yield with Real-Time Prices...")
    
    # 1. 获取实时 GAS 价格
    gas_price = await get_token_price("gas")
    # 如果 API 失败，给一个保底价格，防止 Demo 挂掉
    if gas_price == 0: gas_price = 5.0 
    
    # 2. 设定最佳节点参数 (模拟数据，因为节点数据比较复杂，Demo用模拟即可)
    best_candidate = "NeoFly_Node_01"
    current_apr = 0.12 # 12% 年化
    
    # 3. 真实计算公式
    # 每日收益 (GAS数量) = 持有NEO * APR / 365
    daily_gas_amount = (balance * current_apr) / 365
    
    # 每日损失 (USD金额) = GAS数量 * GAS价格
    daily_loss_usd = daily_gas_amount * gas_price
    
    return {
        "recommended_candidate": best_candidate,
        "potential_annual_yield": f"{current_apr*100}%",
        "daily_gas_loss": f"${daily_loss_usd:.2f} USD", # 加上美元符号
        "action_payload": f"vote_target={best_candidate}",
        "gas_price_ref": f"${gas_price:.2f}" # 可选：把参考币价也传出去
    }

async def get_market_news_mcp(query: str) -> Dict[str, Any]:
    """[MCP 调用] 使用 Tavily MCP 搜索全网新闻"""
    print(f"  🌍 [Branch C] Calling Tavily MCP for: {query}...")
    
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return {"sentiment": "Unknown (No API Key)", "news": []}

    # 初始化 MCP 工具 (Stdio 模式)
    # 这是一个标准的 MCP Client 配置，直接调用 npx
    tavily_tool = MCPTool(
        name="tavily-search",
        description="Search web for crypto news",
        mcp_config={
            "command": "npx", # 确保你的 WSL 环境装了 nodejs/npm
            "args": ["-y", "tavily-mcp"],
            "env": {"TAVILY_API_KEY": api_key},
            "transport": "stdio"
        }
    )
    
    try:
        # 执行搜索
        # 注意：Tavily MCP 的参数通常是 query
        result = await tavily_tool.execute(query=f"{query} price analysis news", max_results=2)
        
        # 简单的结果解析 (实际返回的是字符串，我们截取一部分)
        summary = str(result)[:200] + "..."
        sentiment = "Bullish" if "bull" in summary.lower() or "surge" in summary.lower() else "Neutral"
        
        return {"sentiment": sentiment, "raw_news": summary}
    except Exception as e:
        print(f"    ! MCP Error: {e}")
        return {"sentiment": "MCP Error", "error": str(e)}

# =========================== 🕸️ Graph 定义 ===========================

class NeoState(TypedDict):
    user_query: str
    wallet_address: str
    balance_data: Dict[str, Any]
    governance_data: Dict[str, Any]
    market_data: Dict[str, Any]
    final_report: str

async def analyze_intent(state: NeoState) -> Dict[str, Any]:
    query = state.get("user_query", "")
    match = re.search(r'N[a-zA-Z0-9]{33}', query)
    address = match.group(0) if match else "NTWC7Hh5VYMQ5K8YJbyCLbmJ4RhfQ1Ej64" # 默认 Demo 地址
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
    # 搜索关键词：Neo N3 Crypto News
    data = await get_market_news_mcp("Neo N3 Token")
    return {"market_data": data}

async def synthesize_report(state: NeoState) -> Dict[str, Any]:
    bal = state.get("balance_data", {})
    gov = state.get("governance_data", {})
    mkt = state.get("market_data", {})
    
    neo_balance = float(bal.get('NEO', 0))
    
    # 计算优化策略
    optimization_data = None # 初始化为空
    if not gov.get('is_voting') and neo_balance > 0:
        # 这里我们直接调用刚才定义的计算函数
        optimization_data = await calculate_optimization_strategy(
            state.get("wallet_address"), 
            neo_balance
        )
    
    # 生成文本报告
    report = f"""... (保留原来的文本生成逻辑) ..."""
    
    # 关键修改：把 optimization_data 也返回出去
    return {
        "final_report": report, 
        "optimization_data": optimization_data 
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
            config=ParallelGroupConfig(join_strategy="all", timeout=15.0)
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

async def main():
    try:
        print("🚀 Initializing Neo-Nexus V2 (Live Data Mode)...")
        # 检查环境
        if not os.getenv("TAVILY_API_KEY"):
            print("⚠️  WARNING: TAVILY_API_KEY not found in .env. Web search will fail.")
            
        graph = build_nexus_graph()
        compiled = graph.compile()
        
        user_input = "Check wallet NTWC7Hh5VYMQ5K8YJbyCLbmJ4RhfQ1Ej64"
        print(f"\n👤 User: {user_input}\n")
        
        result = await compiled.invoke({"user_query": user_input})
        print(result["final_report"])
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())

    '''