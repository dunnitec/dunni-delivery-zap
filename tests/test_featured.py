"""Sabor “mais vendida”: o dono marca no painel e o site mostra primeiro, com selo."""
from app.extensions import db
from app.models import Category, Product
from app.services.menu_data import data_from_db
from tests.test_admin import PASSWORD, admin, login, make_admin, panel  # noqa: F401


def test_owner_marks_best_seller_and_site_gets_the_flag(panel, tenant):
    cat = Category.query.filter_by(tenant_id=tenant.id, kind="pizza").first()
    first, second = cat.products[0], cat.products[1]
    form = {"border_field": "1", "featured_field": "1"}
    for p in (first, second):
        form.update({f"name-{p.id}": p.name, f"active-{p.id}": "on", f"border-{p.id}": "on"})
    form[f"featured-{second.id}"] = "on"
    r = panel.post(f"/{tenant.slug}/admin/cardapio/{cat.id}", data=form)
    assert r.status_code == 302
    assert db.session.get(Product, second.id).featured and not db.session.get(Product, first.id).featured

    d = data_from_db(tenant, "/x", {})
    flags = {p["name"]: p.get("featured", False) for c in d["categories"] if c["id"] == cat.id for p in c["products"]}
    assert flags[second.name] is True and flags[first.name] is False
    assert "mais vendida" in panel.get(f"/{tenant.slug}/admin/cardapio/{cat.id}").get_data(as_text=True)
