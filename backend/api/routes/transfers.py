from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from api.dependencies.auth import get_current_customer
from api.schemas import TransferOut, TransferRequest
from database.models import Customer
from database.session import get_db
from services.audit import record_audit
from services.errors import ServiceError
from services.transfers import transfer_funds

router = APIRouter(prefix="/transfers", tags=["transfers"])


@router.post("", response_model=TransferOut, status_code=status.HTTP_201_CREATED)
def create_transfer(
    body: TransferRequest,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(
        default=None,
        min_length=8,
        max_length=64,
        description="Send the same key when retrying to avoid a duplicate transfer.",
    ),
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else None
    try:
        result, created = transfer_funds(
            db,
            customer,
            from_account_number=body.from_account_number,
            to_account_number=body.to_account_number,
            amount=body.amount,
            description=body.description,
            idempotency_key=idempotency_key,
            ip_address=ip,
        )
    except ServiceError as exc:
        db.rollback()  # releases row locks, discards partial changes
        record_audit(
            db,
            actor_id=customer.id,
            action="transfer.rejected",
            details={"reason": exc.code, "amount": str(body.amount)},
            ip_address=ip,
        )
        db.commit()
        raise HTTPException(status_code=exc.status_code, detail=exc.message)

    if not created:
        response.status_code = status.HTTP_200_OK  # idempotent replay
    return result
