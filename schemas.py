from pydantic import BaseModel, EmailStr, field_validator
from datetime import datetime
from typing import Optional
from models import TradeType


# ── Auth ──────────────────────────────────────────────────────────────────────

class SignupRequest(BaseModel):
    email: EmailStr
    username: str
    password: str

    @field_validator("username")
    @classmethod
    def username_alphanumeric(cls, v: str) -> str:
        if not v.replace("_", "").isalnum():
            raise ValueError("Username must be alphanumeric (underscores allowed)")
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters")
        return v

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        return v


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    balance: float
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Trades ────────────────────────────────────────────────────────────────────

class TradeRequest(BaseModel):
    symbol: str
    quantity: int
    price: float

    @field_validator("symbol")
    @classmethod
    def symbol_upper(cls, v: str) -> str:
        return v.upper().strip()

    @field_validator("quantity")
    @classmethod
    def quantity_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("Quantity must be positive")
        return v

    @field_validator("price")
    @classmethod
    def price_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Price must be positive")
        return v


class TradeResponse(BaseModel):
    id: int
    symbol: str
    trade_type: TradeType
    quantity: int
    price: float
    total_value: float
    created_at: datetime
    balance_after: float

    model_config = {"from_attributes": True}


# ── Portfolio ─────────────────────────────────────────────────────────────────

class HoldingResponse(BaseModel):
    symbol: str
    quantity: int
    avg_buy_price: float
    current_price: Optional[float] = None
    current_value: Optional[float] = None
    unrealized_pnl: Optional[float] = None
    unrealized_pnl_pct: Optional[float] = None

    model_config = {"from_attributes": True}


class PortfolioResponse(BaseModel):
    username: str
    cash_balance: float
    holdings: list[HoldingResponse]
    total_invested: float
    total_current_value: float
    total_unrealized_pnl: float
    total_unrealized_pnl_pct: float
    portfolio_value: float


class TransactionResponse(BaseModel):
    id: int
    symbol: str
    trade_type: TradeType
    quantity: int
    price: float
    total_value: float
    created_at: datetime

    model_config = {"from_attributes": True}
