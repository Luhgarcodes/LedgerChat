from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.dependencies.auth import get_current_customer
from api.schemas import CustomerOut, TokenResponse
from database.models import AuditLog, Customer
from database.session import get_db
from security.authentication import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """Log in with email (as `username`) and password."""
    customer = db.scalar(select(Customer).where(Customer.email == form.username.lower()))
    ip = request.client.host if request.client else None

    valid = verify_password(form.password, customer.password_hash if customer else None)
    if not (valid and customer and customer.status == "active"):
        db.add(
            AuditLog(
                actor_id=customer.id if customer else None,
                action="auth.login_failed",
                details={"reason": "invalid_credentials"},
                ip_address=ip,
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    db.add(
        AuditLog(
            actor_id=customer.id,
            entity_type="customer",
            entity_id=customer.id,
            action="auth.login",
            ip_address=ip,
        )
    )
    db.commit()
    return TokenResponse(access_token=create_access_token(str(customer.id)))


@router.get("/me", response_model=CustomerOut)
def me(customer: Customer = Depends(get_current_customer)):
    return customer
