# neo_brief/neo_agent_v2.py

from spoon_ai.agents.toolcall import ToolCallAgent
from spoon_ai.tools import ToolManager
from spoon_ai.tools.base import BaseTool
from spoon_ai.chat import ChatBot
from pydantic import Field
from dotenv import load_dotenv
import asyncio
import aiohttp  # 用于发送真实网络请求
import json

# 加载配置
load_dotenv(override=True)

# ---------------------------- 1. 真实的查询工具 ----------------------------

class NeoPriceTool(BaseTool):
    """查询 Neo N3 链上资产的实时价格工具"""
    name: str = "neo_price_check"
    description: str = "Get REAL-TIME price and market data for NEO or GAS tokens."
    
    parameters: dict = {
        "type": "object",
        "properties": {
            "token_symbol": {
                "type": "string",
                "description": "Token symbol, e.g., 'NEO' or 'GAS'"
            }
        },
        "required": ["token_symbol"]
    }

    async def execute(self, token_symbol: str) -> str:
        symbol = token_symbol.lower()
        
        # 简单的映射，因为 API ID 可能不一样
        coin_id = "neo" if "neo" in symbol else "gas"
        
        print(f"\n  🌐 [Tool] 正在连接 CoinGecko API 查询 {coin_id.upper()} 价格...")

        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd&include_24hr_change=true"

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        # 解析返回的 JSON
                        price = data[coin_id]['usd']
                        change = data[coin_id]['usd_24h_change']
                        
                        return json.dumps({
                            "asset": coin_id.upper(),
                            "current_price_usd": price,
                            "change_24h": f"{change:.2f}%",
                            "source": "CoinGecko Public API"
                        })
                    else:
                        return f"Error: API returned status {response.status}"
        except Exception as e:
            return f"Network Error: {str(e)}"


# ---------------------------- 2. Agent 定义 ----------------------------

class NeoAnalystAgent(ToolCallAgent):
    name: str = "neo_analyst"
    description: str = "Expert Neo Ecosystem Analyst"

    system_prompt: str = """
    你是一个专业的 Neo 区块链投资顾问。
    
    你的工作流程：
    1. 当用户问价格时，必须调用 `neo_price_check` 工具。
    2. 获得真实数据后，你需要分析这个涨跌幅（比如跌了就安慰用户，涨了就恭喜用户）。
    3. 回答要简练、幽默一点。
    4. 如果用户想退出，请礼貌道别。
    """

    # 注册工具
    available_tools: ToolManager = Field(default_factory=lambda: ToolManager([
        NeoPriceTool(),
    ]))


# ---------------------------- 3. 主程序 (交互模式) ----------------------------

async def main():
    print("\n" + "="*40)
    print("🤖 SpoonOS Neo-Brief Agent (在线版)")
    print("💡 提示: 输入 'quit' 或 'exit' 退出程序")
    print("="*40 + "\n")

    # 初始化 Agent (使用 OpenAI)
    analyst = NeoAnalystAgent(
        llm=ChatBot(
            llm_provider="openai",
            model_name="gpt-4o" 
        )
    )
    
    # 开启对话循环
    while True:
        # 1. 获取用户输入
        try:
            user_query = input("👤 用户 (User): ").strip()
        except EOFError:
            break

        # 2. 检查退出条件
        if user_query.lower() in ['quit', 'exit', 'q']:
            print("👋 再见！Happy Hacking!")
            break
        
        if not user_query:
            continue

        print("🤖 Agent: 思考中...", end="\r") # \r 让光标回到行首，做个简单的加载效果

        # 3. Agent 执行
        try:
            # run() 会自动处理思考和工具调用
            response = await analyst.run(user_query)
            
            # 打印结果
            print(f"\n📝 简报 (Report):\n{response}\n")
            print("-" * 30)
            
            # 每次对话完清空历史，防止 Token 消耗过大（省钱技巧）
            # 如果你想保留上下文聊天，可以注释掉这一行
            analyst.clear() 
            
        except Exception as e:
            print(f"\n❌ 发生错误: {e}\n")

if __name__ == "__main__":
    asyncio.run(main())