"""Fechamento por bairro: o CEP preenche a rua e o bairro."""
from app.models import Order
from app.extensions import db
from app.routes import public
from app.services import geo
from tests.test_delivery_rules import delivery


def fake_viacep(monkeypatch, found=True):
    calls = []

    def fake(url, params=None):
        calls.append(url)
        if not found:
            return {"erro": True}
        return {"logradouro": "Rua Nove de Julho", "bairro": "Centro", "localidade": "Campinas", "uf": "SP"}

    monkeypatch.setattr(geo, "_get_json", fake)
    geo._ceps.clear()
    public._quotes.clear()
    return calls


def test_cep_returns_street_and_neighborhood(client, open_store, monkeypatch):
    calls = fake_viacep(monkeypatch)
    r = client.get("/demo/api/cep/13010-001")
    assert r.status_code == 200 and r.headers["Cache-Control"] == "no-store"
    assert r.get_json() == {"ok": True, "found": True, "street": "Rua Nove de Julho", "neighborhood": "Centro",
                            "other_city": False, "city": "Campinas", "uf": "SP"}
    client.get("/demo/api/cep/13010001")
    assert len(calls) == 1  # o mesmo CEP não é consultado duas vezes


def test_cep_of_another_city_is_flagged(client, open_store, monkeypatch):
    fake_viacep(monkeypatch)
    open_store.store_city = "Itu"
    db.session.commit()
    assert client.get("/demo/api/cep/13010001").get_json()["other_city"] is True
    open_store.store_city = "CAMPINAS"
    db.session.commit()
    assert client.get("/demo/api/cep/13010001").get_json()["other_city"] is False


def test_cep_unknown_or_invalid(client, open_store, monkeypatch):
    calls = fake_viacep(monkeypatch, found=False)
    assert client.get("/demo/api/cep/13010001").get_json()["found"] is False
    assert client.get("/demo/api/cep/123").get_json() == {"ok": True, "found": False}
    assert len(calls) == 1  # CEP incompleto nem sai para a internet
    assert client.get("/naoexiste/api/cep/13010001").status_code == 404


def test_cep_lookups_are_limited(client, open_store, monkeypatch):
    fake_viacep(monkeypatch)
    monkeypatch.setattr(public, "QUOTES_PER_10_MIN", 2)
    assert client.get("/demo/api/cep/13010001").status_code == 200
    assert client.get("/demo/api/cep/13010001").status_code == 200
    assert client.get("/demo/api/cep/13010001").status_code == 429


def test_cep_is_kept_in_the_order(client, open_store):
    j = client.post("/demo/api/pedido", json=delivery(open_store, cep="13010-001")).get_json()
    assert j["ok"] and db.session.get(Order, j["order_id"]).cep == "13010001"


def test_checkout_has_the_cep_field(client, open_store):
    js = client.get("/static/js/delivery.js").get_data(as_text=True)
    assert "cepFill(this)" in js and "/api/cep/" in js
