"""Approve staged products that have no candidates; print the ones that do, untouched.

From backend/, env loaded, API running:
  BATCH=<id> PYTHONPATH=. python scripts/approve_new_products.py            # preview
  BATCH=<id> APPLY=1 PYTHONPATH=. python scripts/approve_new_products.py    # apply
"""
import json
import os
import sys

from app.providers.coingecko_pilot import RegistryClient
from app.providers.coingecko_review import apply_decisions

batch = os.environ.get("BATCH")
if not batch:
    sys.exit("Set BATCH to the staged batch id.")
api = RegistryClient()
decisions = []
held = []
for r in api.review_queue(batch_id=batch, limit=500):
    if r.get("entity_type") != "issuer_product" or r.get("status") != "needs_review":
        continue
    if r.get("candidates"):
        held.append(r)
        continue
    meta = (r.get("payload") or {}).get("source_metadata") or {}
    decisions.append({
        "record_id": r["id"],
        "action": "create_new",
        "reviewer": "angelnath",
        "evidence_ref": f"CoinGecko {meta.get('endpoint', 'RWA detail')} (source_sha256:{meta.get('source_sha256')}) retrieved {meta.get('retrieved_at')}; issuer legal name evidence is recorded on the approved issuer record",
    })
print("to create_new:", len(decisions), "| held for manual review:", len(held))
for r in held:
    c = (r.get("payload") or {}).get("canonical_payload") or {}
    print("HELD:", r["external_id"], c.get("display_name"), c.get("symbol"))
    print(json.dumps(r.get("candidates"), indent=1))
if os.environ.get("APPLY") == "1":
    apply_decisions(api, decisions)
    print("applied", len(decisions))
else:
    print("preview only, nothing applied")
