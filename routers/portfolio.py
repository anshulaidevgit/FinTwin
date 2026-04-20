from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from database import get_db
from models import User, Holding, Transaction
from schemas import PortfolioResponse, HoldingResponse, TransactionResponse
from dependencies import get_current_user

router = APIRouter(prefix="/portfolio", tags=["Portfolio"])


@router.get("", response_model=PortfolioResponse)
def get_portfolio(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns holdings with P&L calculated against avg_buy_price.
    Pass ?current_price=<symbol>:<price>,<symbol>:<price> to get live P&L.
    (Since this is paper trading, prices are supplied by the caller.)
    """
    holdings = db.query(Holding).filter(Holding.user_id == current_user.id).all()

    total_invested = 0.0
    total_current_value = 0.0
    holding_responses = []

    for h in holdings:
        cost_basis = h.avg_buy_price * h.quantity
        total_invested += cost_basis

        hr = HoldingResponse(
            symbol=h.symbol,
            quantity=h.quantity,
            avg_buy_price=h.avg_buy_price,
        )
        holding_responses.append(hr)

    total_unrealized_pnl = total_current_value - total_invested
    total_unrealized_pnl_pct = (
        (total_unrealized_pnl / total_invested * 100) if total_invested > 0 else 0.0
    )

    return PortfolioResponse(
        username=current_user.username,
        cash_balance=current_user.balance,
        holdings=holding_responses,
        total_invested=total_invested,
        total_current_value=total_current_value,
        total_unrealized_pnl=total_unrealized_pnl,
        total_unrealized_pnl_pct=total_unrealized_pnl_pct,
        portfolio_value=current_user.balance + total_current_value,
    )


@router.get("/pnl", response_model=PortfolioResponse)
def get_portfolio_with_pnl(
    prices: Optional[str] = Query(
        None,
        description="Comma-separated symbol:price pairs, e.g. RELIANCE:2500.5,TCS:3800.0",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Same as GET /portfolio but accepts current market prices to compute live P&L.
    Example: /portfolio/pnl?prices=RELIANCE:2500,TCS:3800
    """
    price_map: dict[str, float] = {}
    if prices:
        for pair in prices.split(","):
            parts = pair.strip().split(":")
            if len(parts) == 2:
                price_map[parts[0].upper()] = float(parts[1])

    holdings = db.query(Holding).filter(Holding.user_id == current_user.id).all()

    total_invested = 0.0
    total_current_value = 0.0
    holding_responses = []

    for h in holdings:
        cost_basis = h.avg_buy_price * h.quantity
        total_invested += cost_basis

        current_price = price_map.get(h.symbol)
        current_value = (current_price * h.quantity) if current_price else None
        if current_value is not None:
            total_current_value += current_value

        unrealized_pnl = (current_value - cost_basis) if current_value is not None else None
        unrealized_pnl_pct = (
            (unrealized_pnl / cost_basis * 100) if (unrealized_pnl is not None and cost_basis > 0) else None
        )

        holding_responses.append(HoldingResponse(
            symbol=h.symbol,
            quantity=h.quantity,
            avg_buy_price=h.avg_buy_price,
            current_price=current_price,
            current_value=current_value,
            unrealized_pnl=unrealized_pnl,
            unrealized_pnl_pct=unrealized_pnl_pct,
        ))

    total_unrealized_pnl = total_current_value - total_invested
    total_unrealized_pnl_pct = (
        (total_unrealized_pnl / total_invested * 100) if total_invested > 0 else 0.0
    )

    return PortfolioResponse(
        username=current_user.username,
        cash_balance=current_user.balance,
        holdings=holding_responses,
        total_invested=total_invested,
        total_current_value=total_current_value,
        total_unrealized_pnl=total_unrealized_pnl,
        total_unrealized_pnl_pct=total_unrealized_pnl_pct,
        portfolio_value=current_user.balance + total_current_value,
    )


@router.get("/transactions", response_model=list[TransactionResponse])
def get_transactions(
    symbol: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Transaction).filter(Transaction.user_id == current_user.id)
    if symbol:
        query = query.filter(Transaction.symbol == symbol.upper())
    txns = query.order_by(Transaction.created_at.desc()).limit(limit).all()
    return txns
