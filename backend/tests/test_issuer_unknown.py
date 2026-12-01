import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.main import app
from app.models import Base

ADMIN = {"X-Registry-Admin-Token": "test-admin-token"}


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("REGISTRY_ADMIN_TOKEN", "test-admin-token")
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
        test_client.headers.update(ADMIN)
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_unknown_issuer_has_no_legal_name_and_keeps_provider_label(client):
    created = client.post("/api/v1/registry/issuers", json={
        "canonical_key": "issuer:prestocks", "legal_name_status": "unknown",
        "provider_label": "PreStocks"})
    assert created.status_code == 201
    body = created.json()
    assert body["legal_name"] is None
    assert body["legal_name_status"] == "unknown"
    assert body["provider_label"] == "PreStocks"


def test_evidenced_is_the_default_and_needs_a_legal_name(client):
    ok = client.post("/api/v1/registry/issuers", json={"canonical_key": "issuer:a", "legal_name": "A Ltd"})
    assert ok.status_code == 201
    assert ok.json()["legal_name_status"] == "evidenced"
    assert client.post("/api/v1/registry/issuers", json={"canonical_key": "issuer:b"}).status_code == 422


def test_unknown_status_rejects_a_legal_name(client):
    response = client.post("/api/v1/registry/issuers", json={
        "canonical_key": "issuer:c", "legal_name": "Guess Ltd", "legal_name_status": "unknown"})
    assert response.status_code == 422


def test_import_create_new_can_record_issuer_as_unknown(client):
    batch = client.post("/api/v1/registry/imports", json={
        "source": "coingecko", "source_version": "2026-11-27", "submitted_by": "operator@example.test",
        "records": [{"entity_type": "issuer", "source_namespace": "product-id", "external_id": "prestocks-ecosystem",
                     "payload": {
                         "canonical_payload": {"canonical_key": "coingecko:issuer:prestocks-ecosystem",
                                               "provider_name": "PreStocks"},
                         "source_payload": {"id": "prestocks-ecosystem", "name": "PreStocks"},
                         "source_metadata": {"name_semantics": "provider label, not legal identity"}}}],
    }).json()
    record = client.get(f"/api/v1/registry/imports/{batch['id']}").json()["records"][0]
    response = client.post(f"/api/v1/registry/imports/records/{record['id']}/decision", json={
        "action": "create_new", "reviewer": "reviewer",
        "evidence_ref": "PreStocks Terms of Service (8 Sep 2026) name no issuing entity",
        "canonical_payload_override": {"legal_name_status": "unknown"}})
    assert response.status_code == 200, response.text
    issuer = client.get("/api/v1/registry/issuers").json()[0]
    assert issuer["legal_name"] is None
    assert issuer["legal_name_status"] == "unknown"
    assert issuer["provider_label"] == "PreStocks"


def test_catalogue_labels_unknown_issuer_without_inventing_a_legal_name(client):
    underlying = client.post("/api/v1/registry/underlyings", json={
        "canonical_key": "equity:spacex", "display_name": "SpaceX", "asset_type": "equity"}).json()
    issuer = client.post("/api/v1/registry/issuers", json={
        "canonical_key": "issuer:prestocks", "legal_name_status": "unknown", "provider_label": "PreStocks"}).json()
    product = client.post("/api/v1/registry/products", json={
        "canonical_key": "product:prestocks:spacex", "issuer_id": issuer["id"], "underlying_id": underlying["id"],
        "native_product_id": "SPACEX", "display_name": "SpaceX PreStock", "instrument_form": "tokenized_equity",
        "unit_description": "one token"}).json()
    assert client.post("/api/v1/registry/classifications", json={
        "entity_type": "issuer_product", "entity_id": product["id"], "classification": "rwa",
        "effective_from": "2026-01-01", "source": "reviewed", "evidence_ref": "evidence",
        "provider_global_included": None}).status_code == 201

    listing = client.get("/api/v1/catalogue/tokenized-products").json()
    item = listing["items"][0]
    assert item["issuer"] == {"id": issuer["id"], "legal_name": None,
                              "legal_name_status": "unknown", "provider_label": "PreStocks"}
    assert listing["facets"]["issuers"][0]["label"] == "PreStocks (issuer unknown)"
    assert client.get("/api/v1/catalogue/tokenized-products?q=prestocks").json()["total"] == 1
    detail = client.get(f"/api/v1/catalogue/tokenized-products/{product['id']}").json()
    assert detail["issuer"]["legal_name"] is None


def test_unknown_issuer_can_be_named_with_evidence_and_keeps_its_products(client):
    underlying = client.post("/api/v1/registry/underlyings", json={
        "canonical_key": "equity:spacex", "display_name": "SpaceX", "asset_type": "equity"}).json()
    issuer = client.post("/api/v1/registry/issuers", json={
        "canonical_key": "issuer:prestocks", "legal_name_status": "unknown", "provider_label": "PreStocks"}).json()
    product = client.post("/api/v1/registry/products", json={
        "canonical_key": "product:prestocks:spacex", "issuer_id": issuer["id"], "underlying_id": underlying["id"],
        "native_product_id": "SPACEX", "display_name": "SpaceX PreStock", "instrument_form": "tokenized_equity",
        "unit_description": "one token"}).json()

    url = f"/api/v1/registry/issuers/{issuer['id']}/legal-name"
    assert client.post(url, json={"legal_name": "Example SPV Ltd"}).status_code == 422
    assert client.post(url, json={"legal_name": "Example SPV Ltd", "evidence_ref": "short",
                                  "reviewed_by": "angelnath"}).status_code == 422

    named = client.post(url, json={
        "legal_name": "Example SPV Ltd", "evidence_ref": "https://example.test/terms (retrieved 2026-12-01)",
        "reviewed_by": "angelnath"})
    assert named.status_code == 200
    assert named.json()["legal_name"] == "Example SPV Ltd"
    assert named.json()["legal_name_status"] == "evidenced"
    assert named.json()["provider_label"] == "PreStocks"

    assert client.post(url, json={
        "legal_name": "Example SPV Ltd", "evidence_ref": "https://example.test/terms (again)",
        "reviewed_by": "angelnath"}).status_code == 409

    events = client.get(f"/api/v1/registry/issuers/{issuer['id']}/identity-events").json()
    assert len(events) == 1
    assert events[0]["previous_status"] == "unknown" and events[0]["previous_legal_name"] is None
    assert events[0]["legal_name"] == "Example SPV Ltd"
    products = client.get("/api/v1/registry/products").json()
    assert products[0]["id"] == product["id"] and products[0]["issuer_id"] == issuer["id"]


def test_naming_an_issuer_requires_the_admin_token(client):
    issuer = client.post("/api/v1/registry/issuers", json={
        "canonical_key": "issuer:x", "legal_name_status": "unknown"}).json()
    response = client.post(f"/api/v1/registry/issuers/{issuer['id']}/legal-name", headers={"X-Registry-Admin-Token": "wrong"},
                           json={"legal_name": "X Ltd", "evidence_ref": "https://example.test/x", "reviewed_by": "a"})
    assert response.status_code == 401
    assert client.post("/api/v1/registry/issuers/missing/legal-name", json={
        "legal_name": "X Ltd", "evidence_ref": "https://example.test/x", "reviewed_by": "a"}).status_code == 404
