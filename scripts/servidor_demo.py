"""Servidor de demonstração: monta uma loja de exemplo completa e sobe o site em http://127.0.0.1:5055/demo/.

A loja tem pizzas, doces, bebidas, lanches e açaí, uma promoção, um cupom (BEMVINDO15), desconto no
1º pedido, cartão fidelidade e um combo do dia. O banco é recriado a cada partida (instance/demo.db).
Painel: http://127.0.0.1:5055/demo/admin/  usuário "dono", senha "demo12345".

Uso (da raiz do projeto):
  python scripts/servidor_demo.py                    # sobe o servidor
  python scripts/servidor_demo.py --exportar x.json  # só grava o JSON que o site recebe (data_from_db), sem servidor
"""
import json
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import (Category, Coupon, LoyaltyProgram, Product, ProductVariant, Promotion,  # noqa: E402
                        Tenant)
from seed import seed_from_file  # noqa: E402


EXPORT = sys.argv[sys.argv.index("--exportar") + 1] if "--exportar" in sys.argv else None
DB = None if EXPORT else str(ROOT / "instance" / "demo.db").replace("\\", "/")
if DB:  # banco novo a cada partida
    Path(DB).parent.mkdir(exist_ok=True)
    Path(DB).unlink(missing_ok=True)


class Cfg(Config):
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{DB}" if DB else "sqlite://"
    TESTING = True
    TEMPLATES_AUTO_RELOAD = True


app = create_app(Cfg)
with app.app_context(), app.test_request_context():
    db.create_all()
    seed_from_file(ROOT / "data/exemplo/cardapio.json")
    t = Tenant.query.filter_by(slug="demo").one()
    t.is_open_override = True
    t.slogan = "Forno a lenha desde 2009"
    t.address = "Rua Exemplo, 100 - Centro"
    t.eta_minutes, t.eta_min_minutes = 50, 35
    t.pickup_minutes, t.pickup_min_minutes = 25, 15
    t.min_order = Decimal("30")
    t.pix_key, t.pix_key_type, t.pix_name, t.pix_city = "contato@pizzariamodelo.com.br", "email", "PIZZARIA MODELO", "CAMPINAS"
    t.first_order_enabled, t.first_order_type, t.first_order_value = True, "percent", Decimal("10")
    t.notices = "Meio a meio: cobramos o valor do sabor mais caro."
    db.session.flush()

    # qualquer delivery: uma linha de lanches e um "monte o seu"
    order = Category.query.filter_by(tenant_id=t.id).count()
    lanches = Category(tenant_id=t.id, name="Lanches", slug="lanches", kind="lanche", allows_addons=True,
                       sort_order=order, sizes_json=json.dumps([{"label": "Único", "max_flavors": 1}]))
    acai = Category(tenant_id=t.id, name="Açaí", slug="acai", kind="montar", sort_order=order + 1,
                    pick_label="Complementos", pick_options="Granola\nLeite em pó\nBanana\nMorango\nPaçoca\nLeite condensado",
                    sizes_json=json.dumps([{"label": "300 ml", "max_flavors": 3}, {"label": "500 ml", "max_flavors": 5}]))
    db.session.add_all([lanches, acai])
    db.session.flush()
    today = (date.today().isoweekday()) % 7  # 0 = domingo
    for name, desc, price, daily in [
        ("X-Burguer", "Pão brioche, hambúrguer 150 g, queijo e molho da casa", 28.0, False),
        ("X-Bacon", "Pão brioche, hambúrguer 150 g, queijo, bacon crocante e cebola caramelizada", 33.0, False),
        ("Combo do dia: X-Burguer + refri lata", "Só hoje, com batata pequena", 34.9, True),
    ]:
        p = Product(tenant_id=t.id, category_id=lanches.id, name=name, description=desc,
                    daily_days=str(today) if daily else None)
        p.variants.append(ProductVariant(label="Único", price=price, max_flavors=1))
        db.session.add(p)
    p = Product(tenant_id=t.id, category_id=acai.id, name="Açaí na tigela", description="Açaí puro batido na hora")
    p.variants += [ProductVariant(label="300 ml", price=16, max_flavors=3), ProductVariant(label="500 ml", price=22, max_flavors=5)]
    db.session.add(p)

    trad = Category.query.filter_by(tenant_id=t.id, slug="tradicionais").one()
    calabresa = Product.query.filter_by(tenant_id=t.id, name="Calabresa").one()
    db.session.add(Promotion(tenant_id=t.id, name="Terça da Calabresa", message="Calabresa grande com 20% de desconto",
                             category_id=trad.id, product_ids=json.dumps([calabresa.id]), discount_type="percent",
                             value=Decimal("20"), active=True, show_popup=True))
    db.session.add(Coupon(tenant_id=t.id, code="BEMVINDO15", title="R$ 15 de desconto no primeiro pedido pelo site",
                          discount_type="amount", value=Decimal("15"), min_order=Decimal("60"),
                          ends_on=date.today() + timedelta(days=20), show_on_site=True))
    db.session.add(LoyaltyProgram(tenant_id=t.id, name="Pizzas", goal=8, active=True,
                                  count_category_ids=json.dumps([trad.id]), reward_category_id=trad.id,
                                  reward_size="Grande (8 pedaços)",
                                  reward_product_ids=json.dumps([p.id for p in trad.products])))
    db.session.commit()

    if DB:  # servidor de demonstração: grava o banco e sobe o site
        from app.models import AdminUser
        u = AdminUser(tenant_id=t.id, username="dono", role="dono", password_changed=True)
        u.set_password("demo12345")
        db.session.add(u)
        db.session.commit()
    from app.services.menu_data import data_from_db
    d = data_from_db(t, order_url="/demo/api/pedido", assets={"logo": "", "banners": [], "fundo": ""})
    if EXPORT:
        Path(EXPORT).write_text(json.dumps(d, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("categorias:", [(c["name"], c["kind"], len(c["products"])) for c in d["categories"]])
    print("chaves:", sorted(d))
    print("promo:", d["promotions"], "| cupons:", len(d["coupons"]), "| fidelidade:", len(d["loyalty"]))
if DB:
    app.config["TESTING"] = False
    app.run(host="127.0.0.1", port=5055, debug=False)
