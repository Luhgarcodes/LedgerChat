from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.dependencies.auth import get_current_customer
from api.schemas import AccountOut, TransactionOut
from database.models import Account, Customer, Transaction
from database.session import get_db

router = APIRouter(prefix="/accounts", tags=["accounts"])


def _get_own_account(db: Session, customer: Customer, account_number: str) -> Account:
    """Fetch an account owned by `customer`. Others' accounts look like 404 (no existence leak)."""
    account = db.scalar(
        select(Account).where(
            Account.account_number == account_number,
            Account.customer_id == customer.id,
        )
    )
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@router.get("", response_model=list[AccountOut])
def list_accounts(
    customer: Customer = Depends(get_current_customer), db: Session = Depends(get_db)
):
    return db.scalars(
        select(Account)
        .where(Account.customer_id == customer.id)
        .order_by(Account.account_number)
    ).all()


@router.get("/{account_number}", response_model=AccountOut)
def get_account(
    account_number: str,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    return _get_own_account(db, customer, account_number)


@router.get("/{account_number}/transactions", response_model=list[TransactionOut])
def get_transactions(
    account_number: str,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    account = _get_own_account(db, customer, account_number)
    return db.scalars(
        select(Transaction)
        .where(Transaction.account_id == account.id)
        .order_by(Transaction.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
