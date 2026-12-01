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
5. Add each evidenced issuer to `EVIDENCED` in `approve_issuers_evidenced.py` (legal name plus a source URL and quote, graded honestly) and run it. Issuers without primary evidence stay pending.
6. Stage `products`, run `spotcheck_products.py`, then `approve_new_products.py` and `classify_unclassified.py`.
7. Stage `deployments`, then run `approve_deployments_incremental.py`. It links deployments that are already registered, creates new ones, and holds anything that conflicts.

Registry rules apply throughout: never link on symbol alone, one deployment per network plus normalized contract, and everything unverified by default.
