"""Verify registered deployments that exactly match an address the issuer itself published.

One run does everything: reads the registry, matches each published address to a deployment by
network + normalized address, checks the deployment's issuer and symbol agree, and (with APPLY=1)
records a verification event carrying the source and a note on how strong that source is.
A published address with no matching deployment, no network in the registry, a different issuer,
or a different symbol is reported and never verified. Already verified deployments are skipped.
Nothing is created or changed except verification events.

From backend/, env loaded, API running:
  PYTHONPATH=. python scripts/verify_published_addresses.py            # preview
  APPLY=1 PYTHONPATH=. python scripts/verify_published_addresses.py    # apply

Add rows to PUBLISHED as new official lists arrive: (issuer name fragment, symbol, network
namespace, address, source url, source grade). Retrieved 2026-12-02 unless noted.
"""
import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("RWA_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
RETRIEVED = "2026-12-02"
ETH, POLY, BASE_L2, AVAX = "eip155:1", "eip155:137", "eip155:8453", "eip155:43114"
SOL = "solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp"

DGLD = "https://dgld.ch/audits"
DGLD_G = "issuer site, table of official smart contract addresses, proxy or token mint, undated"
VNX26 = "https://vnx.li/wp-content/uploads/2026/03/VNX_Examination_on_Management_Assertions_VNXAU_31_12_2025_signiert.pdf"
VNX26_G = "issuer-hosted signed auditor report, figures at 31 Dec 2025, lists the contract per network"
VNX24 = "https://vnx.li/wp-content/uploads/2024/01/VNX-COMMODITIES-AG"
VNX24_G = "issuer-hosted auditor report from 2024, older, lists the contract per network"
PAX = "https://www.paxos.com/paxg-whitepaper.pdf"
PAX_G = "issuer whitepaper (2019) and issuer GitHub README, proxy address"

PUBLISHED = [
    ("Paxos", "PAXG", ETH, "0x45804880De22913dAFE09f4980848ECE6EcbAf78", PAX, PAX_G),
    ("Gold Token", "DGLD", ETH, "0xA9299C296d7830A99414d1E5546F5171fA01E9c8", DGLD, DGLD_G),
    ("Gold Token", "DGLD", BASE_L2, "0xe908475f8Beb7A138B0dc6eb5A05cb27068ffB9A", DGLD, DGLD_G),
    ("Gold Token", "DGLD", SOL, "dg1dmo6NZNagkwB6EAfUeaco6CFXFLRhb1KCrsqXTVz", DGLD, DGLD_G),
    ("VNX", "VNXAU", ETH, "0x6d57b2e05f26c26b549231c866bdd39779e4a488", VNX26, VNX26_G),
    ("VNX", "VNXAU", POLY, "0xC8bB8eDa94931cA2F20EF43eA7dBD58E68400400", VNX26, VNX26_G),
    ("VNX", "VNXAU", BASE_L2, "0xAc3FE22294beaED9d1FD752323a6d06D12Ff3098", VNX26, VNX26_G),
    ("VNX", "VNXAU", SOL, "9TPL8droGJ7jThsq4momaoz6uhTcvX2SeMqipoPmNa8R", VNX26, VNX26_G),
]


def norm(address):
    return address.lower() if address.startswith("0x") else address


def call(method, path, body=None):
    headers = {"Content-Type": "application/json"}
    token = os.environ.get("REGISTRY_ADMIN_TOKEN")
    if token:
        headers["X-Registry-Admin-Token"] = token
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def main():
    issuers = {i["id"]: i for i in call("GET", "/api/v1/registry/issuers")}
    products = {p["id"]: p for p in call("GET", "/api/v1/registry/products")}
    namespace_by_id = {n["id"]: n["namespace"] for n in call("GET", "/api/v1/registry/networks")}
    known_namespaces = set(namespace_by_id.values())
    by_key = {}
    for d in call("GET", "/api/v1/registry/deployments"):
        by_key[(namespace_by_id.get(d["network_id"]), norm(d["native_identifier"]))] = d

    plan, report = [], {"already verified": [], "no deployment": [], "no network": [], "mismatch": []}
    for issuer_hint, symbol, namespace, address, source, grade in PUBLISHED:
        label = f"{symbol} {namespace} {address[:10]}"
        if namespace not in known_namespaces:
            report["no network"].append(label)
            continue
        dep = by_key.get((namespace, norm(address)))
        if dep is None:
            report["no deployment"].append(label)
            continue
        product = products.get(dep["issuer_product_id"], {})
        issuer = issuers.get(product.get("issuer_id"), {})
        issuer_name = (issuer.get("legal_name") or "")
        product_symbol = (product.get("symbol") or product.get("native_product_id") or "").lower()
        if issuer_hint.lower() not in issuer_name.lower() or product_symbol != symbol.lower():
            report["mismatch"].append(f"{label}: registry has issuer {issuer_name!r}, symbol {product_symbol!r}")
            continue
        if dep.get("is_verified"):
            report["already verified"].append(label)
            continue
        evidence = (f"Address exactly matches the issuer-published address for {symbol} on {namespace}. "
                    f"Source: {source} (retrieved {RETRIEVED}). Strength: {grade}.")[:500]
        plan.append((dep["id"], label, evidence))

    for label_, items in report.items():
        print(f"{label_}: {len(items)}")
        for item in items:
            print("   ", item)
    print("to verify:", len(plan))
    for _, label, _ in plan:
        print("   ", label)
    if os.environ.get("APPLY") != "1":
        print("preview only, nothing applied")
        return
    done = 0
    for dep_id, label, evidence in plan:
        try:
            call("POST", f"/api/v1/registry/deployments/{dep_id}/verification",
                 {"verified": True, "evidence_ref": evidence, "verified_by": "angelnath"})
            done += 1
        except urllib.error.HTTPError as exc:
            print("FAILED", label, exc.code, exc.read().decode()[:200])
    print("verified", done)


if __name__ == "__main__":
    main()
