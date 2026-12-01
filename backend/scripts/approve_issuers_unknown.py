"""Approve the held issuers as "legal name unknown".

A held issuer has no independent document naming the legal entity behind its tokens. It is created
with legal_name_status "unknown", no legal name, and the provider's listing name kept as a display
label only. The evidence reference says what was checked and why no entity is named. Stove Finance
is a protocol and is never approved here. Any pending issuer not listed in HELD is left untouched.

From backend/, env loaded, API running:
  BATCH=<id> PYTHONPATH=. python scripts/approve_issuers_unknown.py            # preview
  BATCH=<id> APPLY=1 PYTHONPATH=. python scripts/approve_issuers_unknown.py    # apply
"""
import os
import re
import sys

from app.providers.coingecko_pilot import RegistryClient
from app.providers.coingecko_review import apply_decisions

DEFAULT = ("Legal entity not established by an independent document as of 2026-12-01 (see "
           "docs/DATA_LOAD_NOTES_2026-11.md). Provider listing name kept for display only, not as a legal name.")
HELD = {
    "prestocks": "PreStocks Terms of Service (8 Sep 2026): a distributed network, issuing and holding entities may differ per token and are not named.",
    "token-teknoloji": "Token Teknoloji user agreement (token.com.tr): a crypto marketplace acting as intermediary, does not say it issues the four gold and silver tokens.",
    "tessera": "Per-series issuers (SPX, KLSH, OPAI, DTBR Tessera Issuer Inc.) not modelled yet; recorded as unknown until per-series modelling is decided.",
    "republic": "OpenDeal Broker LLC Form CRS (Oct 2026): a broker-dealer that issues nothing, does not name the token issuer. RepublicX LLC unconfirmed.",
    "tether": "Tether Gold Privacy Statement (27 Jan 2025): TG Commodities, S.A. de C.V. operates gold.tether.to, issuer of the tokens not confirmed.",
    "strato": DEFAULT, "matrixdock": DEFAULT, "kinesis": DEFAULT, "streamex": DEFAULT, "midas": DEFAULT,
    "securitize": DEFAULT, "figure": DEFAULT, "unitas": DEFAULT, "gate": DEFAULT, "goldfish": DEFAULT,
    "japaul": DEFAULT, "pleasing": DEFAULT, "comtech": DEFAULT, "openstock": DEFAULT,
}
NEVER = ("stove",)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def match(record):
    payload = (record.get("payload") or {})
    canonical = payload.get("canonical_payload", payload)
    names = [slug(record.get("external_id")), slug(canonical.get("provider_name")), slug(canonical.get("display_name"))]
    if any(n.startswith(k) for n in names if n for k in NEVER):
        return None
    for key in HELD:
        if any(n == key or n.startswith(key + "-") for n in names if n):
            return key
    return None


batch = os.environ.get("BATCH")
if not batch:
    sys.exit("Set BATCH to the staged batch id.")
api = RegistryClient()
decisions, unmatched = [], []
for r in api.review_queue(batch_id=batch, limit=500):
    if r.get("entity_type") != "issuer" or r.get("status") != "needs_review":
        continue
    key = match(r)
    if key is None:
        unmatched.append(r.get("external_id"))
        continue
    cands = len(r.get("candidates") or [])
    print(f"{r['external_id']}: create_new, legal_name_status=unknown | candidates: {cands}")
    if cands:
        print("  SKIPPED: has candidates, review manually")
        continue
    decisions.append({
        "record_id": r["id"], "action": "create_new", "reviewer": "angelnath",
        "evidence_ref": HELD[key][:500],
        "note": "Issuer recorded as unknown: no independent document names the legal entity.",
        "canonical_payload_override": {"legal_name_status": "unknown"},
    })
print("decisions:", len(decisions))
print("left pending (not in HELD or protocol):", ", ".join(map(str, unmatched)) or "none")
if os.environ.get("APPLY") == "1":
    apply_decisions(api, decisions)
    print("applied", len(decisions))
else:
    print("preview only, nothing applied")
