"""Resolve staged deployment records for a re-staged snapshot without creating duplicates.

For every pending deployment record:
  - same network + normalized identifier already registered, same issuer product -> link_existing
  - same network + normalized identifier registered under a DIFFERENT product      -> HELD (manual review)
  - not registered yet                                                             -> create_new
  - a second record for the same new network + identifier inside this run          -> HELD
Held records are never touched. Resumable: only records still needing review are read.

From backend/, env loaded, API running:
  PYTHONPATH=. python scripts/approve_deployments_incremental.py <snapshot dir>            # preview
  APPLY=1 PYTHONPATH=. python scripts/approve_deployments_incremental.py <snapshot dir>    # apply
"""
import json
import os
import sys
import urllib.request
from collections import Counter
from pathlib import Path

from app.providers.coingecko_pilot import RegistryClient, load_snapshot
from app.providers.coingecko_review import build_decision_payload

BASE = os.environ.get("RWA_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
APPLY = os.environ.get("APPLY") == "1"


def get(path):
    with urllib.request.urlopen(BASE + path) as resp:
        return json.loads(resp.read())


def norm(family, value):
    return value.lower() if family == "evm" else value


manifest, _, _ = load_snapshot(Path(sys.argv[1]).expanduser())
api = RegistryClient()
families = {n["id"]: n["family"] for n in get("/api/v1/registry/networks")}
existing = {}
for d in get("/api/v1/registry/deployments"):
    existing[(d["network_id"], d["normalized_identifier"])] = d
print("existing deployments:", len(existing))

pending = []
for batch_id in manifest.get("staged_batch_ids", []):
    for r in api.review_queue(batch_id=batch_id, limit=500):
        if r.get("entity_type") == "deployment" and r.get("status") == "needs_review":
            pending.append(r)
print("pending deployment records:", len(pending))

plan, held, seen_new = [], [], {}
for r in pending:
    c = (r.get("payload") or {}).get("canonical_payload") or {}
    meta = (r.get("payload") or {}).get("source_metadata") or {}
    key = (c.get("network_id"), norm(families.get(c.get("network_id"), ""), c.get("native_identifier", "")))
    source = f"CoinGecko {meta.get('endpoint', 'RWA detail')} (source_sha256:{meta.get('source_sha256')}) retrieved {meta.get('retrieved_at')}"
    hit = existing.get(key)
    if hit:
        if hit["issuer_product_id"] == c.get("issuer_product_id"):
            plan.append(({"record_id": r["id"], "action": "link_existing", "reviewer": "angelnath",
                          "target_entity_id": hit["id"],
                          "evidence_ref": f"Exact network + normalized identifier match to existing deployment {hit['id']}; same issuer product. {source}"}, "link"))
        else:
            held.append((r["external_id"], "identifier registered under a different product", hit["id"]))
    elif key in seen_new:
        held.append((r["external_id"], "duplicate of another new record in this run", seen_new[key]))
    else:
        seen_new[key] = r["external_id"]
        plan.append(({"record_id": r["id"], "action": "create_new", "reviewer": "angelnath", "evidence_ref": source}, "create"))

print("plan:", dict(Counter(kind for _, kind in plan)), "| held:", len(held))
for item in held[:30]:
    print("  HELD:", item)
if not APPLY:
    print("preview only, nothing applied")
    raise SystemExit
done, failed = 0, []
for i, (decision, kind) in enumerate(plan, 1):
    try:
        api.decide_record(decision["record_id"], build_decision_payload(decision))
        done += 1
    except Exception as exc:  # reported, not fatal
        failed.append((decision["record_id"], kind, str(exc)[:160]))
    if i % 500 == 0:
        print(f"  {i}/{len(plan)} processed, {len(failed)} failed")
print("applied", done, "| failed", len(failed))
for item in failed[:20]:
    print("  FAILED:", item)
