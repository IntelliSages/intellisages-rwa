# CoinGecko data load, November 2026: state and open decisions

Prepared by Angelnath. Olatunmise has delegated the decisions below to Angelnath. Snapshot `full-2026-11-27` (CoinGecko Pro, retrieved 2026-11-27 10:40 UTC). Everything below follows the registry rules in the repo docs: unique deployments by network plus normalized contract, issuer products stay distinct, never join on symbol alone, everything unverified by default, supply is not summed across networks, and market aggregates stay at underlying level.

## Where the registry stands

| | Count |
|---|---|
| Underlyings | 1,909 (10 new since 13 Nov) |
| Issuer products (all classified `rwa`) | 3,744 |
| Deployments | 14,003, all unverified except 67 Backpack Solana deployments |
| Networks | 16 (Polygon PoS added) |
| Issuers with an evidenced legal name | 14 |
| Issuers recorded as unknown (no document names the entity) | 19 |
| Market data | Refreshed 2026-11-27, 1,909 of 1,909 covered, 1,083 with tokenized values, 826 with none |

Issuers with an evidenced legal name: Anchored Capital Ltd, Backed Assets (JE) Limited, BG El Salvador, S.A. DE C.V., Btech Holdings Ltd, Coinbase Onchain SPV Ltd, Dinari, Inc., EQX SPC Ltd., Gold Token SA, Ondo Global Markets (BVI) Limited, Paxos Trust Company, NA, Robinhood Assets (Jersey) Limited, S01 Issuer GmbH, Trek Nexus Markets Ltd, VNX Commodities AG.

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
| S01 Issuer GmbH (ST0x) | Issuer imprint on the ST0x site, citing the EU Base Prospectus (FMA Liechtenstein, 30 Mar 2026) | Kurfürstendamm 15, 10719 Berlin, HRB 270925, LEI 2549007E71R1GHH0R131. Not checked against the register or GLEIF. All 21 tokens are `wt` wrappers (ERC-4626 vaults holding S01's tStock) and the wrapper deployer is not stated. Representation type stays `unknown` |

The token-to-entity link for all of these was spot-checked on sample tokens and naming conventions, not proven per token. EQX lists Anthropic and SpaceX tokens, which are pre-IPO names, while EQX's own pages describe "tokenized U.S. spot equities". Registering the product only records the provider listing under the issuer. Whether EQX holds those shares belongs to the verification step.

## Open decisions (owner: Angelnath)

1. **Issuers that are SPV-per-asset.** Tessera's terms name one Panama issuer per series (SPX, KLSH, OPAI and DTBR Tessera Issuer Inc.), and the T-SpaceX issuer changed on 1 Aug 2026. PreStocks and Anchored may follow the same pattern. The CoinGecko import creates one issuer per provider label, which does not fit. Tessera is currently recorded as one issuer with an unknown legal name. Do we model issuers per product for these, and how should the provider label be stored?
2. **Protocols that are not issuers.** Stove Finance (172 tokens) looks like an open protocol. The registry has no issuer kind field, so its staged issuer record is rejected with a note and its tokens stay out of the registry. This is a stopgap until better information exists. Add a modelling place for protocol-issued products if they should be tracked.
3. **Registry write endpoints** now require the admin token, like imports and deployment verification. Registry reads stay open. A test fails if any new write route is added without the guard.
4. **GitHub Actions five-minute refresh** needs the refresh secret set in the GitHub repository settings, which only a repository admin can do.

## Issuers recorded as unknown

An issuer can now be stored with `legal_name_status` `unknown`: no legal name, and the provider's listing name kept as `provider_label` for display only. The catalogue shows these as "<label> (issuer unknown)". The classification evidence for their products says the issuer legal name is unknown. 19 issuers and their 36 products and 44 deployments were loaded this way on 2026-12-01. A name below is a lead from the source named, never a registry value. Replacing an unknown issuer with an evidenced one needs a reviewed update, which has no endpoint yet.

208 provider tokens were not in the registry before this load. 172 of them are Stove Finance's (decision 2, rejected). The 36 others are now loaded under unknown issuers.

| Issuer (products) | Unconfirmed lead, from what source | Document that would settle it |
|---|---|---|
| PreStocks (8) | None. The Terms of Service (8 Sep 2026) describe a distributed network, say the issuing and holding entity may differ per token and change without notice, and name no entity | A named entity from contract metadata, a disclosure page or a registry record |
| Token Teknoloji (4) | Token Teknoloji Anonim Şirketi runs a crypto marketplace as an intermediary (user agreement, founded 2021). Nothing says it issues Gram Gold, Gram Silver, ONS Gold or ONS Silver | Trade registry gazette, KAP disclosure, or a product page naming the issuer |
| Tessera (3) | One Panama issuer per series (SPX, KLSH, OPAI and DTBR Tessera Issuer Inc.), parent Tessera Works Foundation. Held for decision 1 | Decision 1 |
| Republic (2) | RepublicX LLC (Delaware, Form D) may issue Mirror Tokens. The OpenDeal Broker LLC Form CRS received does not mention it, and says the broker issues nothing | Form C or offering documents, EDGAR CIK 0002080279 |
| Tether (2) | TG Commodities, S.A. de C.V. (El Salvador) operates gold.tether.to per its Privacy Statement. It is not confirmed as the issuer of XAU₮, and nothing is known for the second token | Tether Gold Terms of Sale and Service, and the document for the second token |
| Strato (2) | STRATO Mercata, Inc. (BVI) is a candidate. Nothing ties it to GOLDST or SILVST | Mercata token terms, BVI registry record |
| Matrixdock (2), Kinesis (2) | None found | Matrixdock XAUm terms of use, Kinesis terms and conditions |
| Streamex (1) | Probably an unnamed Cayman fund, not Streamex Corp. | GLDY fund documents, CIMA register |
| Midas Labs (1) | The token is GoldZip Gold. The Midas Software GmbH prospectus covers the mToken programme, not this token | GoldZip terms |
| Securitize (1) | The token is CURRENC Group Inc. stock, not Securitize's own share | Securitize or CURRENC issuance terms |
| Figure (1) | Token FGRS cannot be matched to a specific security | Figure S-1 on EDGAR |
| Unitas (1) | Unipay Pte. Ltd. came from one aggregator and was about USDu, not Unitas Gold | Unitas Gold terms |
| Gate, Goldfish, Japaul, Pleasing, ComTech, OpenStock (1 each) | Aggregator or single press source only, or the label is a platform | Terms pages and registers named in the research notes |

## Other open items

- 18 low-volume chains have no network mapping, and the same unmapped chains reappear in each staging run. Most EQX tokens are on Hyperliquid, which is one of them, so those products have no deployment yet.
- Deployment verification: the 361 deployments added this round and most older ones are unverified. Backed xStocks and Ondo addresses are the next candidates. Backpack has 11 registry-only and 28 published-only addresses.
- Anchored may have per-product issuer exceptions. The Reality FAQ URL is still missing from its evidence.
- Cincinnati Financial shows a market cap of 0.0058. That is the provider's value, not ours.
- Importer: re-staging after a first pass produced 8,667 records to resolve, because already-registered deployments had no source mappings. A duplicate-safe resolver handled it (8,306 linked, 361 created, none held). Mappings now exist, and the last staging run produced only the 10 genuinely new records. A "stage only new" mode would still be cleaner.
- The helper scripts used for this load (issuer, product, classification and deployment resolution). They now live in `backend/scripts/` with a README that gives the run order.
