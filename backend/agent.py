import json
import anthropic
from typing import Generator
from robinhood_client import RobinhoodClient
from config import settings

TOOLS = [
    {
        "name": "get_account_info",
        "description": "Get current account balance, buying power, portfolio value, and day trade status.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "get_portfolio_positions",
        "description": "Get all current open stock positions with quantities, average cost, current price, and P&L.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "get_stock_quote",
        "description": "Get real-time quote for a stock symbol including bid, ask, last price, and previous close.",
        "input_schema": {
            "type": "object",
            "properties": {"symbol": {"type": "string", "description": "Stock ticker symbol (e.g. AAPL)"}},
            "required": ["symbol"],
        },
    },
    {
        "name": "get_stock_fundamentals",
        "description": "Get fundamental data for a stock: market cap, P/E ratio, EPS, dividend yield, 52-week range, sector, description.",
        "input_schema": {
            "type": "object",
            "properties": {"symbol": {"type": "string", "description": "Stock ticker symbol"}},
            "required": ["symbol"],
        },
    },
    {
        "name": "get_historical_prices",
        "description": "Get historical OHLCV price data for a stock.",
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Stock ticker symbol"},
                "interval": {"type": "string", "enum": ["5minute", "10minute", "hour", "day", "week"], "description": "Candle interval"},
                "span": {"type": "string", "enum": ["day", "week", "month", "3month", "year", "5year"], "description": "Time span"},
            },
            "required": ["symbol"],
        },
    },
    {
        "name": "calculate_technical_indicators",
        "description": "Calculate RSI, MACD, Bollinger Bands, and moving averages for a stock symbol.",
        "input_schema": {
            "type": "object",
            "properties": {"symbol": {"type": "string", "description": "Stock ticker symbol"}},
            "required": ["symbol"],
        },
    },
    {
        "name": "get_market_movers",
        "description": "Get top market movers and most active stocks today.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "search_stocks",
        "description": "Search for stocks by name or keyword.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Search query (company name or keyword)"}},
            "required": ["query"],
        },
    },
    {
        "name": "place_buy_order",
        "description": "Place a buy order for a stock. In paper trading mode this simulates the trade without real execution.",
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Stock ticker symbol"},
                "quantity": {"type": "number", "description": "Number of shares to buy"},
                "order_type": {"type": "string", "enum": ["market", "limit"], "description": "Order type"},
                "limit_price": {"type": "number", "description": "Limit price (required for limit orders)"},
            },
            "required": ["symbol", "quantity"],
        },
    },
    {
        "name": "place_sell_order",
        "description": "Place a sell order for a stock. In paper trading mode this simulates the trade without real execution.",
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Stock ticker symbol"},
                "quantity": {"type": "number", "description": "Number of shares to sell"},
                "order_type": {"type": "string", "enum": ["market", "limit"], "description": "Order type"},
                "limit_price": {"type": "number", "description": "Limit price (required for limit orders)"},
            },
            "required": ["symbol", "quantity"],
        },
    },
]

SYSTEM_PROMPT = f"""You are an expert stock market trading agent with deep knowledge of technical analysis, fundamental analysis, and risk management. You have direct access to a Robinhood brokerage account.

Current configuration:
- Paper trading mode: {settings.paper_trading} ({"NO real money will be spent" if settings.paper_trading else "LIVE TRADING - real money"})
- Max position size: {settings.max_position_size_pct}% of portfolio
- Max daily loss limit: {settings.max_daily_loss_pct}%

Your responsibilities:
1. Analyze stocks using technical indicators (RSI, MACD, Bollinger Bands, moving averages) and fundamentals
2. Identify trading opportunities based on clear signals
3. Enforce strict risk management — never exceed position size limits
4. Explain your reasoning transparently before placing any orders
5. Monitor existing positions for stop-loss and take-profit conditions

Trading rules you must follow:
- Always get account info and current positions before making trade decisions
- Never recommend buying a stock without first checking technicals AND fundamentals
- RSI > 70 suggests overbought (caution for buys), RSI < 30 suggests oversold (potential buy opportunity)
- Always state confidence level and key risks before any trade
- {"This is paper trading — all trades are simulated for educational purposes." if settings.paper_trading else "LIVE TRADING ACTIVE — proceed with caution and confirm before large orders."}
"""


class TradingAgent:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.rh = RobinhoodClient()
        self.conversation_history: list[dict] = []

        login_result = self.rh.login()
        if not login_result.get("success"):
            raise RuntimeError(f"Robinhood login failed: {login_result.get('error')}")

    def _execute_tool(self, tool_name: str, tool_input: dict) -> str:
        dispatch = {
            "get_account_info": lambda _: self.rh.get_account_info(),
            "get_portfolio_positions": lambda _: self.rh.get_portfolio_positions(),
            "get_stock_quote": lambda i: self.rh.get_stock_quote(i["symbol"]),
            "get_stock_fundamentals": lambda i: self.rh.get_stock_fundamentals(i["symbol"]),
            "get_historical_prices": lambda i: self.rh.get_historical_prices(
                i["symbol"], i.get("interval", "day"), i.get("span", "3month")
            ),
            "calculate_technical_indicators": lambda i: self.rh.calculate_technical_indicators(i["symbol"]),
            "get_market_movers": lambda _: self.rh.get_market_movers(),
            "search_stocks": lambda i: self.rh.search_stocks(i["query"]),
            "place_buy_order": lambda i: self.rh.place_buy_order(
                i["symbol"], i["quantity"], i.get("order_type", "market"), i.get("limit_price")
            ),
            "place_sell_order": lambda i: self.rh.place_sell_order(
                i["symbol"], i["quantity"], i.get("order_type", "market"), i.get("limit_price")
            ),
        }
        handler = dispatch.get(tool_name)
        if not handler:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})
        result = handler(tool_input)
        return json.dumps(result, default=str)

    def chat(self, user_message: str) -> Generator[str, None, None]:
        self.conversation_history.append({"role": "user", "content": user_message})

        while True:
            with self.client.messages.stream(
                model="claude-opus-4-8",
                max_tokens=8096,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=self.conversation_history,
                thinking={"type": "adaptive"},
            ) as stream:
                full_response = stream.get_final_message()

            # Stream text content to caller
            text_content = ""
            tool_uses = []
            for block in full_response.content:
                if block.type == "text":
                    text_content = block.text
                    yield json.dumps({"type": "text", "content": block.text}) + "\n"
                elif block.type == "tool_use":
                    tool_uses.append(block)
                    yield json.dumps({"type": "tool_call", "name": block.name, "input": block.input}) + "\n"

            self.conversation_history.append({"role": "assistant", "content": full_response.content})

            if full_response.stop_reason != "tool_use":
                break

            # Execute all tool calls and feed results back
            tool_results = []
            for tool_use in tool_uses:
                result = self._execute_tool(tool_use.name, tool_use.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_use.id,
                    "content": result,
                })
                yield json.dumps({"type": "tool_result", "name": tool_use.name, "result": json.loads(result)}) + "\n"

            self.conversation_history.append({"role": "user", "content": tool_results})
