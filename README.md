# Paper Trading API

A FastAPI backend for simulated (paper) stock trading. Users sign up, get a virtual cash balance, and can practice buying and selling stocks without risking real money. Full trade history and portfolio P&L are tracked per user.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Configuration](#configuration)
  - [Running the Server](#running-the-server)
- [API Reference](#api-reference)
  - [Auth](#auth)
  - [Trades](#trades)
  - [Portfolio](#portfolio)
- [Request & Response Examples](#request--response-examples)
  - [Signup](#signup)
  - [Login](#login)
  - [Buy](#buy)
  - [Sell](#sell)
  - [Portfolio](#portfolio-1)
  - [Portfolio with Live P&L](#portfolio-with-live-pl)
- [Database Schema](#database-schema)
- [Switching to PostgreSQL](#switching-to-postgresql)
- [Design Decisions](#design-decisions)

---

## Features

- JWT-based authentication (signup / login)
- Each new user starts with a configurable virtual cash balance (default: ₹1,00,000)
- Buy and sell stocks at any price you supply
- Weighted average cost basis maintained on every buy
- Portfolio view with holdings and unrealized P&L (pass current prices via query param)
- Full trade history with per-symbol filtering
- SQLite out of the box; swap to PostgreSQL with one env var change
- Interactive Swagger docs at `/docs`

---

## Tech Stack

| Layer | Library |
|-------|---------|
| Framework | FastAPI 0.115 |
| Server | Uvicorn |
| ORM | SQLAlchemy 2.0 |
| Validation | Pydantic v2 |
| Auth | python-jose (JWT) + passlib (bcrypt) |
| Database | SQLite (default) / PostgreSQL |

---

## Project Structure

```
finvasia_papertrading/
├── .env                  # Environment variables (not committed in production)
├── requirements.txt
├── main.py               # App factory, DB init, CORS, router registration
├── database.py           # SQLAlchemy engine, session, Base
├── models.py             # ORM models: User, Holding, Transaction
├── schemas.py            # Pydantic request/response schemas
├── auth.py               # JWT creation/decoding, bcrypt helpers
├── dependencies.py       # get_current_user FastAPI dependency
└── routers/
    ├── __init__.py
    ├── auth.py           # /auth/* endpoints
    ├── trades.py         # /trades/* endpoints
    └── portfolio.py      # /portfolio/* endpoints
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- pip

### Installation

```bash
# Clone / copy the project
cd finvasia_papertrading

# Create and activate a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt
```

### Configuration

All configuration lives in `.env`. Copy and edit it before running:

```bash
cp .env .env.local   # optional, keep originals clean
```

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | `change-this-...` | Secret used to sign JWTs. **Change in production.** |
| `ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime in minutes |
| `DATABASE_URL` | `sqlite:///./papertrading.db` | SQLAlchemy database URL |
| `STARTING_BALANCE` | `100000.0` | Virtual cash given to every new user |

To generate a secure secret key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### Running the Server

```bash
uvicorn main:app --reload
```

The server starts at `http://localhost:8000`.

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## API Reference

All protected endpoints require a `Bearer` token in the `Authorization` header:

```
Authorization: Bearer <access_token>
```

### Auth

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/auth/signup` | No | Register a new user |
| POST | `/auth/login` | No | Login and receive a JWT |
| GET | `/auth/me` | Yes | Get current user profile and balance |

### Trades

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/trades/buy` | Yes | Buy shares of a stock |
| POST | `/trades/sell` | Yes | Sell shares of a stock |
| GET | `/trades/history` | Yes | Get recent trade history (default last 50) |

**Query params for `/trades/history`:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit` | int | `50` | Max number of records to return |

### Portfolio

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/portfolio` | Yes | Holdings summary (no live prices) |
| GET | `/portfolio/pnl` | Yes | Holdings with live P&L (pass current prices) |
| GET | `/portfolio/transactions` | Yes | Full transaction log, optionally filtered |

**Query params for `/portfolio/pnl`:**

| Param | Type | Description |
|-------|------|-------------|
| `prices` | string | Comma-separated `SYMBOL:price` pairs, e.g. `RELIANCE:2500,TCS:3800` |

**Query params for `/portfolio/transactions`:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `symbol` | string | — | Filter by stock symbol |
| `limit` | int | `100` | Max records to return |

---

## Request & Response Examples

### Signup

```http
POST /auth/signup
Content-Type: application/json

{
  "email": "anshul@example.com",
  "username": "anshul",
  "password": "secret123"
}
```

```json
{
  "id": 1,
  "email": "anshul@example.com",
  "username": "anshul",
  "balance": 100000.0,
  "created_at": "2026-04-21T10:00:00Z"
}
```

---

### Login

```http
POST /auth/login
Content-Type: application/json

{
  "username": "anshul",
  "password": "secret123"
}
```

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

---

### Buy

```http
POST /trades/buy
Authorization: Bearer <token>
Content-Type: application/json

{
  "symbol": "RELIANCE",
  "quantity": 10,
  "price": 2500.00
}
```

```json
{
  "id": 1,
  "symbol": "RELIANCE",
  "trade_type": "BUY",
  "quantity": 10,
  "price": 2500.0,
  "total_value": 25000.0,
  "created_at": "2026-04-21T10:05:00Z",
  "balance_after": 75000.0
}
```

Errors:
- `400 Bad Request` — insufficient balance

---

### Sell

```http
POST /trades/sell
Authorization: Bearer <token>
Content-Type: application/json

{
  "symbol": "RELIANCE",
  "quantity": 5,
  "price": 2700.00
}
```

```json
{
  "id": 2,
  "symbol": "RELIANCE",
  "trade_type": "SELL",
  "quantity": 5,
  "price": 2700.0,
  "total_value": 13500.0,
  "created_at": "2026-04-21T11:00:00Z",
  "balance_after": 88500.0
}
```

Errors:
- `400 Bad Request` — insufficient holdings (trying to sell more than you own)

---

### Portfolio

```http
GET /portfolio
Authorization: Bearer <token>
```

```json
{
  "username": "anshul",
  "cash_balance": 88500.0,
  "holdings": [
    {
      "symbol": "RELIANCE",
      "quantity": 5,
      "avg_buy_price": 2500.0,
      "current_price": null,
      "current_value": null,
      "unrealized_pnl": null,
      "unrealized_pnl_pct": null
    }
  ],
  "total_invested": 12500.0,
  "total_current_value": 0.0,
  "total_unrealized_pnl": 0.0,
  "total_unrealized_pnl_pct": 0.0,
  "portfolio_value": 88500.0
}
```

---

### Portfolio with Live P&L

```http
GET /portfolio/pnl?prices=RELIANCE:2700,TCS:3850
Authorization: Bearer <token>
```

```json
{
  "username": "anshul",
  "cash_balance": 88500.0,
  "holdings": [
    {
      "symbol": "RELIANCE",
      "quantity": 5,
      "avg_buy_price": 2500.0,
      "current_price": 2700.0,
      "current_value": 13500.0,
      "unrealized_pnl": 1000.0,
      "unrealized_pnl_pct": 8.0
    }
  ],
  "total_invested": 12500.0,
  "total_current_value": 13500.0,
  "total_unrealized_pnl": 1000.0,
  "total_unrealized_pnl_pct": 8.0,
  "portfolio_value": 102000.0
}
```

---

## Database Schema

```
users
├── id              INTEGER  PK
├── email           TEXT     UNIQUE
├── username        TEXT     UNIQUE
├── hashed_password TEXT
├── balance         REAL     (virtual cash)
└── created_at      DATETIME

holdings             (one row per user per symbol; deleted when qty hits 0)
├── id              INTEGER  PK
├── user_id         INTEGER  FK → users.id
├── symbol          TEXT
├── quantity        INTEGER
└── avg_buy_price   REAL     (weighted average, updated on every BUY)

transactions         (append-only trade log)
├── id              INTEGER  PK
├── user_id         INTEGER  FK → users.id
├── symbol          TEXT
├── trade_type      ENUM     BUY | SELL
├── quantity        INTEGER
├── price           REAL
├── total_value     REAL
└── created_at      DATETIME
```

---

## Switching to PostgreSQL

1. Install the driver:
   ```bash
   pip install psycopg2-binary
   ```

2. Update `.env`:
   ```
   DATABASE_URL=postgresql://user:password@localhost:5432/papertrading
   ```

3. Restart the server — SQLAlchemy handles the rest.

---

## Design Decisions

**Prices are caller-supplied.**
Paper trading has no live market feed. Every buy/sell request includes the price the caller wants to execute at. To add real prices later, wrap the buy/sell routes to fetch prices from a market data API (e.g. Finvasia / Shoonya WebSocket feed) before persisting the trade.

**Weighted average cost basis.**
On each BUY the `avg_buy_price` in `holdings` is recalculated as a weighted average of the old position and the new purchase. This gives accurate P&L on partial sells.

**Holdings row is deleted when quantity reaches zero.**
Keeps the holdings table clean. Full history is always available in `transactions`.

**SQLite by default.**
Zero infrastructure required to get started. One env var change moves you to PostgreSQL for production.
