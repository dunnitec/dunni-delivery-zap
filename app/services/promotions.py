"""Promoções: quais valem agora e quanto fica cada preço.

Usado pelo cálculo do pedido (pricing.py), pelo cardápio do site e do balcão
(menu_data.py) e pelo painel. Dias e datas seguem o horário da loja.
"""

import json
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from app.models import Product, Promotion
from app.services.hours import STORE_TZ
from app.services.money import brl

WEEKDAY_NAMES = ["domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"]
WEEKDAY_PLURAL = ["domingos", "segundas", "terças", "quartas", "quintas", "sextas", "sábados"]
CENT = Decimal("0.01")


def store_today():
    return datetime.now(STORE_TZ).date()


def _weekday(day):
    return (day.weekday() + 1) % 7  # 0 = domingo, igual ao horário da loja


def status(promo, today=None):
    """(código, texto) para o painel: no_ar, hoje_nao, agendada, encerrada, pausada."""
    today = today or store_today()
    if not promo.active:
        return "pausada", "Pausada"
    if promo.ends_on and today > promo.ends_on:
        return "encerrada", "Encerrada"
    if promo.starts_on and today < promo.starts_on:
        return "agendada", f"Começa em {promo.starts_on.strftime('%d/%m')}"
    days = promo.weekday_list()
    if days and _weekday(today) not in days:
        return "hoje_nao", "Não vale hoje"
    return "no_ar", "No ar agora"


def running(tenant, today=None):
    today = today or store_today()
    promos = Promotion.query.filter_by(tenant_id=tenant.id, active=True).order_by(Promotion.id).all()
    return [p for p in promos if status(p, today)[0] == "no_ar"]


def running_count(tenant):
    """Quantas promoções estão no ar agora (tela Início)."""
    return len(running(tenant))


def applies(promo, category_id, product_id, label):
    if promo.category_id != category_id:
        return False
    ids = promo.product_id_list()
    if ids and product_id not in ids:
        return False
    return not promo.size_label or promo.size_label == label


def discounted(promo, regular):
    regular = Decimal(str(regular))
    if promo.discount_type == "none":  # promoção só de bebida: o preço do item não muda
        return regular.quantize(CENT, rounding=ROUND_HALF_UP)
    if promo.discount_type == "percent":
        price = regular * (100 - Decimal(promo.value)) / 100
    else:
        price = Decimal(promo.value)
    return price.quantize(CENT, rounding=ROUND_HALF_UP)


def best_price(promos, category_id, product_id, label, regular):
    """Menor preço entre as promoções que valem para o item. Devolve (preço, promoção ou None)."""
    regular = Decimal(str(regular)).quantize(CENT)
    best, chosen = regular, None
    for p in promos:
        if applies(p, category_id, product_id, label):
            price = discounted(p, regular)
            if Decimal(0) < price < best:
                best, chosen = price, p
    return best, chosen


def badge(promo):
    if promo.discount_type == "percent":
        return f"-{Decimal(promo.value).normalize():f}%"
    if promo.discount_type == "none" and has_drink(promo):
        return "BEBIDA GRÁTIS" if not promo.drink_price else "COM BEBIDA"
    return "PROMOÇÃO"


# ---------- bebida na promoção ----------

def has_drink(promo):
    return promo.drink_mode in ("all", "some")


def drink_text(promo):
    """Ex.: “1 bebida à sua escolha grátis”, “1 Coca 2 litros ou Kuat 2 litros por R$ 5,00”."""
    what = "bebida à sua escolha"
    if promo.drink_mode == "some":
        ids = promo.drink_id_list()
        found = {p.id: p for p in Product.query.filter(Product.tenant_id == promo.tenant_id, Product.id.in_(ids))}
        names = [f"{found[i].name} {found[i].variants[0].label}".strip() if found[i].variants else found[i].name
                 for i in ids if i in found]
        if 1 <= len(names) <= 3:
            what = " ou ".join(names)
        elif names:
            what = "bebida da promoção"
    return f"1 {what} " + (f"por {brl(promo.drink_price)}" if promo.drink_price else "grátis") + _drink_when(promo)


def _drink_when(promo):
    n = promo.drink_min or 1
    if promo.drink_each:
        return " a cada item da promoção" if n == 1 else f" a cada {n} itens da promoção"
    return "" if n == 1 else f" na compra de {n} itens da promoção"


def qualifies(promo, line):
    """O item do pedido entra na promoção? No meio a meio, todos os sabores precisam ser da promoção."""
    if line["kind"] == "bebida":
        return False
    return all(applies(promo, cat_id, prod_id, line["variant_label"]) for cat_id, prod_id in line["promo_refs"])


def apply_drinks(promos, cart):
    """Com item da promoção no pedido, 1 bebida sai pelo preço combinado (a mais cara); com drink_each,
    1 bebida a cada item (ou a cada drink_min itens). Antes de drink_min itens, nada.
    A linha da bebida é separada em duas quando só parte das unidades entra na promoção."""
    given = {}  # índice da linha → [(preço, promoção)] de cada unidade que entrou
    for promo in promos:
        if not has_drink(promo):
            continue
        left = sum(line["quantity"] for line in cart if qualifies(promo, line))
        if not left:
            continue
        need = promo.drink_min or 1
        left = left // need if promo.drink_each else int(left >= need)
        if not left:
            continue
        ids = set(promo.drink_id_list()) if promo.drink_mode == "some" else None
        price = Decimal(str(promo.drink_price or 0)).quantize(CENT)
        drinks = [i for i, line in enumerate(cart) if line["kind"] == "bebida" and line["unit_price"] > price
                  and (ids is None or line["promo_refs"][0][1] in ids)]
        for i in sorted(drinks, key=lambda i: -cart[i]["unit_price"]):
            take = min(cart[i]["quantity"] - len(given.get(i, [])), left)
            if take > 0:
                given.setdefault(i, []).extend([(price, promo.name)] * take)
                left -= take
            if not left:
                break
    if not given:
        return cart
    out = []
    for i, line in enumerate(cart):
        units = given.get(i, [])
        for key in dict.fromkeys(units):
            price, name = key
            n = units.count(key)
            out.append({**line, "unit_price": price, "base_price": price, "quantity": n, "line_total": price * n,
                        "promo_name": name[:120]})
        rest = line["quantity"] - len(units)
        if rest:
            out.append(line if not units else {**line, "quantity": rest, "line_total": line["unit_price"] * rest})
    return out


def _days_text(promo):
    days = promo.weekday_list()
    if not days or len(days) == 7:
        return ""
    names = [WEEKDAY_PLURAL[d] for d in sorted(days, key=lambda d: (d + 6) % 7)]  # segunda primeiro
    return "às " + (names[0] if len(names) == 1 else ", ".join(names[:-1]) + " e " + names[-1])


def target_text(promo):
    """Ex.: “Calabresa e Atum — Pizzas Tradicionais, Grande”."""
    cat = promo.category
    names = [p.name for p in cat.products if p.id in promo.product_id_list()] if cat else []
    where = cat.name if cat else "?"
    if names:
        where = (", ".join(names[:-1]) + " e " + names[-1] if len(names) > 1 else names[0]) + f" ({where})"
    if promo.size_label and cat and cat.kind != "metro":
        where += f", {promo.size_label}"
    return where


def describe(promo):
    """Frase curta para o cliente e para o painel."""
    off = (f"{Decimal(promo.value).normalize():f}% de desconto" if promo.discount_type == "percent"
           else f"por {brl(promo.value)}")
    if promo.discount_type == "none":
        parts = [f"Peça {target_text(promo)} e leve {drink_text(promo)}" if has_drink(promo) else target_text(promo)]
    else:
        parts = [f"{target_text(promo)} {off}" if promo.discount_type == "price" else f"{off} em {target_text(promo)}"]
        if has_drink(promo):
            parts[0] += f" + {drink_text(promo)}"
    days = _days_text(promo)
    if days:
        parts.append(days)
    if promo.ends_on:
        parts.append(f"até {promo.ends_on.strftime('%d/%m')}")
    return " · ".join(parts)


def forget_product(tenant_id, product_id):
    """Sabor excluído: tira das promoções que o citavam. Se não sobrar sabor, a promoção é pausada
    (lista vazia significaria “a categoria inteira”)."""
    for p in Promotion.query.filter_by(tenant_id=tenant_id):
        ids = p.product_id_list()
        if product_id in ids:
            ids.remove(product_id)
            if ids:
                p.product_ids = json.dumps(ids)
            else:
                p.active = False
        drinks = p.drink_id_list()
        if product_id in drinks:  # bebida excluída: sai da promoção; sem bebida nenhuma, a promoção é pausada
            drinks.remove(product_id)
            p.drink_ids = json.dumps(drinks) if drinks else None
            if not drinks:
                p.active = False
