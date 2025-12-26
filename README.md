Portfolio & PnL Tracker (python, FastAPI)

A simple in-memory backend service that tracks trades, portfolio positions, and profit & loss (PnL).

⸻

Design Overview
	•	Single user, in-memory state (no database)
	•	FIFO (First-In-First-Out) cost basis for realized PnL
	•	Each symbol maintains a queue of open buy lots
	•	Sells consume buy lots in FIFO order
	•	Realized PnL is calculated at sell time
	•	Unrealized PnL is calculated using hardcoded latest prices

Core Data Structures
	•	trades: append-only list of all trades
	•	positions[symbol]:
	    •	lots: FIFO queue of {quantity, price}
	    •	realized_pnl: cumulative realized PnL for the symbol

⸻

PnL Logic
  •	Realized PnL
     Calculated when a sell occurs by matching sell quantity against FIFO buy lots.
  •	Unrealized PnL
     Calculated from remaining open lots using a static price map.

Assumptions
	•	Single user only
	•	No short selling
	•	Sells cannot exceed owned quantity
	•	Prices and quantities are positive
	•	Floating-point precision is acceptable for this exercise
	•	Latest prices are static and hardcoded

⸻

Project Structure
portfolio_pnl_tracker/
├── app/
│   ├── __init__.py
│   └── main.py
├── tests/
│   └── test_portfolio_pnl.py
├── requirements.txt
└── README.md

⸻
Setup & Run

Requirements
	•	Python 3.11 or 3.12 recommended

Install dependencies
    pip install -r requirements.txt

Run the service
    uvicorn app.main:app --reload

API docs:
    http://127.0.0.1:8000/docs

Running Tests
    PYTHONPATH=. pytest -v

⸻
Tests validate:
	•	FIFO realized PnL
	•	Partial lot consumption
	•	Error handling on oversell
	•	Isolation across multiple symbols
	•	Unknown operation
	•	Latest price not available

⸻
How to interact with the service:
You can use any of the below mnetioned 3 methods
1. Using a Web Browser (Swagger UI)
open http://127.0.0.1:8000/docs and select any API endpoint and click Try it out

2. Using curl in a terminal
curl -X POST http://127.0.0.1:8000/trades \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "BTC",
    "side": "buy",
    "price": 40000,
    "quantity": 1
  }'

  curl http://127.0.0.1:8000/portfolio
  curl http://127.0.0.1:8000/pnl

  3. Using postman
	•	Method: POST
	•	URL: http://127.0.0.1:8000/trades
	•	Body: raw JSON

	•	Method: GET
	•	URL: http://127.0.0.1:8000/portfolio

	•	Method: GET
	•	URL: http://127.0.0.1:8000/pnl