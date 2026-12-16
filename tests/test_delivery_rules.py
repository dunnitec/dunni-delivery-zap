"""Taxas de entrega: mínimo por bairro, entrega grátis, bairro fora da lista e importação por arquivo."""
from decimal import Decimal

from app.extensions import db
from app.models import Neighborhood, Order
from app.services.menu_data import data_from_db
from tests.test_admin import PASSWORD, admin, login, make_admin, panel  # noqa: F401
from tests.test_orders import payload, paulista_price


def hood(tenant):
    return Neighborhood.query.filter_by(tenant_id=tenant.id, active=True).order_by(Neighborhood.id).first()


def delivery(tenant, **over):
    name = over.pop("neighborhood") if "neighborhood" in over else hood(tenant).name
    return payload(withdraw=False, street="Rua A", number="10", neighborhood=name, **over)


def test_fee_of_the_neighborhood_is_added_and_kept_in_the_order(client, open_store):
    h = hood(open_store)
    r = client.post("/demo/api/pedido", json=delivery(open_store, delivery_fee=0.01))  # valor vindo do navegador é ignorado
    j = r.get_json()
    assert r.status_code == 200 and j["delivery_fee"] == float(h.fee)
    assert j["total"] == float(paulista_price() * 2 + h.fee)
    order = db.session.get(Order, j["order_id"])
    h.fee = Decimal("99")  # mudar a tabela depois não altera o pedido feito
    db.session.commit()
    assert db.session.get(Order, order.id).delivery_fee == Decimal(str(j["delivery_fee"]))


def test_minimum_order_per_neighborhood(client, open_store):
    h = hood(open_store)
    h.min_order = paulista_price() * 2 + 1
    db.session.commit()
    r = client.post("/demo/api/pedido", json=delivery(open_store))
    assert r.status_code == 400 and "pedido mínimo" in r.get_json()["error"] and h.name in r.get_json()["error"]
    h.min_order = paulista_price() * 2
    db.session.commit()
    assert client.post("/demo/api/pedido", json=delivery(open_store)).status_code == 200


def test_free_delivery_from_a_value(client, open_store):
    open_store.free_delivery_from = paulista_price() * 2
    db.session.commit()
    j = client.post("/demo/api/pedido", json=delivery(open_store)).get_json()
    assert j["delivery_fee"] == 0 and j["total"] == float(paulista_price() * 2)
    open_store.free_delivery_from = paulista_price() * 2 + 1
    db.session.commit()
    assert client.post("/demo/api/pedido", json=delivery(open_store)).get_json()["delivery_fee"] == float(hood(open_store).fee)


def test_neighborhood_outside_the_list(client, open_store):
    # padrão: aceita e a taxa fica a confirmar
    j = client.post("/demo/api/pedido", json=delivery(open_store, neighborhood="")).get_json()
    assert j["ok"] and j["delivery_fee"] is None
    open_store.deliver_outside = False
    db.session.commit()
    for name in ("", "Bairro Que Não Existe"):
        r = client.post("/demo/api/pedido", json=delivery(open_store, neighborhood=name))
        assert r.status_code == 400 and "não entregamos" in r.get_json()["error"]
    off = hood(open_store)
    name, off.active = off.name, False  # bairro desligado também não é atendido
    db.session.commit()
    assert client.post("/demo/api/pedido", json=delivery(open_store, neighborhood=name)).status_code == 400
    assert client.post("/demo/api/pedido", json=delivery(open_store)).status_code == 200  # outro bairro atendido


def test_empty_list_never_blocks_the_store(client, open_store):
    open_store.deliver_outside = False
    Neighborhood.query.filter_by(tenant_id=open_store.id).update({"active": False})
    db.session.commit()
    j = client.post("/demo/api/pedido", json=delivery(open_store, neighborhood="")).get_json()
    assert j["ok"] and j["delivery_fee"] is None
    assert data_from_db(open_store, "/x", {})["delivery"]["outside"] is True


def test_site_data_carries_rules(open_store):
    h = hood(open_store)
    h.min_order, open_store.free_delivery_from, open_store.deliver_outside = Decimal("40"), Decimal("120"), False
    db.session.commit()
    d = data_from_db(open_store, "/x", {})
    assert d["delivery"] == {"free_from": 120.0, "outside": False}
    assert next(n for n in d["neighborhoods"] if n["name"] == h.name)["min"] == 40.0


def test_panel_saves_rules_minimum_and_bulk_fields(panel, tenant):
    h = hood(tenant)
    r = panel.post("/demo/admin/entrega/regras", data={"free_delivery_from": "150,00"})
    assert r.status_code == 302
    db.session.refresh(tenant)
    assert tenant.free_delivery_from == Decimal("150") and tenant.deliver_outside is False
    panel.post("/demo/admin/entrega/regras", data={"free_delivery_from": "", "deliver_outside": "on"})
    db.session.refresh(tenant)
    assert tenant.free_delivery_from is None and tenant.deliver_outside is True

    panel.post("/demo/admin/entrega", data={f"name-{h.id}": h.name, f"fee-{h.id}": "7,50", f"min-{h.id}": "35", f"active-{h.id}": "on"})
    db.session.refresh(h)
    assert (h.fee, h.min_order, h.active) == (Decimal("7.50"), Decimal("35"), True)
    panel.post("/demo/admin/entrega", data={f"name-{h.id}": h.name, f"fee-{h.id}": "7,50", f"min-{h.id}": ""})
    db.session.refresh(h)
    assert h.min_order is None and h.active is False

    panel.post("/demo/admin/entrega/novo", data={"name": "Bairro Novo", "fee": "9", "min": "50"})
    new = Neighborhood.query.filter_by(tenant_id=tenant.id, name="Bairro Novo").one()
    assert (new.fee, new.min_order) == (Decimal("9"), Decimal("50"))
    html = panel.get("/demo/admin/entrega").get_data(as_text=True)
    assert "Regras da entrega" in html and "Pedido mínimo" in html and "bulk-apply" in html


def test_import_neighborhoods_from_file(app, tenant, tmp_path):
    before = Neighborhood.query.filter_by(tenant_id=tenant.id).count()
    existing = hood(tenant).name
    file = tmp_path / "bairros.txt"
    file.write_text(f"A – C\n- Centro Novo\n- Jardim das Flores II\n\nD – I\n- {existing}\n- centro novo\n", encoding="utf-8")
    result = app.test_cli_runner().invoke(args=["importar-bairros", "demo", str(file)])
    assert result.exit_code == 0, result.output
    assert Neighborhood.query.filter_by(tenant_id=tenant.id).count() == before + 2
    new = Neighborhood.query.filter_by(tenant_id=tenant.id, name="Jardim das Flores II").one()
    assert new.fee == 0 and new.active is False  # entra desligado até o dono pôr a taxa
