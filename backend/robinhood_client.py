import robin_stocks.robinhood as rh
import pandas as pd
import numpy as np
import ta
from typing import Optional
from config import settings


class RobinhoodClient:
    def __init__(self):
        self._logged_in = False

    def login(self) -> dict:
        try:
            login_result = rh.login(
                username=settings.robinhood_username,
                password=settings.robinhood_password,
                mfa_code=settings.robinhood_mfa_code or None,
                store_session=True,
            )
            self._logged_in = True
            return {"success": True, "result": login_result}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_account_info(self) -> dict:
        try:
            profile = rh.profiles.load_account_profile()
            portfolio = rh.profiles.load_portfolio_profile()
            return {
                "buying_power": float(profile.get("buying_power", 0)),
                "portfolio_value": float(portfolio.get("market_value", 0)),
                "total_equity": float(portfolio.get("equity", 0)),
                "day_trades_remaining": profile.get("day_trades_protection", "N/A"),
                "pattern_day_trader": profile.get("is_pattern_day_trader", False),
            }
        except Exception as e:
            return {"error": str(e)}

    def get_portfolio_positions(self) -> list:
        try:
            positions = rh.account.get_open_stock_positions()
            result = []
            for pos in positions:
                if float(pos.get("quantity", 0)) > 0:
                    symbol = rh.stocks.get_symbol_by_url(pos["instrument"])
                    quote = rh.stocks.get_latest_price(symbol)
                    price = float(quote[0]) if quote else 0
                    quantity = float(pos.get("quantity", 0))
                    avg_cost = float(pos.get("average_buy_price", 0))
                    result.append({
                        "symbol": symbol,
                        "quantity": quantity,
                        "average_buy_price": avg_cost,
                        "current_price": price,
                        "market_value": price * quantity,
                        "unrealized_pnl": (price - avg_cost) * quantity,
                        "unrealized_pnl_pct": ((price - avg_cost) / avg_cost * 100) if avg_cost > 0 else 0,
                    })
            return result
        except Exception as e:
            return [{"error": str(e)}]

    def get_stock_quote(self, symbol: str) -> dict:
        try:
            quote = rh.stocks.get_stock_quote_by_symbol(symbol)
            if not quote:
                return {"error": f"No quote found for {symbol}"}
            return {
                "symbol": symbol,
                "ask_price": float(quote.get("ask_price", 0)),
                "bid_price": float(quote.get("bid_price", 0)),
                "last_trade_price": float(quote.get("last_trade_price", 0)),
                "last_extended_hours_trade_price": float(quote.get("last_extended_hours_trade_price") or 0),
                "previous_close": float(quote.get("previous_close", 0)),
                "trading_halted": quote.get("trading_halted", False),
            }
        except Exception as e:
            return {"error": str(e)}

    def get_stock_fundamentals(self, symbol: str) -> dict:
        try:
            fundamentals = rh.stocks.get_fundamentals(symbol)
            if not fundamentals or not fundamentals[0]:
                return {"error": f"No fundamentals for {symbol}"}
            f = fundamentals[0]
            return {
                "symbol": symbol,
                "market_cap": float(f.get("market_cap") or 0),
                "pe_ratio": float(f.get("pe_ratio") or 0),
                "pb_ratio": float(f.get("pb_ratio") or 0),
                "eps": float(f.get("eps") or 0),
                "dividend_yield": float(f.get("dividend_yield") or 0),
                "52_week_high": float(f.get("high_52_weeks") or 0),
                "52_week_low": float(f.get("low_52_weeks") or 0),
                "description": f.get("description", ""),
                "sector": f.get("sector", ""),
                "industry": f.get("industry", ""),
            }
        except Exception as e:
            return {"error": str(e)}

    def get_historical_prices(self, symbol: str, interval: str = "day", span: str = "3month") -> dict:
        try:
            historicals = rh.stocks.get_stock_historicals(symbol, interval=interval, span=span)
            if not historicals:
                return {"error": f"No historical data for {symbol}"}
            prices = [
                {
                    "date": h["begins_at"],
                    "open": float(h["open_price"]),
                    "high": float(h["high_price"]),
                    "low": float(h["low_price"]),
                    "close": float(h["close_price"]),
                    "volume": int(h["volume"]),
                }
                for h in historicals
            ]
            return {"symbol": symbol, "interval": interval, "span": span, "prices": prices}
        except Exception as e:
            return {"error": str(e)}

    def calculate_technical_indicators(self, symbol: str) -> dict:
        try:
            historicals = rh.stocks.get_stock_historicals(symbol, interval="day", span="3month")
            if not historicals:
                return {"error": f"No data for {symbol}"}

            df = pd.DataFrame([
                {"close": float(h["close_price"]), "high": float(h["high_price"]),
                 "low": float(h["low_price"]), "volume": int(h["volume"])}
                for h in historicals
            ])

            close = df["close"]
            high = df["high"]
            low = df["low"]
            volume = df["volume"]

            rsi = ta.momentum.RSIIndicator(close=close, window=14).rsi()
            macd_indicator = ta.trend.MACD(close=close)
            bb = ta.volatility.BollingerBands(close=close)
            sma_20 = ta.trend.SMAIndicator(close=close, window=20).sma_indicator()
            sma_50 = ta.trend.SMAIndicator(close=close, window=50).sma_indicator()

            latest_price = float(close.iloc[-1])
            return {
                "symbol": symbol,
                "current_price": latest_price,
                "rsi_14": round(float(rsi.iloc[-1]), 2),
                "macd": round(float(macd_indicator.macd().iloc[-1]), 4),
                "macd_signal": round(float(macd_indicator.macd_signal().iloc[-1]), 4),
                "macd_histogram": round(float(macd_indicator.macd_diff().iloc[-1]), 4),
                "bb_upper": round(float(bb.bollinger_hband().iloc[-1]), 2),
                "bb_middle": round(float(bb.bollinger_mavg().iloc[-1]), 2),
                "bb_lower": round(float(bb.bollinger_lband().iloc[-1]), 2),
                "sma_20": round(float(sma_20.iloc[-1]), 2),
                "sma_50": round(float(sma_50.iloc[-1]), 2) if not np.isnan(float(sma_50.iloc[-1])) else None,
                "price_vs_sma20_pct": round((latest_price - float(sma_20.iloc[-1])) / float(sma_20.iloc[-1]) * 100, 2),
                "volume_latest": int(volume.iloc[-1]),
                "volume_avg_20": int(volume.tail(20).mean()),
            }
        except Exception as e:
            return {"error": str(e)}

    def get_market_movers(self) -> dict:
        try:
            top_gainers = rh.markets.get_top_100()
            movers = rh.markets.get_market_movers()
            return {
                "top_100": [{"symbol": s.get("symbol"), "price": s.get("last_trade_price")} for s in (top_gainers or [])[:10]],
                "movers": movers or [],
            }
        except Exception as e:
            return {"error": str(e)}

    def search_stocks(self, query: str) -> list:
        try:
            results = rh.stocks.find_instrument_data(query)
            return [
                {"symbol": r.get("symbol"), "name": r.get("name"), "type": r.get("type")}
                for r in (results or [])[:10]
            ]
        except Exception as e:
            return [{"error": str(e)}]

    def place_buy_order(self, symbol: str, quantity: float, order_type: str = "market",
                        limit_price: Optional[float] = None) -> dict:
        if settings.paper_trading:
            quote = self.get_stock_quote(symbol)
            price = quote.get("last_trade_price", 0)
            return {
                "paper_trade": True,
                "action": "buy",
                "symbol": symbol,
                "quantity": quantity,
                "simulated_price": price,
                "simulated_total": price * quantity,
                "message": f"PAPER TRADE: Would buy {quantity} shares of {symbol} at ~${price:.2f}",
            }

        try:
            if order_type == "limit" and limit_price:
                order = rh.orders.order_buy_limit(symbol, quantity, limit_price)
            else:
                order = rh.orders.order_buy_market(symbol, quantity)
            return {"success": True, "order": order}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def place_sell_order(self, symbol: str, quantity: float, order_type: str = "market",
                         limit_price: Optional[float] = None) -> dict:
        if settings.paper_trading:
            quote = self.get_stock_quote(symbol)
            price = quote.get("last_trade_price", 0)
            return {
                "paper_trade": True,
                "action": "sell",
                "symbol": symbol,
                "quantity": quantity,
                "simulated_price": price,
                "simulated_total": price * quantity,
                "message": f"PAPER TRADE: Would sell {quantity} shares of {symbol} at ~${price:.2f}",
            }

        try:
            if order_type == "limit" and limit_price:
                order = rh.orders.order_sell_limit(symbol, quantity, limit_price)
            else:
                order = rh.orders.order_sell_market(symbol, quantity)
            return {"success": True, "order": order}
        except Exception as e:
            return {"success": False, "error": str(e)}
