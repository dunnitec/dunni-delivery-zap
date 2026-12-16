"""Pix automático pelo Mercado Pago: cobrança única por pedido, confirmada sozinha.

Ligado quando a instalação tem MP_ACCESS_TOKEN (credencial de produção da conta do dono). Sem ele,
vale o Pix “copia e cola” da chave da loja (services/pix.py), que o dono confere no app do banco.

Como funciona:
- o cliente fecha o pedido com Pix → create_charge() cria a cobrança no Mercado Pago e guarda no pedido
  o número dela, o “copia e cola” e até quando vale;
- o cliente paga → o Mercado Pago chama /<slug>/api/pix/aviso (e a tela do cliente também pergunta de
  tempo em tempo) → sync() consulta o pagamento no Mercado Pago e, se estiver aprovado, marca o Pix
  como recebido e confirma o pedido.

Segurança: o aviso nunca é levado ao pé da letra. Ele só diz “olhe o pagamento X”; quem diz se foi pago
é a consulta feita daqui com a credencial da loja, conferindo o pedido e o valor.
"""

import re
import time
from datetime import timedelta
from decimal import Decimal

import requests
from flask import current_app

from app.extensions import db
from app.models import Order, utcnow

API = "https://api.mercadopago.com"
VALID_MINUTES = 30  # o Mercado Pago aceita de 30 minutos a 30 dias
TIMEOUT = 15
_last_check = {}  # pedido -> quando consultamos o Mercado Pago pela última vez (evita consulta a cada segundo)
CHECK_EVERY = 4  # segundos


class ChargeError(Exception):
    """Não deu para criar a cobrança (credencial errada, Mercado Pago fora do ar...)."""


def enabled():
    return bool(current_app.config.get("MP_ACCESS_TOKEN"))


def _headers(idempotency=None):
    headers = {"Authorization": f"Bearer {current_app.config['MP_ACCESS_TOKEN']}", "Content-Type": "application/json"}
    if idempotency:
        headers["X-Idempotency-Key"] = idempotency
    return headers


def reference(order):
    """Como o pedido aparece no extrato do Mercado Pago; também prova que o pagamento é deste pedido."""
    return f"pedido-{order.tenant_id}-{order.id}"


def _payer_email(order):
    """O Mercado Pago exige um e-mail do pagador e o site não pede e-mail: usa um fixo por telefone."""
    digits = re.sub(r"\D", "", order.customer_phone or "") or str(order.id)
    return f"cliente{digits}@{current_app.config['MP_PAYER_DOMAIN']}"


def create_charge(tenant, order, notification_url):
    """Cria a cobrança Pix do pedido e guarda os dados nele. Levanta ChargeError se não der."""
    expires = utcnow() + timedelta(minutes=VALID_MINUTES)
    body = {
        "transaction_amount": float(Decimal(str(order.total)).quantize(Decimal("0.01"))),
        "description": f"Pedido #{order.ticket} - {tenant.name}"[:120],
        "payment_method_id": "pix",
        "external_reference": reference(order),
        "payer": {"email": _payer_email(order)},
        # horário de Brasília, no formato que a API pede: 2026-11-17T21:30:00.000-03:00
        "date_of_expiration": (expires - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%S.000-03:00"),
    }
    if notification_url.startswith("https://"):  # o Mercado Pago só aceita https (em teste local fica sem)
        body["notification_url"] = notification_url
    try:
        r = requests.post(f"{API}/v1/payments", json=body, headers=_headers(f"{reference(order)}-{order.track_token}"),
                          timeout=TIMEOUT)
        data = r.json() if r.content else {}
    except (requests.RequestException, ValueError) as e:
        raise ChargeError(f"sem resposta do Mercado Pago ({e.__class__.__name__})") from e
    code = ((data.get("point_of_interaction") or {}).get("transaction_data") or {}).get("qr_code")
    if r.status_code not in (200, 201) or not data.get("id") or not code:
        raise ChargeError(f"Mercado Pago recusou a cobrança (HTTP {r.status_code}): {str(data.get('message') or data)[:200]}")
    order.pix_charge_id, order.pix_code, order.pix_expires_at = str(data["id"]), code, expires
    db.session.commit()
    return order


def _fetch(payment_id):
    try:
        r = requests.get(f"{API}/v1/payments/{payment_id}", headers=_headers(), timeout=TIMEOUT)
        return r.json() if r.status_code == 200 else None
    except (requests.RequestException, ValueError):
        return None


def expired(order):
    return bool(order.pix_charge_id and not order.pix_paid_at and order.pix_expires_at and utcnow() > order.pix_expires_at)


def sync(tenant, order, force=False):
    """Pergunta ao Mercado Pago se a cobrança do pedido foi paga; se foi, confirma o pedido. Devolve True se pago."""
    if order.pix_paid_at:
        return True
    if not order.pix_charge_id or not enabled() or order.status == "cancelado":
        return False
    now = time.monotonic()
    if not force and now - _last_check.get(order.id, 0) < CHECK_EVERY:
        return False
    _last_check[order.id] = now
    if len(_last_check) > 2000:
        _last_check.clear()
    data = _fetch(order.pix_charge_id)
    if not data or data.get("status") != "approved":
        return False
    # o pagamento precisa ser deste pedido e cobrir o valor: um aviso forjado com outro pagamento não confirma nada
    paid = Decimal(str(data.get("transaction_amount") or 0))
    if data.get("external_reference") != reference(order) or paid < Decimal(str(order.total)):
        current_app.logger.warning("Pix %s não confere com o pedido %s", order.pix_charge_id, order.id)
        return False
    mark_paid(tenant, order)
    return True


def mark_paid(tenant, order):
    """Pix caiu: marca como recebido e, se o pedido ainda esperava a loja, confirma sozinho."""
    from app.services.push import notify_loyalty, notify_order

    if order.pix_paid_at:
        return
    order.pix_paid_at = utcnow()
    first_confirmation = order.status == "pendente" and not order.confirmed_at
    if first_confirmation:
        order.status, order.confirmed_at = "confirmado", utcnow()
    db.session.commit()
    notify_order(tenant, order, "pix")
    if first_confirmation:
        notify_order(tenant, order, "confirmado")
        notify_loyalty(tenant, order)


def handle_notification(tenant, payment_id):
    """Aviso do Mercado Pago: confere o pagamento citado, se for de um pedido desta loja."""
    payment_id = str(payment_id or "")
    if not payment_id.isdigit() or not enabled():
        return False
    order = Order.query.filter_by(tenant_id=tenant.id, pix_charge_id=payment_id).first()
    return sync(tenant, order, force=True) if order else False
