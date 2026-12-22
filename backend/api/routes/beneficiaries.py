import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from api.dependencies.auth import get_current_customer
from api.schemas import BeneficiaryCreate, BeneficiaryOut
from database.models import Customer
from database.session import get_db
from services import beneficiaries as service
from services.errors import ServiceError

router = APIRouter(prefix="/beneficiaries", tags=["beneficiaries"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("", response_model=list[BeneficiaryOut])
def list_beneficiaries(
    customer: Customer = Depends(get_current_customer), db: Session = Depends(get_db)
):
    return service.list_beneficiaries(db, customer)


@router.post("", response_model=BeneficiaryOut, status_code=status.HTTP_201_CREATED)
def add_beneficiary(
    body: BeneficiaryCreate,
    request: Request,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    try:
        return service.add_beneficiary(
            db, customer, **body.model_dump(), ip_address=_client_ip(request)
        )
    except ServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.delete("/{beneficiary_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_beneficiary(
    beneficiary_id: uuid.UUID,
    request: Request,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    try:
        service.delete_beneficiary(
            db, customer, beneficiary_id, ip_address=_client_ip(request)
        )
    except ServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
