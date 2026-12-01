import { describe, expect, it } from "vitest";
import { issuerLabel } from "@/lib/issuer-label";

describe("issuerLabel", () => {
  it("shows the evidenced legal name", () => {
    expect(issuerLabel({ id: "1", legal_name: "Issuer A", legal_name_status: "evidenced", provider_label: null })).toBe("Issuer A");
  });
  it("never presents a provider label as a legal name", () => {
    expect(issuerLabel({ id: "2", legal_name: null, legal_name_status: "unknown", provider_label: "PreStocks" })).toBe("PreStocks (issuer unknown)");
  });
  it("handles an unknown issuer with no provider label", () => {
    expect(issuerLabel({ id: "3", legal_name: null, legal_name_status: "unknown", provider_label: null })).toBe("Issuer unknown");
  });
});
