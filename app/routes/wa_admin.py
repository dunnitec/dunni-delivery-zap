"""Painel: conversas do WhatsApp (assumir, responder, devolver ao robô), conversa de teste e as mensagens do robô."""
import json
import re

from flask import current_app, flash, g, jsonify, redirect, render_template, request, url_for

from app.extensions import db
from app.models import WA_STATUSES, Tenant, WaConversation, WaMessage
from app.routes.admin import admin_bp
from app.services import wa_agent, wa_cloud, wa_flow
from app.services.wa_options import MESSAGES
from app.services.wa_options import from_form as wa_from_form
from app.services.wa_options import options as wa_options

FILTERS = {"atencao": "Precisam da loja", "loja": "Com a loja", "robo": "Com o robô", "todas": "Todas"}
PAGE = 60


def _conv(conv_id):
    return WaConversation.query.filter_by(tenant_id=g.tenant.id, id=conv_id).first_or_404()


def _message_json(m):
    return {"id": m.id, "direction": m.direction, "author": m.author, "kind": m.kind, "body": m.body,
            "time": m.created_at.isoformat() if m.created_at else ""}


@admin_bp.route("/conversas")
def wa_conversations():
    current = request.args.get("filtro") or "atencao"
    if current not in FILTERS:
        current = "atencao"
    q = WaConversation.query.filter_by(tenant_id=g.tenant.id)
    q = {"atencao": q.filter_by(attention=True), "loja": q.filter_by(status="atendente"),
         "robo": q.filter_by(status="robo"), "todas": q}[current]
    rows = q.order_by(WaConversation.attention.desc(), WaConversation.last_message_at.desc()).limit(PAGE).all()
    last = {}
    if rows:
        for m in (WaMessage.query.filter(WaMessage.conversation_id.in_([c.id for c in rows]))
                  .order_by(WaMessage.id).all()):
            last[m.conversation_id] = m
    return render_template("admin/wa_conversations.html", rows=rows, last=last, filters=FILTERS, current=current,
                           statuses=WA_STATUSES, robot_on=wa_options(g.tenant)["enabled"], connected=bool(g.tenant.wa_phone_id))


@admin_bp.route("/conversas/<int:conv_id>")
def wa_conversation(conv_id):
    conv = _conv(conv_id)
    return render_template("admin/wa_conversation.html", conv=conv, messages=conv.messages, statuses=WA_STATUSES,
                           window_open=conv.simulated or wa_flow.window_open(conv), state=wa_flow.state(conv))


@admin_bp.route("/conversas/<int:conv_id>/novas")
def wa_conversation_poll(conv_id):
    conv = _conv(conv_id)
    after = request.args.get("depois", type=int) or 0
    new = WaMessage.query.filter(WaMessage.conversation_id == conv.id, WaMessage.id > after).order_by(WaMessage.id).all()
    return jsonify(messages=[_message_json(m) for m in new], status=conv.status, attention=conv.attention)


@admin_bp.route("/conversas/<int:conv_id>/assumir", methods=["POST"])
def wa_take(conv_id):
    wa_flow.take(_conv(conv_id), g.admin)
    return redirect(url_for("admin.wa_conversation", conv_id=conv_id))


@admin_bp.route("/conversas/<int:conv_id>/devolver", methods=["POST"])
def wa_release(conv_id):
    wa_flow.release(_conv(conv_id), g.admin)
    flash("A conversa voltou para o robô.", "ok")
    return redirect(url_for("admin.wa_conversation", conv_id=conv_id))


@admin_bp.route("/conversas/<int:conv_id>/resolvido", methods=["POST"])
def wa_resolve(conv_id):
    wa_flow.resolve(_conv(conv_id))
    return redirect(url_for("admin.wa_conversations"))


@admin_bp.route("/conversas/<int:conv_id>/responder", methods=["POST"])
def wa_reply(conv_id):
    conv = _conv(conv_id)
    try:
        wa_flow.staff_reply(g.tenant, conv, request.form.get("text"), g.admin)
    except wa_flow.FlowError as e:
        flash(str(e), "error")
    return redirect(url_for("admin.wa_conversation", conv_id=conv_id) + "#fim")


@admin_bp.route("/conversas/alerta")
def wa_alert():
    """Consultado pelo painel a cada 15 s: conversas que precisam da loja (contador do menu)."""
    return jsonify(attention=WaConversation.query.filter_by(tenant_id=g.tenant.id, attention=True).count())


def _sim_id():
    return f"sim-{g.admin.id}"


@admin_bp.route("/conversas/testar", methods=["GET", "POST"])
def wa_simulator():
    """Conversa de teste: o dono escreve como se fosse o cliente e vê o que o robô responde (sem WhatsApp e sem gravar pedido)."""
    if request.method == "GET":
        conv = WaConversation.query.filter_by(tenant_id=g.tenant.id, wa_id=_sim_id()).first()
        return render_template("admin/wa_simulator.html", messages=conv.messages if conv else [],
                               ai_on=wa_agent.enabled(), robot_on=wa_options(g.tenant)["enabled"])
    body = request.get_json(silent=True) or {}
    text, button = str(body.get("text") or "").strip()[:1000], str(body.get("button") or "")
    if not text and not button:
        return jsonify(ok=False, error="Escreva a mensagem."), 400
    conv = wa_flow.conversation(g.tenant, _sim_id(), f"Teste ({g.admin.username})")
    db.session.commit()
    last = db.session.query(db.func.max(WaMessage.id)).filter(WaMessage.conversation_id == conv.id).scalar() or 0
    titles = dict(wa_flow.BUTTONS)
    wa_flow.inbound(g.tenant, {"wa_id": _sim_id(), "name": f"Teste ({g.admin.username})",
                               "kind": "button" if button else "text", "button": button,
                               "text": titles.get(button, text) if button else text,
                               "base_url": request.url_root})
    new = WaMessage.query.filter(WaMessage.conversation_id == conv.id, WaMessage.id > last).order_by(WaMessage.id).all()
    return jsonify(ok=True, messages=[_message_json(m) for m in new], status=conv.status)


@admin_bp.route("/conversas/testar/limpar", methods=["POST"])
def wa_simulator_reset():
    conv = WaConversation.query.filter_by(tenant_id=g.tenant.id, wa_id=_sim_id()).first()
    if conv:
        db.session.delete(conv)
        db.session.commit()
    return redirect(url_for("admin.wa_simulator"))


@admin_bp.route("/atendimento-whatsapp", methods=["GET", "POST"])
def wa_settings():
    if request.method == "POST":
        phone_id = re.sub(r"\D", "", request.form.get("wa_phone_id") or "")[:40] or None
        if phone_id and Tenant.query.filter(Tenant.wa_phone_id == phone_id, Tenant.id != g.tenant.id).first():
            flash("Este número da API já está ligado a outra loja.", "error")
            return redirect(url_for("admin.wa_settings"))
        g.tenant.wa_phone_id = phone_id
        g.tenant.wa_options = json.dumps(wa_from_form(request.form), ensure_ascii=False)
        db.session.commit()
        flash("Atendimento pelo WhatsApp salvo.", "ok")
        return redirect(url_for("admin.wa_settings"))
    return render_template("admin/wa_settings.html", opts=wa_options(g.tenant), messages=MESSAGES,
                           token_ok=wa_cloud.configured(), secret_ok=bool(_cfg("WA_APP_SECRET")),
                           verify_ok=bool(_cfg("WA_VERIFY_TOKEN")), ai_on=wa_agent.enabled(),
                           webhook=url_for("wa.verify", _external=True))


def _cfg(key):
    return current_app.config.get(key)
