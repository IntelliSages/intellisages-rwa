"""Correct the classification evidence text of products whose issuer legal name is unknown.

classify_unclassified.py wrote "Issuer and underlying approved with evidence." on these products,
which overstates what is known about an issuer recorded as unknown. There is no update endpoint, so
this edits only that sentence in evidence_ref, directly in the database, for classifications that
still carry the old sentence. Nothing else changes.

From backend/, env loaded:
  PYTHONPATH=. python scripts/correct_unknown_issuer_evidence.py           # preview
  APPLY=1 PYTHONPATH=. python scripts/correct_unknown_issuer_evidence.py   # apply
"""
import os

from sqlalchemy import select

from app import models
from app.database import SessionLocal

OLD = "Issuer and underlying approved with evidence."
NEW = "Underlying approved with evidence. Issuer legal name unknown: no document names the entity."

with SessionLocal() as db:
    rows = db.execute(
        select(models.ProductClassification)
        .join(models.IssuerProduct, models.IssuerProduct.id == models.ProductClassification.entity_id)
        .join(models.Issuer, models.Issuer.id == models.IssuerProduct.issuer_id)
        .where(models.ProductClassification.entity_type == "issuer_product",
               models.Issuer.legal_name_status == "unknown",
               models.ProductClassification.evidence_ref.contains(OLD))
    ).scalars().all()
    print("classifications to correct:", len(rows))
    if os.environ.get("APPLY") == "1":
        for row in rows:
            row.evidence_ref = row.evidence_ref.replace(OLD, NEW, 1)
        db.commit()
        print("corrected", len(rows))
    else:
        print("preview only, nothing applied")
