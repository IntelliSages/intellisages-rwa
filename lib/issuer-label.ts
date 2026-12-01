import type { CatalogueIssuer } from "./catalogue-types";

/** Display name for an issuer. An unknown issuer is never shown as a legal name. */
export function issuerLabel(issuer: CatalogueIssuer): string {
  if (issuer.legal_name) return issuer.legal_name;
  return issuer.provider_label ? `${issuer.provider_label} (issuer unknown)` : "Issuer unknown";
}
