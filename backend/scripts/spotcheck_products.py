"""Read-only spot check of a staged products batch before bulk approval.

From backend/, env loaded, API running:
  PYTHONPATH=. python scripts/spotcheck_products.py <batch id>
"""
import random
import sys
from collections import Counter

from app.providers.coingecko_pilot import RegistryClient

batch = sys.argv[1]
records = RegistryClient().review_queue(batch_id=batch, limit=500)
print("records:", len(records), "| statuses:", dict(Counter(r.get("status") for r in records)))
print("with candidates:", sum(1 for r in records if r.get("candidates")))


def parts(r):
    p = r.get("payload") or {}
    c = p.get("canonical_payload") or {}
    m = p.get("source_metadata") or {}
    return c, m


by_issuer = Counter()
rows = []
for r in records:
    c, m = parts(r)
    by_issuer[m.get("issuer_name")] += 1
    rows.append((m.get("issuer_name"), c.get("symbol") or "", c.get("display_name") or "", m.get("underlying_rwa_id"), c.get("instrument_form"), len(r.get("candidates") or [])))
print("by issuer:", dict(by_issuer))
print("instrument forms:", dict(Counter(x[4] for x in rows)))
suffix = {"Coinbase": "C", "BTech Holdings Limited": "B"}
print("\nsymbols not ending in the issuer's usual suffix (C for Coinbase, B for BTech):")
odd = [x for x in rows if x[0] in suffix and not x[1].upper().endswith(suffix[x[0]])]
print(len(odd), "of", len(rows))
for x in odd[:25]:
    print("  ", x)
random.seed(1)
print("\nrandom sample of 20:")
for x in random.sample(rows, min(20, len(rows))):
    print("  ", x)
