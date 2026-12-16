"""Loja que só entrega: o site não oferece “Retirar na loja” e o servidor recusa pedido de retirada pelo site."""
import json

from app.extensions import db
from app.services.site_options import options
from tests.test_orders import payload


def _delivery_only(tenant):
    tenant.site_options = json.dumps(dict(options(tenant), allow_pickup=False))
    db.session.commit()


def test_pickup_is_allowed_by_default(client, open_store):
    assert client.post("/demo/api/pedido", json=payload()).status_code == 200
    assert "Retirada" in client.get("/demo/").get_data(as_text=True)


def test_site_refuses_pickup_when_store_only_delivers(client, open_store):
    _delivery_only(open_store)
    r = client.post("/demo/api/pedido", json=payload())
    assert r.status_code == 400 and "só faz entrega" in r.get_json()["error"]
    html = client.get("/demo/").get_data(as_text=True)
    assert '"allow_pickup": false' in html and "<span>Retirada</span>" not in html


def test_delivery_still_works_when_store_only_delivers(client, open_store):
    _delivery_only(open_store)
    r = client.post("/demo/api/pedido", json=payload(withdraw=False, street="Rua A", number="10", neighborhood="Centro"))
    assert r.status_code == 200
