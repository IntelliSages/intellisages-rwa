"""Approve only the staged underlyings of one snapshot batch. Issuers are left untouched.

Usage (from backend/, env loaded, API running):
  BATCH=<batch id> PYTHONPATH=. python scripts/approve_new_underlyings.py            # preview
  BATCH=<batch id> APPLY=1 PYTHONPATH=. python scripts/approve_new_underlyings.py    # apply
"""
import os
import sys

from app.providers.coingecko_pilot import RegistryClient
from app.providers.coingecko_review import apply_decisions, build_underlying_bootstrap_decisions

batch = os.environ.get("BATCH")
if not batch:
    sys.exit("Set BATCH to the staged batch id.")
api = RegistryClient()
records = api.review_queue(batch_id=batch, limit=500)
kinds = {}
for r in records:
    kinds[r.get("entity_type")] = kinds.get(r.get("entity_type"), 0) + 1
decisions, deferred = build_underlying_bootstrap_decisions(records, "angelnath")
print("queue by entity type:", kinds)
print("underlying decisions:", len(decisions), "| issuers left pending:", deferred)
for r in records:
    if r.get("entity_type") == "underlying":
        p = r.get("payload") or {}
        print("  underlying:", p.get("name") or p.get("display_name"), "|", p.get("symbol"), "|", r.get("candidates") and "HAS CANDIDATES" or "no candidates")
if os.environ.get("APPLY") == "1":
    apply_decisions(api, decisions)
    print("applied", len(decisions))
else:
    print("preview only, nothing applied")
