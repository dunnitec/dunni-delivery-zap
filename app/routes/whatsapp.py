"""Webhook da API oficial do WhatsApp: a Meta valida o endereço (GET) e avisa cada mensagem recebida (POST).

Um endereço só para todas as lojas: cada aviso traz o "Phone number ID" do número que recebeu, e a loja dona dele
está em Tenant.wa_phone_id. A resposta sai na hora; a mensagem é tratada em segundo plano (services/wa_flow.py).
"""
import hmac

from flask import Blueprint, abort, current_app, request

from app.models import Tenant
from app.services import wa_cloud, wa_flow

wa_bp = Blueprint("wa", __name__)


@wa_bp.route("/webhooks/whatsapp", methods=["GET"])
def verify():
    token = current_app.config.get("WA_VERIFY_TOKEN") or ""
    sent = request.args.get("hub.verify_token") or ""
    if request.args.get("hub.mode") == "subscribe" and token and hmac.compare_digest(sent, token):
        return request.args.get("hub.challenge", ""), 200
    abort(403)


@wa_bp.route("/webhooks/whatsapp", methods=["POST"])
def receive():
    if not wa_cloud.verify_signature(request.get_data(), request.headers.get("X-Hub-Signature-256")):
        abort(403)
    base = request.url_root
    if not base.startswith(("http://localhost", "http://127.0.0.1")):
        base = "https://" + base.split("://", 1)[-1]  # atrás do proxy o endereço chega como http
    app = current_app._get_current_object()
    for ev in wa_cloud.parse(request.get_json(silent=True) or {}):
        tenant = Tenant.query.filter_by(wa_phone_id=ev["phone_id"]).first() if ev["phone_id"] else None
        if not tenant or not tenant.active:
            current_app.logger.warning("WhatsApp: mensagem para um número sem loja (%s)", ev["phone_id"])
            continue
        ev["base_url"] = base
        wa_flow.dispatch(app, tenant.id, ev)
    return "ok", 200
