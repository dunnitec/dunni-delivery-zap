"""Descrição da promoção: o dono escreve o texto que o cliente lê; em branco, o site monta sozinho."""
from app.extensions import db
from app.services.menu_data import data_from_db
from app.services.promotions import describe
from tests.test_admin import admin, login, make_admin, panel  # noqa: F401
from tests.test_promotions import promo


def test_owner_text_replaces_the_automatic_one(client, panel, tenant):
    p = promo(tenant)
    page = panel.get(f"/demo/admin/promocoes/{p.id}").get_data(as_text=True)
    assert "Descrição da promoção" in page and describe(p) in page  # mostra a frase automática de hoje
    assert "Descrição da promoção" in panel.get("/demo/admin/promocoes/nova").get_data(as_text=True)
    assert data_from_db(tenant, "/x", {})["promotions"][0]["message"] == ""

    p.message = "Na compra de 2 pizzas, o refri sai de graça!"
    db.session.commit()
    shown = data_from_db(tenant, "/x", {})["promotions"][0]
    assert shown["message"] == "Na compra de 2 pizzas, o refri sai de graça!"
    assert "No site o cliente lê: “Na compra de 2 pizzas" in panel.get("/demo/admin/promocoes").get_data(as_text=True)
    js = client.get("/static/js/delivery.js").get_data(as_text=True)
    assert js.count("esc(p.message||p.text)") == 2  # lista de ofertas e pop-up: o texto do dono no lugar do automático
