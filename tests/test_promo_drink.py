"""Promoção com bebida: 1 bebida por pedido (ou 1 a cada item da promoção) sai grátis ou pelo preço combinado."""
import json
from decimal import Decimal

from app.extensions import db
from app.models import Category, Order, Product, ProductVariant, Promotion
from app.services.menu_data import data_from_db
from app.services.promotions import describe, forget_product
from tests.test_admin import admin, login, make_admin, panel  # noqa: F401
from tests.test_orders import payload
from tests.test_promotions import cat, item, prod, promo


def drinks(tenant):
    """Categoria de bebidas com Coca (R$ 16), Kuat (R$ 11) e Água (R$ 4)."""
    c = Category(tenant_id=tenant.id, slug="bebidas", name="Bebidas", kind="bebida", sort_order=99)
    db.session.add(c)
    db.session.flush()
    out = {}
    for name, price in (("Coca", "16"), ("Kuat", "11"), ("Água", "4")):
        p = Product(tenant_id=tenant.id, category_id=c.id, name=name, active=True)
        db.session.add(p)
        db.session.flush()
        db.session.add(ProductVariant(product_id=p.id, label="2 litros", price=Decimal(price), max_flavors=1))
        out[name] = p
    db.session.commit()
    return c, out


def drink_item(c, p, qty=1):
    return {"category_id": c.id, "variant": "2 litros", "flavors": [p.id], "quantity": qty}


def pizza(qty=1, slug="premium", label="Inteira", name="Paulista"):
    return dict(item(slug, label, [prod(name)]), quantity=qty)


def drink_promo(tenant, **over):
    base = dict(discount_type="none", value=Decimal("0"), drink_mode="all", drink_price=Decimal("0"), name="Pizza + Refri")
    return promo(tenant, **{**base, **over})


def send(client, items):
    r = client.post("/demo/api/pedido", json=payload(items=items))
    assert r.status_code == 200, r.get_json()
    return db.session.get(Order, r.get_json()["order_id"])


def lines(order):
    return sorted((i.product_names, i.quantity, i.unit_price, i.promo_name) for i in order.items)


def test_free_drink_for_each_promo_pizza(client, open_store):
    c, d = drinks(open_store)
    drink_promo(open_store)
    order = send(client, [pizza(1), drink_item(c, d["Coca"], 2)])
    # 1 pizza = 1 bebida grátis; a outra Coca é cobrada normalmente
    assert lines(order) == [("Coca", 1, Decimal("0.00"), "Pizza + Refri"), ("Coca", 1, Decimal("16.00"), None),
                            ("Paulista", 1, Decimal("65.00"), None)]
    assert order.subtotal == Decimal("81.00") and order.total == Decimal("81.00")


def test_most_expensive_drinks_first_and_one_per_pizza(client, open_store):
    c, d = drinks(open_store)
    drink_promo(open_store, drink_each=True)
    order = send(client, [pizza(2), drink_item(c, d["Água"]), drink_item(c, d["Coca"]), drink_item(c, d["Kuat"])])
    got = {name: price for name, _, price, _ in lines(order)}
    assert got["Coca"] == 0 and got["Kuat"] == 0 and got["Água"] == Decimal("4.00")
    assert order.subtotal == Decimal("134.00")


def test_only_one_drink_per_order_by_default(client, open_store):
    c, d = drinks(open_store)
    p = drink_promo(open_store)
    assert p.drink_each is False
    order = send(client, [pizza(2), drink_item(c, d["Kuat"]), drink_item(c, d["Coca"], 2)])
    # 2 pizzas da promoção, mas só 1 bebida entra: a mais cara, e só 1 unidade dela
    assert lines(order) == [("Coca", 1, Decimal("0.00"), "Pizza + Refri"), ("Coca", 1, Decimal("16.00"), None),
                            ("Kuat", 1, Decimal("11.00"), None), ("Paulista", 2, Decimal("65.00"), None)]
    assert order.subtotal == Decimal("157.00")
    assert data_from_db(open_store, "/x", {})["promotions"][0]["drink"]["each"] is False


def test_drink_only_from_two_pizzas(client, open_store):
    c, d = drinks(open_store)
    p = drink_promo(open_store, drink_min=2)
    assert "na compra de 2 itens da promoção" in describe(p)
    assert send(client, [pizza(1), drink_item(c, d["Coca"])]).subtotal == Decimal("81.00")  # 1 pizza: sem bebida
    assert send(client, [pizza(2), drink_item(c, d["Coca"], 2)]).subtotal == Decimal("146.00")  # 2 pizzas: 1 Coca grátis
    assert send(client, [pizza(4), drink_item(c, d["Coca"], 2)]).subtotal == Decimal("276.00")  # 4 pizzas: ainda 1
    p.drink_each = True  # repete: 1 bebida a cada 2 pizzas
    db.session.commit()
    assert send(client, [pizza(3), drink_item(c, d["Coca"], 2)]).subtotal == Decimal("211.00")
    assert send(client, [pizza(4), drink_item(c, d["Coca"], 2)]).subtotal == Decimal("260.00")


def test_drink_for_a_price_only_chosen_drinks(client, open_store):
    c, d = drinks(open_store)
    drink_promo(open_store, drink_mode="some", drink_ids=json.dumps([d["Kuat"].id]), drink_price=Decimal("5"))
    order = send(client, [pizza(1), drink_item(c, d["Coca"]), drink_item(c, d["Kuat"])])
    got = {name: (price, note) for name, _, price, note in lines(order)}
    assert got["Kuat"] == (Decimal("5.00"), "Pizza + Refri") and got["Coca"] == (Decimal("16.00"), None)
    # bebida que já custa menos que o preço da promoção não fica mais cara
    Promotion.query.one().drink_price = Decimal("20")
    db.session.commit()
    assert {n: p for n, _, p, _ in lines(send(client, [pizza(1), drink_item(c, d["Kuat"])]))}["Kuat"] == Decimal("11.00")


def test_no_drink_without_the_promo_item(client, open_store):
    c, d = drinks(open_store)
    drink_promo(open_store, size_label="Inteira", product_ids=json.dumps([prod("Paulista").id]))
    # outro sabor, outro tamanho e só bebida: nada de brinde
    for items in ([pizza(1, name="Peperone"), drink_item(c, d["Coca"])], [pizza(1, label="Broto"), drink_item(c, d["Coca"])],
                  [drink_item(c, d["Coca"], 3)]):
        assert all(price > 0 for _, _, price, _ in lines(send(client, items)))
    # meio a meio: os dois sabores precisam ser da promoção
    half = dict(item("premium", "Inteira", [prod("Paulista"), prod("Peperone")]), quantity=1)
    assert all(price > 0 for _, _, price, _ in lines(send(client, [half, drink_item(c, d["Coca"])])))
    assert any(price == 0 for _, _, price, _ in lines(send(client, [pizza(1), drink_item(c, d["Coca"])])))


def test_discount_and_drink_together(client, open_store):
    c, d = drinks(open_store)
    promo(open_store, name="Combo", drink_mode="all", drink_price=Decimal("0"))  # 20% na premium + bebida
    order = send(client, [pizza(1), drink_item(c, d["Coca"])])
    assert lines(order) == [("Coca", 1, Decimal("0.00"), "Combo"), ("Paulista", 1, Decimal("52.00"), "Combo")]
    assert order.subtotal == Decimal("52.00")


def test_promo_off_today_gives_nothing(client, open_store):
    c, d = drinks(open_store)
    drink_promo(open_store, active=False)
    assert send(client, [pizza(1), drink_item(c, d["Coca"])]).subtotal == Decimal("81.00")


def test_site_data_and_text(open_store):
    c, d = drinks(open_store)
    p = drink_promo(open_store)
    assert describe(p) == "Peça Pizzas Premium e leve 1 bebida à sua escolha grátis"
    shown = data_from_db(open_store, "/x", {})["promotions"]
    assert len(shown) == 1 and shown[0]["popup"] is True and shown[0]["badge"] == "BEBIDA GRÁTIS"
    assert shown[0]["drink"] == {"price": 0.0, "each": False, "min": 1, "ids": None}
    assert shown[0]["target"] == {"category_id": cat("premium").id, "ids": [], "size": ""}
    p.drink_mode, p.drink_ids, p.drink_price = "some", json.dumps([d["Kuat"].id, d["Coca"].id]), Decimal("5")
    db.session.commit()
    assert describe(p) == "Peça Pizzas Premium e leve 1 Kuat 2 litros ou Coca 2 litros por R$ 5,00"
    assert data_from_db(open_store, "/x", {})["promotions"][0]["drink"] == {"price": 5.0, "each": False, "min": 1, "ids": [d["Kuat"].id, d["Coca"].id]}


def test_deleted_drink_leaves_the_promo(open_store):
    c, d = drinks(open_store)
    p = drink_promo(open_store, drink_mode="some", drink_ids=json.dumps([d["Kuat"].id, d["Coca"].id]))
    forget_product(open_store.id, d["Kuat"].id)
    assert p.drink_id_list() == [d["Coca"].id] and p.active
    forget_product(open_store.id, d["Coca"].id)
    assert p.drink_id_list() == [] and not p.active  # sem bebida nenhuma, a promoção é pausada


def form(tenant, **over):
    premium = cat("premium")
    base = {"name": "Pizza + Refri", "category_id": str(premium.id), f"which-{premium.id}": "all", "discount_type": "none",
            "days": ["0", "1", "2", "3", "4", "5", "6"], "show_popup": "on", "active": "on", "drink_on": "on",
            "drink_which": "all", "drink_price": ""}
    base.update(over)
    return {k: v for k, v in base.items() if v is not None}


def test_panel_creates_a_drink_promo(panel, tenant):
    c, d = drinks(tenant)
    page = panel.get("/demo/admin/promocoes/nova").get_data(as_text=True)
    assert "Bebida na promoção" in page and "Só a bebida" in page and "Todas as bebidas" in page and "Kuat" in page
    r = panel.post("/demo/admin/promocoes/nova", data=form(tenant))
    assert r.status_code == 302
    p = Promotion.query.one()
    assert (p.discount_type, p.drink_mode, p.drink_price, p.show_popup) == ("none", "all", Decimal("0"), True)
    assert p.drink_each is False and "Só 1 bebida por pedido" in page
    listing = panel.get("/demo/admin/promocoes").get_data(as_text=True)
    assert "leve 1 bebida à sua escolha grátis" in listing and "não baixa o preço" not in listing

    r = panel.post(f"/demo/admin/promocoes/{p.id}", data=form(tenant, drink_which="some", drink_ids=[str(d["Coca"].id)],
                                                               drink_price="5,00", discount_type="percent", percent="10",
                                                               drink_count="each", drink_min="2"))
    assert r.status_code == 302
    db.session.refresh(p)
    assert p.drink_each is True and p.drink_min == 2
    assert (p.discount_type, p.drink_mode, p.drink_id_list(), p.drink_price) == ("percent", "some", [d["Coca"].id], Decimal("5.00"))
    # desmarcou a bebida: volta a ser uma promoção comum
    panel.post(f"/demo/admin/promocoes/{p.id}", data=form(tenant, drink_on=None, discount_type="percent", percent="10"))
    db.session.refresh(p)
    assert (p.drink_mode, p.drink_ids, p.drink_price, p.drink_each, p.drink_min) == (None, None, None, False, 1)


def test_panel_refuses_bad_drink_promos(panel, tenant):
    c, d = drinks(tenant)
    for bad, text in ((form(tenant, drink_on=None), "precisa dar a bebida"),
                      (form(tenant, drink_which="some"), "Marque pelo menos uma bebida"),
                      (form(tenant, drink_price="-1"), "preço da bebida"),
                      (form(tenant, drink_min="0"), "número de 1 a 20"),
                      (form(tenant, category_id=str(c.id)), "A bebida é o brinde")):
        r = panel.post("/demo/admin/promocoes/nova", data=bad)
        assert r.status_code == 400 and text in r.get_data(as_text=True), text
    assert Promotion.query.count() == 0
