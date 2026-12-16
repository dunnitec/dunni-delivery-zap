"""Trocar o nome da categoria: vale no site, nas promoções e nos pedidos já feitos (relatórios)."""
from app.extensions import db
from app.models import Category, OrderItem
from app.services.menu_data import data_from_db
from app.services.promotions import describe
from tests.test_admin import admin, login, make_admin, panel  # noqa: F401
from tests.test_promo_drink import pizza, send
from tests.test_promotions import cat, promo


def test_rename_applies_everywhere(client, panel, open_store):
    premium = cat("premium")
    old = premium.name
    p = promo(open_store)
    order = send(client, [pizza(1)])
    assert OrderItem.query.filter_by(order_id=order.id).one().category_name == old
    page = panel.get("/demo/admin/cardapio").get_data(as_text=True)
    assert "Renomear" in page

    r = panel.post(f"/demo/admin/cardapio/{premium.id}/renomear", data={"name": "  Pizzas   Especiais "}, follow_redirects=True)
    assert "agora se chama “Pizzas Especiais”" in r.get_data(as_text=True)
    db.session.expire_all()
    assert premium.name == "Pizzas Especiais" and premium.slug == "premium"  # o endereço da categoria no site não muda
    assert OrderItem.query.filter_by(order_id=order.id).one().category_name == "Pizzas Especiais"
    names = [c["name"] for c in data_from_db(open_store, "/x", {})["categories"]]
    assert "Pizzas Especiais" in names and old not in names
    assert "Pizzas Especiais" in describe(p)


def test_rename_refuses_empty_and_repeated_names(panel, tenant):
    premium = cat("premium")
    other = Category.query.filter(Category.tenant_id == tenant.id, Category.id != premium.id).first()
    old = premium.name
    for bad, text in (("", "Informe o nome da categoria"), (other.name.upper(), "Já existe uma categoria")):
        r = panel.post(f"/demo/admin/cardapio/{premium.id}/renomear", data={"name": bad}, follow_redirects=True)
        assert text in r.get_data(as_text=True)
        db.session.expire_all()
        assert premium.name == old
