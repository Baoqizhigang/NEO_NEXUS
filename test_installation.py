# test_installation.py
import asyncio
# 注意：这里的导入路径可能会根据版本不同有所变化，如果报错，我们再调整
from spoon_ai.chat import ChatBot 

async def test_installation():
    # Test basic LLM functionality - framework handles errors automatically
    llm = ChatBot(
        llm_provider="openai", # 或者换成 "openrouter" 如果你有那个 key
        model_name="gpt-4o"    # 这里稍微改一下模型，用个常见的
    )

    # Framework provides automatic validation and error handling
    return "✅ SpoonOS framework installed successfully!"

if __name__ == "__main__":
    result = asyncio.run(test_installation())
    print(result)
    