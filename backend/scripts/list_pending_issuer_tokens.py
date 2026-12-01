"""List the actual tokens behind each still-pending issuer, so legal-entity evidence can be matched to real tokens.

Read-only. From backend/, env loaded, API running:
  PYTHONPATH=. python scripts/list_pending_issuer_tokens.py <snapshot dir> <batch id>
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

from app.providers.coingecko_pilot import RegistryClient

snapshot = Path(sys.argv[1]).expanduser()
pending = {
    r["external_id"]: (r.get("payload") or {}).get("canonical_payload", {}).get("display_name")
    for r in RegistryClient().review_queue(batch_id=sys.argv[2], limit=500)
    if r.get("entity_type") == "issuer" and r.get("status") == "needs_review"
}
pending.pop("stove-ecosystem", None)
rows = defaultdict(list)
for path in sorted((snapshot / "details").glob("*.json")):
    detail = json.loads(path.read_text())
    for token in detail.get("tokens") or []:
        issuer = token.get("issuer_details") or {}
        if issuer.get("id") in pending:
            chains = ",".join(sorted((token.get("platforms") or {}).keys())) or "none"
            rows[issuer["id"]].append(f"    {token.get('symbol')!s:12} {token.get('name')!s:60} {token.get('id')!s:50} [{chains}]")
for issuer_id, label in pending.items():
    print(f"{issuer_id} | {label} | {len(rows[issuer_id])} tokens")
    print("\n".join(rows[issuer_id]) or "    (none)")
