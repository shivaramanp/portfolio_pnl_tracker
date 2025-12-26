from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, List, Literal
from collections import deque
from datetime import datetime
import uuid

app = FastAPI(title="Portfolio & PnL Tracker")

# ----------------------------
# Hardcoded latest prices
# ----------------------------
LATEST_PRICES = {
    "BTC": 44000.0,
    "ETH": 2000.0,
}

# ----------------------------
# In-memory state
# ----------------------------
trades = []

positions: Dict[str, dict] = {}
# positions[symbol] = {
#     "lots": deque([{ "qty": float, "price": float }]),
#     "realized_pnl": float
# }

# ----------------------------
# Models
# ----------------------------
class TradeRequest(BaseModel):
    symbol: str = Field(
        ...,
        json_schema_extra={"example": "BTC"}
    )
    side: Literal["buy", "sell"]
    price: float
    quantity: float
    timestamp: datetime | None = None


class TradeResponse(BaseModel):
    id: str
    symbol: str
    side: str
    price: float
    quantity: float
    timestamp: datetime


# ----------------------------
# Helpers
# ----------------------------
def get_position(symbol: str):
    if symbol not in positions:
        positions[symbol] = {
            "lots": deque(),
            "realized_pnl": 0.0
        }
    return positions[symbol]


def process_buy(symbol: str, price: float, qty: float):
    pos = get_position(symbol)
    pos["lots"].append({
        "qty": qty,
        "price": price
    })


def process_sell(symbol: str, price: float, qty: float):
    pos = get_position(symbol)
    remaining = qty
    
    if remaining > sum(lot["qty"] for lot in pos["lots"]):
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient quantity to sell for {symbol}"
        )

    while remaining > 0:
        lot = pos["lots"][0]
        lot_qty = lot["qty"]

        consumed = min(remaining, lot_qty)
        pnl = (price - lot["price"]) * consumed
        pos["realized_pnl"] += pnl

        lot["qty"] -= consumed
        remaining -= consumed

        if lot["qty"] == 0:
            pos["lots"].popleft()

def calculate_avg_price(lots: deque) -> float:
    total_qty = sum(l["qty"] for l in lots)
    if total_qty == 0:
        return 0.0
    total_cost = sum(l["qty"] * l["price"] for l in lots)
    return total_cost / total_qty


# ----------------------------
# API Endpoints
# ----------------------------
@app.post("/trades", response_model=TradeResponse)
def add_trade(trade: TradeRequest):
    trade_id = str(uuid.uuid4())
    timestamp = trade.timestamp or datetime.utcnow()

    record = {
        "id": trade_id,
        "symbol": trade.symbol,
        "side": trade.side,
        "price": trade.price,
        "quantity": trade.quantity,
        "timestamp": timestamp,
    }

    # Apply trade
    if trade.side == "buy":
        process_buy(trade.symbol, trade.price, trade.quantity)
    else:
        process_sell(trade.symbol, trade.price, trade.quantity)

    trades.append(record)
    return record


@app.get("/portfolio")
def get_portfolio():
    result = {}

    for symbol, pos in positions.items():
        lots = pos["lots"]
        if lots == deque():
            continue
        total_qty = sum(l["qty"] for l in lots)
        avg_price = calculate_avg_price(lots)

        result[symbol] = {
            "quantity": total_qty,
            "avg_entry_price": avg_price,
            "open_lots": list(lots),
        }

    return result


@app.get("/pnl")
def get_pnl():
    realized = 0.0
    unrealized = 0.0

    for symbol, pos in positions.items():
        realized += pos["realized_pnl"]
        market_price = LATEST_PRICES.get(symbol)

        if market_price is None:
            raise HTTPException(
            status_code=400,
            detail=f"Latest price not available for {symbol}"
        )

        for lot in pos["lots"]:
            unrealized += (market_price - lot["price"]) * lot["qty"]

    return {
        "realized_pnl": realized,
        "unrealized_pnl": unrealized,
        "total_pnl": realized + unrealized,
    }