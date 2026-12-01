import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import require_import_admin
from app.database import get_db
from app.main import app
from app.models import Base

TOKEN = "test-admin-token"
ADMIN = {"X-Registry-Admin-Token": TOKEN}
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
# Routes that do not use the registry admin token because they have their own credential.
OWN_CREDENTIAL = {"/api/v1/market-data/coingecko/rwa/refresh"}

REGISTRY_WRITES = [
    ("/api/v1/registry/underlyings", {"canonical_key": "equity:nvidia", "display_name": "NVIDIA", "asset_type": "equity"}),
    ("/api/v1/registry/issuers", {"canonical_key": "issuer:ondo", "legal_name": "Ondo"}),
    ("/api/v1/registry/networks", {"namespace": "eip155:1", "display_name": "Ethereum", "family": "evm"}),
]


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("REGISTRY_ADMIN_TOKEN", TOKEN)
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def _dependency_calls(route):
    return {d.call for d in route.dependant.dependencies}


def test_every_write_route_is_guarded_by_the_admin_token():
    unguarded = []
    for route in app.routes:
        methods = getattr(route, "methods", None)
        if not methods or not (methods & WRITE_METHODS):
            continue
        if route.path in OWN_CREDENTIAL:
            continue
        if require_import_admin not in _dependency_calls(route):
            unguarded.append(f"{sorted(methods)} {route.path}")
    assert unguarded == []


@pytest.mark.parametrize("path,payload", REGISTRY_WRITES)
def test_registry_writes_reject_missing_and_wrong_token(client, path, payload):
    assert client.post(path, json=payload).status_code == 401
    assert client.post(path, json=payload, headers={"X-Registry-Admin-Token": "wrong"}).status_code == 401
    assert client.get(path).status_code in (200, 404, 405)


@pytest.mark.parametrize("path,payload", REGISTRY_WRITES)
def test_registry_writes_succeed_with_the_token(client, path, payload):
    assert client.post(path, json=payload, headers=ADMIN).status_code == 201


def test_registry_writes_are_disabled_when_no_token_is_configured(client, monkeypatch):
    monkeypatch.delenv("REGISTRY_ADMIN_TOKEN")
    path, payload = REGISTRY_WRITES[0]
    assert client.post(path, json=payload, headers=ADMIN).status_code == 503


def test_registry_reads_stay_open(client):
    for path in ("/api/v1/registry/underlyings", "/api/v1/registry/issuers", "/api/v1/registry/networks",
                 "/api/v1/registry/deployments", "/api/v1/registry/products"):
        assert client.get(path).status_code == 200, path
