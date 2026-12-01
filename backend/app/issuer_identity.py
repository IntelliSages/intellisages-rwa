"""Evidence-gated naming of an issuer.

An issuer can be recorded with an unknown legal name. When a document later names the legal
entity, an administrator records it here with the evidence. The issuer keeps its id, so its
products, deployments, classifications and provider aliases are untouched, and every change is
kept as an append-only event with the previous name and status.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.auth import require_import_admin
from app.database import get_db
from app.schemas import StrictModel

router = APIRouter(prefix="/api/v1/registry/issuers", tags=["issuer identity"])


class LegalNameCreate(StrictModel):
    legal_name: str = Field(min_length=1, max_length=240)
    evidence_ref: str = Field(min_length=10, max_length=500)
    reviewed_by: str = Field(min_length=1, max_length=160)


class IssuerIdentityRead(BaseModel):
    id: str
    canonical_key: str
    legal_name: str | None
    legal_name_status: str
    provider_label: str | None


class IdentityEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    issuer_id: str
    previous_legal_name: str | None
    previous_status: str
    legal_name: str
    evidence_ref: str
    reviewed_by: str
    created_at: datetime


def _issuer(db: Session, issuer_id: str) -> models.Issuer:
    issuer = db.get(models.Issuer, issuer_id)
    if issuer is None:
        raise HTTPException(status_code=404, detail="Issuer not found.")
    return issuer


@router.post("/{issuer_id}/legal-name", response_model=IssuerIdentityRead,
             dependencies=[Depends(require_import_admin)])
def record_legal_name(issuer_id: str, payload: LegalNameCreate, db: Session = Depends(get_db)):
    issuer = _issuer(db, issuer_id)
    if issuer.legal_name_status == "evidenced" and issuer.legal_name == payload.legal_name:
        raise HTTPException(status_code=409, detail="Issuer already has this legal name.")
    db.add(models.IssuerIdentityEvent(
        issuer_id=issuer.id, previous_legal_name=issuer.legal_name,
        previous_status=issuer.legal_name_status, legal_name=payload.legal_name,
        evidence_ref=payload.evidence_ref, reviewed_by=payload.reviewed_by))
    issuer.legal_name = payload.legal_name
    issuer.legal_name_status = "evidenced"
    db.commit()
    db.refresh(issuer)
    return issuer


@router.get("/{issuer_id}/identity-events", response_model=list[IdentityEventRead])
def list_identity_events(issuer_id: str, db: Session = Depends(get_db)):
    _issuer(db, issuer_id)
    return db.scalars(select(models.IssuerIdentityEvent).where(
        models.IssuerIdentityEvent.issuer_id == issuer_id).order_by(
        models.IssuerIdentityEvent.created_at, models.IssuerIdentityEvent.id)).all()
