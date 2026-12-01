"""Record an evidenced legal name for an issuer currently stored as unknown.

Add one entry to NAMED per issuer once a document names the legal entity. The key is the issuer
canonical_key (for example "coingecko:issuer:prestocks-ecosystem"). The issuer keeps its id, so its
products, deployments, classifications and aliases are untouched, and the change is kept as an
append-only identity event with the evidence. An entry whose issuer already has that name is skipped.

From backend/, env loaded, API running:
  PYTHONPATH=. python scripts/name_unknown_issuer.py            # preview
  APPLY=1 PYTHONPATH=. python scripts/name_unknown_issuer.py    # apply
"""
import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("RWA_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

# canonical_key -> (legal_name, evidence_ref). Evidence is a source URL plus what it says, max 500 characters.
NAMED = {
    # "coingecko:issuer:example-ecosystem": (
    #     "Example Issuer Ltd",
    #     "https://example.com/terms (retrieved 2026-12-01): 'Tokens are issued by Example Issuer Ltd, company no. 123.'"),
}


def call(method, path, body=None):
    headers = {"Content-Type": "application/json"}
    token = os.environ.get("REGISTRY_ADMIN_TOKEN")
    if token:
        headers["X-Registry-Admin-Token"] = token
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


issuers = {i["canonical_key"]: i for i in call("GET", "/api/v1/registry/issuers")}
plan = []
for key, (legal_name, evidence) in NAMED.items():
    issuer = issuers.get(key)
    if issuer is None:
        print(f"{key}: NOT FOUND")
        continue
    if issuer["legal_name_status"] == "evidenced" and issuer["legal_name"] == legal_name:
        print(f"{key}: already named {legal_name!r}, skipped")
        continue
    print(f"{key}: {issuer['legal_name_status']} -> {legal_name!r}")
    plan.append((issuer["id"], legal_name, evidence))
print("to name:", len(plan))
if os.environ.get("APPLY") == "1":
    for issuer_id, legal_name, evidence in plan:
        try:
            call("POST", f"/api/v1/registry/issuers/{issuer_id}/legal-name",
                 {"legal_name": legal_name, "evidence_ref": evidence[:500], "reviewed_by": "angelnath"})
        except urllib.error.HTTPError as exc:
            print("FAILED", issuer_id, exc.code, exc.read().decode()[:200])
    print("applied", len(plan))
else:
    print("preview only, nothing applied")
