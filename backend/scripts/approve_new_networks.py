"""Approve the staged networks of one batch with the repo's network bootstrap rules.

From backend/, env loaded, API running:
  BATCH=<id> PYTHONPATH=. python scripts/approve_new_networks.py            # preview
  BATCH=<id> APPLY=1 PYTHONPATH=. python scripts/approve_new_networks.py    # apply
"""
import os
import sys

from app.providers.coingecko_pilot import RegistryClient
from app.providers.coingecko_review import apply_decisions, build_network_bootstrap_decisions

batch = os.environ.get("BATCH")
if not batch:
    sys.exit("Set BATCH to the staged batch id.")
api = RegistryClient()
records = api.review_queue(batch_id=batch, limit=500)
decisions = build_network_bootstrap_decisions(records, "angelnath")
for r in records:
    p = (r.get("payload") or {}).get("canonical_payload") or {}
    print("network:", p.get("display_name"), p.get("namespace"), "| candidates:", len(r.get("candidates") or []))
print("decisions:", len(decisions), "of", len(records), "records")
if os.environ.get("APPLY") == "1":
    apply_decisions(api, decisions)
    print("applied", len(decisions))
else:
    print("preview only, nothing applied")
