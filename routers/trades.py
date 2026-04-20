from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import User, Holding, Transaction, TradeType
from schemas import TradeRequest, TradeResponse
from dependencies import get_current_user

router = APIRouter(prefix="/trades", tags=["Trades"])


def _get_or_create_holding(db: Session, user_id: int, symbol: str) -> Holding:
    holding = db.query(Holding).filter(
        Holding.user_id == user_id,
        Holding.symbol == symbol,
    ).first()
    if not holding:
        holding = Holding(user_id=user_id, symbol=symbol, quantity=0, avg_buy_price=0.0)
        db.add(holding)
    return holding


@router.post("/buy", response_model=TradeResponse, status_code=status.HTTP_201_CREATED)
def buy(payload: TradeRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    total_cost = payload.price * payload.quantity

    if current_user.balance < total_cost:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient balance. Required: {total_cost:.2f}, Available: {current_user.balance:.2f}",
        )

    # Deduct balance
    current_user.balance -= total_cost

    # Update holding (weighted average cost)
    holding = _get_or_create_holding(db, current_user.id, payload.symbol)
    if holding.quantity == 0:
        holding.avg_buy_price = payload.price
    else:
        total_qty = holding.quantity + payload.quantity
        holding.avg_buy_price = (
            (holding.avg_buy_price * holding.quantity) + (payload.price * payload.quantity)
        ) / total_qty
    holding.quantity += payload.quantity

    # Record transaction
    txn = Transaction(
        user_id=current_user.id,
        symbol=payload.symbol,
        trade_type=TradeType.BUY,
        quantity=payload.quantity,
        price=payload.price,
        total_value=total_cost,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)

    return TradeResponse(
        id=txn.id,
        symbol=txn.symbol,
        trade_type=txn.trade_type,
        quantity=txn.quantity,
        price=txn.price,
        total_value=txn.total_value,
        created_at=txn.created_at,
        balance_after=current_user.balance,
    )


@router.post("/sell", response_model=TradeResponse, status_code=status.HTTP_201_CREATED)
def sell(payload: TradeRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    holding = db.query(Holding).filter(
        Holding.user_id == current_user.id,
        Holding.symbol == payload.symbol,
    ).first()

    if not holding or holding.quantity < payload.quantity:
        available = holding.quantity if holding else 0
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient holdings. Trying to sell {payload.quantity}, but only {available} available.",
        )

    total_proceeds = payload.price * payload.quantity

    # Credit balance
    current_user.balance += total_proceeds

    # Update holding
    holding.quantity -= payload.quantity
    if holding.quantity == 0:
        db.delete(holding)

    # Record transaction
    txn = Transaction(
        user_id=current_user.id,
        symbol=payload.symbol,
        trade_type=TradeType.SELL,
        quantity=payload.quantity,
        price=payload.price,
        total_value=total_proceeds,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)

    return TradeResponse(
        id=txn.id,
        symbol=txn.symbol,
        trade_type=txn.trade_type,
        quantity=txn.quantity,
        price=txn.price,
        total_value=txn.total_value,
        created_at=txn.created_at,
        balance_after=current_user.balance,
    )


@router.get("/history", response_model=list[TradeResponse])
def trade_history(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    txns = (
        db.query(Transaction)
        .filter(Transaction.user_id == current_user.id)
        .order_by(Transaction.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        TradeResponse(
            id=t.id,
            symbol=t.symbol,
            trade_type=t.trade_type,
            quantity=t.quantity,
            price=t.price,
            total_value=t.total_value,
            created_at=t.created_at,
            balance_after=0.0,  # not tracked per-txn; use /auth/me for current balance
        )
        for t in txns
    ]
