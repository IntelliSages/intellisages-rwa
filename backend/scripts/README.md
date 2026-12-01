# Snapshot load scripts

Operator scripts used to load a CoinGecko snapshot into the registry. Run them from `backend/` with the environment loaded and the API running:

```
set -a; source .env; set +a
```

Every script is read-only unless `APPLY=1` is set, so run each one once without it and check the preview first. Nothing here verifies a deployment or edits a record that is already approved.

Order for a new snapshot:

1. `python -m app.providers.coingecko_pilot snapshot --output-dir <snapshot dir>`
2. Stage `foundations`, then run `approve_new_underlyings.py` (issuers stay pending).
3. Stage `networks`, then run `approve_new_networks.py`.
4. `rank_pending_issuers.py` shows which pending issuers block the most tokens. `list_pending_issuer_tokens.py` shows the real tokens behind each, so evidence is matched to tokens before anything is approved.
5. Add each evidenced issuer to `EVIDENCED` in `approve_issuers_evidenced.py` (legal name plus a source URL and quote, graded honestly) and run it. Issuers without primary evidence stay pending, or are recorded as unknown with `approve_issuers_unknown.py` (see below).
6. Stage `products`, run `spotcheck_products.py`, then `approve_new_products.py` and `classify_unclassified.py`.
7. Stage `deployments`, then run `approve_deployments_incremental.py`. It links deployments that are already registered, creates new ones, and holds anything that conflicts.

Held issuers: `approve_issuers_unknown.py` creates the issuers listed in its `HELD` table with `legal_name_status` `unknown`, no legal name, and the provider's listing name kept as `provider_label` for display only. Stove Finance is a protocol and is never approved by it. Products and deployments then load through steps 6 and 7 as usual, and the catalogue shows these issuers as "<label> (issuer unknown)". When a document later names the entity, replace the issuer's identity through a reviewed update rather than creating a second issuer.

Naming an unknown issuer later: add its canonical_key, legal name and evidence to `NAMED` in `name_unknown_issuer.py` and run it. It records the name through `POST /api/v1/registry/issuers/{id}/legal-name`, keeps the issuer id so nothing else changes, and stores an append-only identity event (`GET .../identity-events`) with the previous name, status and evidence.

Registry rules apply throughout: never link on symbol alone, one deployment per network plus normalized contract, and everything unverified by default.
