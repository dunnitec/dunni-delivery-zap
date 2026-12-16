"""Pix automático pelo Mercado Pago: cobrança por pedido, confirmada pela consulta ao pagamento."""
import pytest

from app.extensions import db
from app.models import Order
from app.services import mercadopago
from tests.test_admin import PASSWORD, admin, login, make_admin, panel  # noqa: F401
from tests.test_orders import payload

CODE = "00020126580014br.gov.bcb.pix0136abc5204000053039865802BR5909LOJA6008CAMPINAS62070503***6304ABCD"


class FakeResponse:
    def __init__(self, status, data):
        self.status_code, self._data, self.content = status, data, b"x"

    def json(self):
        return self._data


class FakeMP:
    """Faz as vezes do Mercado Pago: guarda o que foi pedido e responde como a API."""

    def __init__(self):
        self.created, self.payment, self.fail = [], None, False

    def post(self, url, json=None, headers=None, timeout=None):
        assert url.endswith("/v1/payments") and headers["Authorization"] == "Bearer TOKEN" and headers["X-Idempotency-Key"]
        if self.fail:
            return FakeResponse(401, {"message": "invalid access token"})
        self.created.append(json)
        self.payment = {"id": 123456789, "status": "pending", "external_reference": json["external_reference"],
                        "transaction_amount": json["transaction_amount"]}
        return FakeResponse(201, dict(self.payment, point_of_interaction={"transaction_data": {"qr_code": CODE}}))

    def get(self, url, headers=None, timeout=None):
        if not self.payment or not url.endswith(f"/v1/payments/{self.payment['id']}"):
            return FakeResponse(404, {})
        return FakeResponse(200, self.payment)


@pytest.fixture
def mp(app, monkeypatch):
    fake = FakeMP()
    app.config["MP_ACCESS_TOKEN"] = "TOKEN"
    monkeypatch.setattr(mercadopago.requests, "post", fake.post)
    monkeypatch.setattr(mercadopago.requests, "get", fake.get)
    mercadopago._last_check.clear()
    return fake


def place(client):
    r = client.post("/demo/api/pedido", json=payload())
    assert r.status_code == 200, r.get_json()
    return r.get_json(), db.session.get(Order, r.get_json()["order_id"])


def test_order_gets_its_own_charge(client, open_store, mp):
    j, order = place(client)
    sent = mp.created[0]
    assert sent["payment_method_id"] == "pix" and sent["transaction_amount"] == float(order.total)
    assert sent["external_reference"] == f"pedido-{order.tenant_id}-{order.id}" and "@" in sent["payer"]["email"]
    assert (order.pix_charge_id, order.pix_code) == ("123456789", CODE) and order.pix_expires_at
    assert j["pix"]["auto"] is True and j["pix"]["code"] == CODE and j["pix"]["status_url"].endswith("/pix")
    assert order.status == "pendente" and not order.pix_paid_at


def test_status_poll_confirms_order_when_paid(client, open_store, mp):
    j, order = place(client)
    assert client.get(j["pix"]["status_url"]).get_json() == {"paid": False, "expired": False, "cancelled": False}
    mp.payment["status"] = "approved"
    mercadopago._last_check.clear()
    assert client.get(j["pix"]["status_url"]).get_json()["paid"] is True
    db.session.refresh(order)
    assert order.pix_paid_at and order.status == "confirmado" and order.confirmed_at


def test_notification_confirms_order(client, open_store, mp):
    _, order = place(client)
    mp.payment["status"] = "approved"
    r = client.post("/demo/api/pix/aviso?data.id=123456789&type=payment",
                    json={"action": "payment.updated", "data": {"id": "123456789"}})
    assert r.status_code == 200
    db.session.refresh(order)
    assert order.pix_paid_at and order.status == "confirmado"


def test_forged_notification_does_not_confirm(client, open_store, mp):
    _, order = place(client)
    assert client.post("/demo/api/pix/aviso?data.id=123456789&type=payment").status_code == 200  # ainda pendente lá
    assert client.post("/demo/api/pix/aviso?data.id=999&type=payment").status_code == 200  # pagamento de outro
    db.session.refresh(order)
    assert not order.pix_paid_at and order.status == "pendente"


def test_payment_of_another_order_or_smaller_amount_is_refused(client, open_store, mp):
    _, order = place(client)
    mp.payment.update(status="approved", external_reference="pedido-1-999")
    assert mercadopago.sync(open_store, order, force=True) is False
    mp.payment.update(external_reference=mercadopago.reference(order), transaction_amount=1.0)
    assert mercadopago.sync(open_store, order, force=True) is False
    db.session.refresh(order)
    assert not order.pix_paid_at


def test_falls_back_to_store_key_when_mercado_pago_fails(client, open_store, mp):
    open_store.pix_key, open_store.pix_key_type, open_store.pix_city = "a@b.com", "email", "Campinas"
    db.session.commit()
    mp.fail = True
    j, order = place(client)
    assert order.pix_charge_id is None and j["pix"] and "auto" not in j["pix"] and "a@b.com" in j["pix"]["code"]


def test_without_token_nothing_changes(client, open_store):
    j, order = place(client)
    assert j["pix"] is None and order.pix_charge_id is None


def test_panel_poll_reports_paid_order_and_track_page_hides_pix(client, panel, open_store, mp):
    j, order = place(client)
    assert "Pague com Pix" in client.get(j["track_url"]).get_data(as_text=True)
    assert "aguardando o cliente pagar" in panel.get("/demo/admin/pedidos").get_data(as_text=True)
    mp.payment["status"] = "approved"
    mercadopago._last_check.clear()
    html = client.get(j["track_url"]).get_data(as_text=True)
    assert "Pague com Pix" not in html and "pago ✓" in html
    paid = panel.get("/demo/admin/pedidos/novos?desde=0").get_json()["paid"]
    assert [p["id"] for p in paid] == [order.id]
    assert "confirmado pelo Mercado Pago" in panel.get("/demo/admin/pedidos").get_data(as_text=True)
