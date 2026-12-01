"""Approve pending issuers that have independently evidenced legal names.

Only issuers listed in EVIDENCED are touched. Everything else stays pending.
From backend/, env loaded, API running:
  BATCH=<id> PYTHONPATH=. python ~/approve_issuers_evidenced.py            # preview
  BATCH=<id> APPLY=1 PYTHONPATH=. python ~/approve_issuers_evidenced.py    # apply
"""
import os
import sys

from app.providers.coingecko_pilot import RegistryClient
from app.providers.coingecko_review import apply_decisions

ADGM = "https://www.adgm.com/globalassets/market-disclosure/content/prospectus/"
EVIDENCED = {
    "coinbase-ecosystem": {
        "legal_name": "Coinbase Onchain SPV Ltd",
        "evidence_ref": "ADGM prospectus (HOODC, 9 Nov 2026): Coinbase Onchain SPV Ltd, private company limited by shares, ADGM company no. 37941, "
                        "wholly owned subsidiary of Onchain Marketplace Holdings Limited. " + ADGM + "coinbase-onchain-spv-ltd---prospectus-hoodc---09nov2026_11_09_2026_19-08-51.pdf",
    },
    "bstocks-ecosystem": {
        "legal_name": "Btech Holdings Ltd",
        "evidence_ref": "ADGM prospectus (TSLA bStocks, 11 Jun 2026): BTECH HOLDINGS LTD, private company limited by shares, ADGM registration no. 36283, "
                        "100% owned by Binance Holdings (IE) Limited. " + ADGM + "btech-holdings-prospectus----11-june---tsla-bstocks_06_11_2026_16-38-38.pdf",
    },
    "eqx-ecosystem": {
        "legal_name": "EQX SPC Ltd.",
        "evidence_ref": "Issuer's own FAQ https://docs.eqxlabs.io/faq (retrieved 2026-11-27): 'EQX tokens are issued by EQX SPC Ltd.', a British Virgin Islands segregated portfolio company; "
                        "shares held in custody in the name of EQX SPC Ltd. Self-published, no registry number found; independent registry confirmation pending.",
    },
    "vnx-commodities-ag-ecosystem": {
        "legal_name": "VNX Commodities AG",
        "evidence_ref": "Issuer imprint https://vnx.li/imprint (retrieved 2026-11-30): VNX Commodities AG, Liechtenstein company register FL0002.654.2718, Im Schwibboga 7c, 9487 Gamprin-Bendern. "
                        "Issuer assurance report on VNXAU (31 Dec 2025) and LEI record 213800QHISKL8W945P68 agree. Token VNXAU (vnx-gold).",
    },
    "paxos-ecosystem": {
        "legal_name": "Paxos Trust Company, NA",
        "evidence_ref": "PAX Gold terms https://paxos.com/pax-gold-terms-conditions/ (retrieved 2026-11-30): PAXG is the 'gold denominated and backed token managed by Paxos Trust Company, NA', "
                        "issued under OCC approval. Provider label 'Paxos Global' differs from the issuing entity. Token pax-gold only.",
    },
    "mks-pamp-ecosystem": {
        "legal_name": "Gold Token SA",
        "evidence_ref": "DGLD Litepaper v3 (June 2026) https://s3.eu-central-1.amazonaws.com/gtsa.s8/dgld/documents/26.6.5_DGLD-Litepaper-v3-June2026.pdf: Gold Token SA, Swiss company incorporated in Geneva, "
                        "wholly owned by MKS PAMP SA. Issuer's own documents only, no register extract or UID found. Token DGLD.",
    },
    "st0x-ecosystem": {
        "legal_name": "S01 Issuer GmbH",
        "evidence_ref": "ST0x legal notices (issuer imprint rev. 6 Oct 2025, citing EU Base Prospectus pp. 8 and 26): S01 Issuer GmbH, Kurfuerstendamm 15, 10719 Berlin, "
                        "Amtsgericht Berlin (Charlottenburg) HRB 270925, LEI 2549007E71R1GHH0R131. Base Prospectus approved by FMA Liechtenstein 30 Mar 2026. "
                        "Provider tokens are wtStock wrappers (ERC-4626 vaults holding S01's tStock). Wrapper deployer not separately stated.",
    },
}

batch = os.environ.get("BATCH")
if not batch:
    sys.exit("Set BATCH to the staged batch id.")
api = RegistryClient()
decisions = []
for r in api.review_queue(batch_id=batch, limit=500):
    ev = EVIDENCED.get(r.get("external_id"))
    if r.get("entity_type") != "issuer" or r.get("status") != "needs_review" or not ev:
        continue
    cands = len(r.get("candidates") or [])
    print(f"{r['external_id']}: create_new legal_name={ev['legal_name']!r} | candidates: {cands}")
    if cands:
        print("  SKIPPED: has candidates, review manually")
        continue
    decisions.append({
        "record_id": r["id"],
        "action": "create_new",
        "reviewer": "angelnath",
        "evidence_ref": ev["evidence_ref"][:500],
        "canonical_payload_override": {"legal_name": ev["legal_name"]},
    })
print("decisions:", len(decisions))
if os.environ.get("APPLY") == "1":
    apply_decisions(api, decisions)
    print("applied", len(decisions))
else:
    print("preview only, nothing applied")
