# neo_brief/main.py
import asyncio
from dotenv import load_dotenv
from spoon_ai.chat import ChatBot
# from market_tools import tools_list # 暂时先注释掉工具，先跑通对话

load_dotenv()

async def run_agent():
    print("🚀 Neo-Brief Agent 正在启动 (基础对话模式)...")
    
    # 1. 初始化
    agent = ChatBot(
        # 这里先不传 tools，因为源码显示它可能不会自动处理
        system_prompt="你是一个 Neo 区块链助手。请简短回答。"
    )

    # 2. 准备消息 (关键修改：必须是列表！)
    user_query = "你好，请介绍一下 Neo N3 是什么？"
    messages = [
        {"role": "user", "content": user_query}
    ]
    
    print(f"\n👤 用户: {user_query}")
    print("🤖 Agent 思考中...")

    # 3. 调用 .ask() 方法 (关键修改：用 ask 而不是 chat)
    # 注意：ask 返回的是字符串
    response_content = await agent.ask(messages=messages)
    
    print(f"\n📝 回答:\n{response_content}")

if __name__ == "__main__":
    asyncio.run(run_agent())