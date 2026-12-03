"""Smoke test of a live deployment. Read-only except for one deliberately unauthorised write attempt.

  python scripts/smoke_test_production.py https://<api>.onrender.com [https://<frontend>.vercel.app]

Free Render services sleep. The first call can take about a minute, so the timeout is generous.
Exit code is the number of failed checks.
"""
import json
import sys
import urllib.error
import urllib.request

api = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else sys.exit(__doc__)
web = sys.argv[2].rstrip("/") if len(sys.argv) > 2 else None
fails = 0


def get(url, method="GET", body=None, timeout=90):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            try:
                return resp.status, json.loads(raw)
            except ValueError:
                return resp.status, raw[:200]
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except Exception as exc:  # network error, timeout
        return 0, str(exc)


def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    fails += 0 if ok else 1


s, body = get(api + "/healthz")
check("API health and database", s == 200 and isinstance(body, dict) and body.get("database") == "connected", f"HTTP {s}")

s, cat = get(api + "/api/v1/catalogue/tokenized-products?limit=100")
total = cat.get("total") if isinstance(cat, dict) else None
check("catalogue has products", s == 200 and isinstance(total, int) and total > 0, f"HTTP {s}, total {total}")
items = cat.get("items", []) if isinstance(cat, dict) else []
if isinstance(cat, dict):
    check("catalogue items name an issuer (legal name or labelled unknown)",
          all(i["issuer"].get("legal_name") or i["issuer"].get("provider_label") for i in items))
    check("no unknown issuer is shown with a legal name",
          all(not (i["issuer"].get("legal_name_status") == "unknown" and i["issuer"].get("legal_name")) for i in items))
    networks = [n.get("label") or n.get("value") for n in cat.get("facets", {}).get("networks", [])]
    print("     networks in facet:", networks)
    first = items[0]["id"] if items else None
    if first:
        s, detail = get(f"{api}/api/v1/catalogue/tokenized-products/{first}")
        check("product detail loads", s == 200, f"HTTP {s}")

s, body = get(api + "/api/v1/registry/issuers")
if isinstance(body, list):
    unknown = sum(1 for i in body if i.get("legal_name_status") == "unknown")
    print(f"     issuers: {len(body)} ({unknown} with unknown legal name)")
check("registry reads are open", s == 200, f"HTTP {s}")

s, _ = get(api + "/api/v1/registry/issuers", "POST", {"canonical_key": "smoke:test", "legal_name": "Smoke Test"})
check("registry writes are refused without the admin token (401)", s == 401,
      f"HTTP {s}" + (" - 503 means REGISTRY_ADMIN_TOKEN is not set on the server" if s == 503 else ""))
s, _ = get(api + "/api/v1/registry/imports/queue?limit=1")
check("import review queue is refused without the admin token (401)", s == 401, f"HTTP {s}")

s, md = get(api + "/api/v1/market-data/coingecko/rwa/latest")
check("market data has a snapshot", s == 200, f"HTTP {s}")
s, _ = get(api + "/api/v1/market-data/coingecko/rwa/refresh", "POST")
check("market refresh is refused without its token (401 or 503)", s in (401, 503), f"HTTP {s}")

if web:
    s, _ = get(web + "/")
    check("frontend home loads", s == 200, f"HTTP {s}")
    s, fcat = get(web + "/api/catalogue/tokenized-products?limit=1")
    check("frontend reaches the API (RWA_API_BASE_URL set)", s == 200 and isinstance(fcat, dict) and fcat.get("total", 0) > 0, f"HTTP {s}")
    s, _ = get(web + "/tokenized-rwa-screener")
    check("screener page loads", s == 200, f"HTTP {s}")

print(f"\n{fails} check(s) failed")
sys.exit(fails)
