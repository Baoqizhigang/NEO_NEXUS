# neo_brief/market_tools.py

def get_neo_price(token_symbol: str) -> str:
    """
    查询 Neo N3 链上资产的当前价格。
    Args:
        token_symbol: 代币符号 (e.g., NEO, GAS).
    """
    symbol = token_symbol.upper()
    print(f"  [Tool Log] 正在查询 {symbol} 的价格...") # 加个日志方便看
    
    # 模拟数据 - 这一步一定要跑通
    if symbol == "NEO":
        return '{"price": 14.50, "currency": "USD", "trend": "bullish"}'
    elif symbol == "GAS":
        return '{"price": 4.20, "currency": "USD", "trend": "stable"}'
    else:
        return f'{{"error": "Price data for {symbol} not available."}}'

# 必须把工具放进列表里，SpoonOS 才能认
tools_list = [get_neo_price]
