import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from database.models import Customer
from database.session import get_db
from security.authentication import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid or expired credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_customer(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> Customer:
    subject = decode_access_token(token)
    if subject is None:
        raise _UNAUTHORIZED
    try:
        customer_id = uuid.UUID(subject)
    except ValueError:
        raise _UNAUTHORIZED

    customer = db.get(Customer, customer_id)
    if customer is None or customer.status != "active":
        raise _UNAUTHORIZED
    return customer
