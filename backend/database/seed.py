"""Seed the database with demo data.

Run from `backend/`:  python -m database.seed
Idempotent: does nothing if customers already exist.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from argon2 import PasswordHasher
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.models import Account, AuditLog, Beneficiary, Customer, Transaction
from database.session import SessionLocal

DEMO_PASSWORD = "Password@123"  # demo data only

CUSTOMERS = [
    {"full_name": "Aarav Sharma", "email": "aarav.sharma@example.com", "phone": "+919800000001"},
    {"full_name": "Priya Nair", "email": "priya.nair@example.com", "phone": "+919800000002"},
    {"full_name": "Rohan Mehta", "email": "rohan.mehta@example.com", "phone": "+919800000003"},
]

# customer index -> [(account_number, type, [(type, amount, description, counterparty), ...])]
# Transactions are listed oldest -> newest; balances are derived from them.
ACCOUNTS = {
    0: [
        ("1000000001", "savings", [
            ("credit", "50000.00", "Salary credit", None),
            ("debit", "1200.50", "Electricity bill", None),
            ("debit", "3500.00", "UPI transfer to Priya", "1000000002"),
            ("debit", "799.00", "Online shopping", None),
        ]),
        ("1000000011", "fixed_deposit", [
            ("credit", "100000.00", "FD opening deposit", None),
        ]),
    ],
    1: [
        ("1000000002", "savings", [
            ("credit", "42000.00", "Salary credit", None),
            ("credit", "3500.00", "UPI transfer from Aarav", "1000000001"),
            ("debit", "8000.00", "Rent payment", None),
        ]),
    ],
    2: [
        ("1000000003", "current", [
            ("credit", "250000.00", "Client payment", None),
            ("debit", "45000.00", "Vendor payment", None),
            ("debit", "12000.00", "Office supplies", None),
        ]),
    ],
}

BENEFICIARIES = {
    0: [("Priya Nair", "1000000002", "Demo Bank", "DEMO0000001", "Priya")],
    1: [("Aarav Sharma", "1000000001", "Demo Bank", "DEMO0000001", "Aarav")],
    2: [("Aarav Sharma", "1000000001", "Demo Bank", "DEMO0000001", None)],
}


def seed(session: Session) -> None:
    if session.scalar(select(func.count()).select_from(Customer)):
        print("Customers already exist; skipping seed.")
        return

    password_hash = PasswordHasher().hash(DEMO_PASSWORD)
    customers = [
        Customer(**data, password_hash=password_hash, kyc_status="verified")
        for data in CUSTOMERS
    ]
    session.add_all(customers)
    session.flush()

    ref = 0
    start = datetime.now(timezone.utc) - timedelta(days=30)
    for idx, accounts in ACCOUNTS.items():
        for account_number, account_type, txns in accounts:
            account = Account(
                customer_id=customers[idx].id,
                account_number=account_number,
                account_type=account_type,
                balance=Decimal("0.00"),
            )
            session.add(account)
            session.flush()

            balance = Decimal("0.00")
            for n, (kind, amount, description, counterparty) in enumerate(txns):
                amount_d = Decimal(amount)
                balance += amount_d if kind == "credit" else -amount_d
                ref += 1
                session.add(
                    Transaction(
                        account_id=account.id,
                        transaction_type=kind,
                        amount=amount_d,
                        balance_after=balance,
                        reference=f"TXN{ref:08d}",
                        description=description,
                        counterparty_account_number=counterparty,
                        created_at=start + timedelta(days=n * 5),
                    )
                )
            account.balance = balance

    for idx, items in BENEFICIARIES.items():
        for name, number, bank, ifsc, nickname in items:
            session.add(
                Beneficiary(
                    customer_id=customers[idx].id,
                    name=name,
                    account_number=number,
                    bank_name=bank,
                    ifsc_code=ifsc,
                    nickname=nickname,
                )
            )

    session.add(
        AuditLog(
            actor_type="system",
            action="database.seed",
            details={"customers": len(customers)},
        )
    )
    session.commit()
    print(f"Seeded {len(customers)} customers (demo password: {DEMO_PASSWORD}).")


if __name__ == "__main__":
    with SessionLocal() as session:
        seed(session)
