import pytest
from fastapi.testclient import TestClient
from app.main import app, positions, trades

client = TestClient(app)


# -------------------------
# Test setup / teardown
# -------------------------
@pytest.fixture(autouse=True)
def reset_state():
    """
    Ensure clean in-memory state before each test.
    """
    positions.clear()
    trades.clear()
    yield
    positions.clear()
    trades.clear()


# -------------------------
# Helper
# -------------------------
def add_trade(symbol, side, price, quantity):
    return client.post(
        "/trades",
        json={
            "symbol": symbol,
            "side": side,
            "price": price,
            "quantity": quantity,
        },
    )


# -------------------------
# Tests
# -------------------------
def test_fifo_realized_pnl_simple():
    add_trade("BTC", "buy", 40000, 1)
    add_trade("BTC", "buy", 42000, 1)
    add_trade("BTC", "sell", 43000, 1)

    pnl = client.get("/pnl").json()

    assert pnl["realized_pnl"] == 3000
    assert pnl["unrealized_pnl"] == (44000 - 42000) * 1
    assert pnl["total_pnl"] == pnl["realized_pnl"] + pnl["unrealized_pnl"]


def test_fifo_partial_lot_consumption():
    add_trade("BTC", "buy", 40000, 2)
    add_trade("BTC", "sell", 45000, 1)

    portfolio = client.get("/portfolio").json()
    pnl = client.get("/pnl").json()

    assert portfolio["BTC"]["quantity"] == 1
    assert portfolio["BTC"]["avg_entry_price"] == 40000
    assert pnl["realized_pnl"] == 5000
    assert pnl["unrealized_pnl"] == 4000


def test_sell_more_than_owned_should_fail():
    """
    Can't sell more than owned. Should raise 400 error.
    """
    add_trade("BTC", "buy", 40000, 1)
    response = add_trade("BTC", "sell", 45000, 2)

    assert response.status_code == 400
    assert "Insufficient quantity" in response.json()["detail"]


def test_multiple_symbols_isolated():
    """
    BTC and ETH positions must be independent.
    """
    add_trade("BTC", "buy", 40000, 1)
    add_trade("ETH", "buy", 2000, 10)
    add_trade("BTC", "sell", 42000, 1)

    portfolio = client.get("/portfolio").json()
    pnl = client.get("/pnl").json()

    assert "BTC" not in portfolio
    assert "ETH" in portfolio

    assert portfolio["ETH"]["quantity"] == 10

    assert pnl["realized_pnl"] == 2000
    
def test_unknown_side():
    """
    Only buy and sell are supported.
    """
    response = add_trade("BTC", "keep", 40000, 1)
    
    assert response.status_code == 422
    assert "Input should be" in response.json()["detail"][0]["msg"]

def test_latest_price_not_available():
    """
    If a symbol is not in LATEST_PRICES, it should error.
    """
    add_trade("USDT", "buy", 1, 1)
    
    portfolio = client.get("/portfolio").json()
    pnl = client.get("/pnl").json()
    
    assert "latest price not available" in pnl["detail"].lower()
    assert "latest price not available" in pnl["detail"].lower()