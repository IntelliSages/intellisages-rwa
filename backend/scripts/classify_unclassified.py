"""Give unclassified issuer products the same rwa classification already used in the registry.

The source and provider_global_included values are copied from the earliest existing product
classification. The listing date inside the evidence text and effective_from are set to the new
snapshot date (SNAPSHOT_DATE, default today), so the evidence does not claim an older listing date.
Underlyings are not classified here.
From backend/, env loaded, API running:
  PYTHONPATH=. python scripts/classify_unclassified.py            # preview
  APPLY=1 PYTHONPATH=. python scripts/classify_unclassified.py    # apply
"""
import json
import os
import re
import urllib.request
from datetime import date

BASE = os.environ.get("RWA_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
SNAPSHOT_DATE = os.environ.get("SNAPSHOT_DATE", date.today().isoformat())


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    token = os.environ.get("REGISTRY_ADMIN_TOKEN")
    if token:
        headers["X-Registry-Admin-Token"] = token
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


classifications = call("GET", "/api/v1/registry/classifications", None)
products = call("GET", "/api/v1/registry/products", None)
issuers = {i["id"]: i for i in call("GET", "/api/v1/registry/issuers", None)}
existing = [c for c in classifications if c["entity_type"] == "issuer_product"]
rwa = sorted((c for c in existing if c["classification"] == "rwa"), key=lambda c: c["effective_from"])
classified = {c["entity_id"] for c in existing}
todo = [p for p in products if p["id"] not in classified]
print(f"issuer_product: {len(products)} total, {len(classified)} classified, {len(todo)} unclassified")
if not todo:
    raise SystemExit
if not rwa:
    raise SystemExit("No existing rwa product classification to use as a template.")
t = rwa[0]
evidence, n = re.subn(r"\d{4}-\d{2}-\d{2}", SNAPSHOT_DATE, t["evidence_ref"], count=1)
if n != 1:
    raise SystemExit("Template evidence has no date to update: " + t["evidence_ref"])


def body_for(product):
    text = evidence
    if product.get("instrument_form") == "tokenized_commodity":
        text = text.replace("Tokenized security", "Tokenized commodity", 1)
    if issuers.get(product["issuer_id"], {}).get("legal_name_status") == "unknown":
        text = text.replace("Issuer and underlying approved with evidence.",
                            "Underlying approved with evidence. Issuer legal name unknown: no document names the entity.", 1)
    return {
        "classification": "rwa", "effective_from": SNAPSHOT_DATE, "source": t["source"],
        "evidence_ref": text, "provider_global_included": t.get("provider_global_included"),
    }


variants = {}
for p in todo:
    variants.setdefault(json.dumps(body_for(p), sort_keys=True), []).append(p)
for text, items in variants.items():
    print(f"will apply to {len(items)} products:", text)
if os.environ.get("APPLY") == "1":
    for text, items in variants.items():
        for p in items:
            call("POST", "/api/v1/registry/classifications", {"entity_type": "issuer_product", "entity_id": p["id"], **json.loads(text)})
    print("applied", len(todo))
else:
    print("preview only, nothing applied")
