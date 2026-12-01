"""Rank the issuers still pending approval by how many CoinGecko tokens they block.

From backend/, env loaded, API running:
  PYTHONPATH=. python scripts/rank_pending_issuers.py <snapshot dir> <batch id>
"""
import json
import sys
from collections import Counter
from pathlib import Path

from app.providers.coingecko_pilot import RegistryClient

snapshot = Path(sys.argv[1]).expanduser()
batch = sys.argv[2]
pending = {}
for r in RegistryClient().review_queue(batch_id=batch, limit=500):
    if r.get("entity_type") == "issuer" and r.get("status") == "needs_review":
        pending[r["external_id"]] = (r.get("payload") or {}).get("canonical_payload", {}).get("display_name")
tokens = Counter()
names = {}
for path in sorted((snapshot / "details").glob("*.json")):
    detail = json.loads(path.read_text())
    for token in detail.get("tokens") or []:
        issuer = token.get("issuer_details") or {}
        if issuer.get("id") in pending:
            tokens[issuer["id"]] += 1
            names[issuer["id"]] = issuer.get("name")
total = sum(tokens.values())
print(f"{len(pending)} pending issuers block {total} tokens")
cum = 0
for issuer_id, count in tokens.most_common():
    cum += count
    print(f"{count:5d}  cum {cum:5d}  {issuer_id:35s} {names.get(issuer_id)}")
for issuer_id in pending:
    if issuer_id not in tokens:
        print(f"    0  {issuer_id:35s} {pending[issuer_id]} (no tokens)")
