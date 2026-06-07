import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from agent import TradingAgent
from robinhood_client import RobinhoodClient
from config import settings

app = FastAPI(title="Robinhood Trading Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_agent: TradingAgent | None = None
_rh_client: RobinhoodClient | None = None


def get_agent() -> TradingAgent:
    global _agent
    if _agent is None:
        _agent = TradingAgent()
    return _agent


def get_rh() -> RobinhoodClient:
    global _rh_client
    if _rh_client is None:
        _rh_client = RobinhoodClient()
        _rh_client.login()
    return _rh_client


class ChatRequest(BaseModel):
    message: str


@app.get("/api/health")
def health():
    return {"status": "ok", "paper_trading": settings.paper_trading}


@app.post("/api/chat")
def chat(req: ChatRequest):
    agent = get_agent()

    def generate():
        for chunk in agent.chat(req.message):
            yield chunk

    return StreamingResponse(generate(), media_type="application/x-ndjson")


@app.get("/api/account")
def account():
    rh = get_rh()
    data = rh.get_account_info()
    if "error" in data:
        raise HTTPException(status_code=500, detail=data["error"])
    return data


@app.get("/api/positions")
def positions():
    rh = get_rh()
    data = rh.get_portfolio_positions()
    return data


@app.get("/api/portfolio")
def portfolio():
    rh = get_rh()
    account = rh.get_account_info()
    positions = rh.get_portfolio_positions()
    return {"account": account, "positions": positions}


@app.get("/api/quote/{symbol}")
def quote(symbol: str):
    rh = get_rh()
    data = rh.get_stock_quote(symbol.upper())
    if "error" in data:
        raise HTTPException(status_code=404, detail=data["error"])
    return data


@app.get("/api/technicals/{symbol}")
def technicals(symbol: str):
    rh = get_rh()
    data = rh.calculate_technical_indicators(symbol.upper())
    if "error" in data:
        raise HTTPException(status_code=404, detail=data["error"])
    return data


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.host, port=settings.port, reload=True)
