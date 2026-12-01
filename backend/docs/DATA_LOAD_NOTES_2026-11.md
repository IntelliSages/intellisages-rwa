# CoinGecko data load, November 2026: state and open decisions

Prepared by Angelnath. Olatunmise has delegated the decisions below to Angelnath. Snapshot `full-2026-11-27` (CoinGecko Pro, retrieved 2026-11-27 10:40 UTC). Everything below follows the registry rules in the repo docs: unique deployments by network plus normalized contract, issuer products stay distinct, never join on symbol alone, everything unverified by default, supply is not summed across networks, and market aggregates stay at underlying level.

## Where the registry stands

| | Count |
|---|---|
| Underlyings | 1,909 (10 new since 13 Nov) |
| Issuer products (all classified `rwa`) | 3,687 |
| Deployments | 13,938, all unverified except 67 Backpack Solana deployments |
| Networks | 16 (Polygon PoS added) |
| Issuers with an evidenced legal name | 13 |
| Market data | Refreshed 2026-11-27, 1,909 of 1,909 covered, 1,083 with tokenized values, 826 with none |

Verified issuers: Anchored Capital Ltd, Backed Assets (JE) Limited, BG El Salvador, S.A. DE C.V., Btech Holdings Ltd, Coinbase Onchain SPV Ltd, Dinari, Inc., EQX SPC Ltd., Gold Token SA, Ondo Global Markets (BVI) Limited, Paxos Trust Company, NA, Robinhood Assets (Jersey) Limited, Trek Nexus Markets Ltd, VNX Commodities AG.

## Evidence grade of the issuers added in this round

Each approval record carries its evidence reference. Grades differ and should not be read as equal.

| Issuer | Grade | Source |
|---|---|---|
| Coinbase Onchain SPV Ltd | Regulator filing | ADGM prospectus (HOODC), company no. 37941 |
| Btech Holdings Ltd | Regulator filing | ADGM prospectus (TSLA bStocks), registration no. 36283 |
| VNX Commodities AG | Issuer legal documents plus LEI record | vnx.li imprint, assurance report, LEI 213800QHISKL8W945P68 |
| Paxos Trust Company, NA | Issuer legal terms | PAX Gold terms and conditions. The provider label "Paxos Global" does not match the issuing entity |
| EQX SPC Ltd. | Issuer's own FAQ, self-published | docs.eqxlabs.io/faq, BVI segregated portfolio company, no registry number found |
| Gold Token SA | Issuer's own litepaper | DGLD Litepaper v3, Geneva, owned by MKS PAMP SA, no register extract or UID found |

The token-to-entity link for all of these was spot-checked on sample tokens and naming conventions, not proven per token. EQX lists Anthropic and SpaceX tokens, which are pre-IPO names, while EQX's own pages describe "tokenized U.S. spot equities". Registering the product only records the provider listing under the issuer. Whether EQX holds those shares belongs to the verification step.

## Open decisions (owner: Angelnath)

1. **Issuers that are SPV-per-asset.** Tessera's terms name one Panama issuer per series (SPX, KLSH, OPAI and DTBR Tessera Issuer Inc.), and the T-SpaceX issuer changed on 1 Aug 2026. PreStocks and Anchored may follow the same pattern. The CoinGecko import creates one issuer per provider label, which does not fit. Do we model issuers per product for these, and how should the provider label be stored?
2. **Protocols that are not issuers.** Stove Finance (172 tokens) looks like an open protocol. The registry has no issuer kind field, so the staged issuer record was rejected with a note and its tokens stay out of the registry. Current treatment stands until protocol-issued products get a modelling place.
3. **Registry write endpoints** now require the admin token, like imports and deployment verification. Registry reads stay open. A test fails if any new write route is added without the guard.
4. **GitHub Actions five-minute refresh** needs the refresh secret set in the GitHub repository settings, which only a repository admin can do.

## Issuers still held, and what each needs

229 provider tokens are still not in the registry. 172 of them are Stove Finance's (decision 2). The other 57 are held because their issuer has no evidenced legal name tied to the actual token.

| Issuer (tokens) | Held because | Document needed |
|---|---|---|
| ST0x (21) | Only press names S01 Issuer GmbH. The wrapped ("wt") tokens may have a different issuer | EU Base Prospectus on the FMA Liechtenstein register (approved 30 Mar 2026) and the Handelsregister entry |
| PreStocks (8) | No entity found, SPV not named | Terms of Service at url.prestocks.com/terms-of-service |
| Token Teknoloji (4) | Nothing found | Turkish trade registry gazette, KAP disclosure |
| Tessera (3) | Per-series issuers, see decision 1 | None, the entities are known |
| Republic (2) | RepublicX LLC (Delaware, Form D) issues Mirror Tokens. SpaceX is one (rSPAX), OpenAI is not confirmed as one | Form C and offering documents, EDGAR CIK 0002080279 |
| Tether (2) | TG Commodities, S.A. de C.V. evidenced for XAU₮ only. The second token (Tether Gold Tokens) is unconfirmed, and the ADGM document's entity names are unchecked | gold.tether.to/legal and the full ADGM document |
| Strato (2) | STRATO Mercata, Inc. (BVI) is a candidate but nothing ties it to GOLDST or SILVST | Mercata token terms, BVI registry record |
| Matrixdock (2), Kinesis (2) | No entity found | Matrixdock XAUm terms of use, Kinesis terms and conditions |
| Streamex (1) | Issuer is probably an unnamed Cayman fund, not Streamex Corp. | GLDY fund documents, CIMA register |
| Midas Labs (1) | The token is GoldZip Gold. The Midas Software GmbH prospectus covers the mToken programme, not this token | GoldZip terms |
| Securitize (1) | The token is CURRENC Group Inc. stock, not Securitize's own share | Securitize or CURRENC issuance terms |
| Figure (1) | Token FGRS cannot be matched to a specific security | Figure S-1 on EDGAR |
| Unitas (1) | The token is Unitas Gold. The entity found (Unipay Pte. Ltd.) came from one aggregator and was about USDu | Unitas Gold terms |
| Gate, Goldfish, Japaul, Pleasing, ComTech, OpenStock (1 each) | Aggregator or single press source only, or the label is a platform | Terms pages and registers named in the research notes |

## Other open items

- 18 low-volume chains have no network mapping, and the same unmapped chains reappear in each staging run. Most EQX tokens are on Hyperliquid, which is one of them, so those products have no deployment yet.
- Deployment verification: the 361 deployments added this round and most older ones are unverified. Backed xStocks and Ondo addresses are the next candidates. Backpack has 11 registry-only and 28 published-only addresses.
- Anchored may have per-product issuer exceptions. The Reality FAQ URL is still missing from its evidence.
- Cincinnati Financial shows a market cap of 0.0058. That is the provider's value, not ours.
- Importer: re-staging after a first pass produced 8,667 records to resolve, because already-registered deployments had no source mappings. A duplicate-safe resolver handled it (8,306 linked, 361 created, none held). Mappings now exist, and the last staging run produced only the 10 genuinely new records. A "stage only new" mode would still be cleaner.
- The helper scripts used for this load (issuer, product, classification and deployment resolution). They now live in `backend/scripts/` with a README that gives the run order.
