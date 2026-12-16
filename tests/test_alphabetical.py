"""Sabores e adicionais em ordem alfabética, sem diferenciar maiúsculas nem acentos."""
from app.extensions import db, name_key
from app.models import Addon, Category, Product, ProductVariant
from app.services.menu_data import data_from_db


def test_flavors_and_addons_ignore_case_and_accents(app, tenant):
    cat = Category(tenant_id=tenant.id, name="Bebidas", slug="bebidas", kind="bebida", sort_order=99)
    db.session.add(cat)
    db.session.flush()
    for name in ("Sprite", "Água", "coca zero", "Coca original", "Calabresa c/ Mussarela", "Calabresa c/ catupiry"):
        product = Product(tenant_id=tenant.id, category_id=cat.id, name=name)
        db.session.add(product)
        db.session.flush()
        db.session.add(ProductVariant(product_id=product.id, label="Único", price=5))
    db.session.add(Addon(tenant_id=tenant.id, name="água de coco", price_whole=1, price_half=1))
    db.session.commit()

    expected = ["Água", "Calabresa c/ catupiry", "Calabresa c/ Mussarela", "Coca original", "coca zero", "Sprite"]
    assert [p.name for p in db.session.get(Category, cat.id).products] == expected
    d = data_from_db(tenant, f"/{tenant.slug}/api/pedido", {})
    assert [p["name"] for p in next(c for c in d["categories"] if c["slug"] == "bebidas")["products"]] == expected
    addons = [a["name"] for a in d["addons"]]
    assert addons[0] == "água de coco" and addons == sorted(addons, key=name_key)
