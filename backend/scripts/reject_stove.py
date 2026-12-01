"""Reject the staged Stove Finance issuer record. It is a protocol, not an issuer.

From backend/, env loaded, API running:
  BATCH=<id> PYTHONPATH=. python scripts/reject_stove.py           # preview
  BATCH=<id> APPLY=1 PYTHONPATH=. python scripts/reject_stove.py   # apply
"""
import os
import sys

from app.providers.coingecko_pilot import RegistryClient
from app.providers.coingecko_review import apply_decisions

NOTE = ("Stove Finance looks like an open protocol, not an issuer. Classified as a protocol "
        "until better information; its tokens stay out of the registry.")

batch = os.environ.get("BATCH")
if not batch:
    sys.exit("Set BATCH to the staged batch id.")
api = RegistryClient()
decisions = []
for r in api.review_queue(batch_id=batch, limit=500):
    if (r.get("entity_type") == "issuer" and r.get("status") == "needs_review"
            and str(r.get("external_id", "")).startswith("stove")):
        decisions.append({"record_id": r["id"], "action": "reject", "reviewer": "angelnath", "note": NOTE})
print("will reject:", len(decisions))
if os.environ.get("APPLY") == "1":
    apply_decisions(api, decisions)
    print("rejected", len(decisions))
else:
    print("preview only, nothing applied")
