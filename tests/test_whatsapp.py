"""Atendimento pelo WhatsApp: webhook da Meta, robô (com a IA simulada), pedido, alerta para a loja e telas do painel."""
import hashlib
import hmac
import json
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.extensions import db
from app.models import Order, Product, WaConversation, WaMessage
from app.services import wa_agent, wa_cloud, wa_flow
from tests.test_admin import admin, panel  # noqa: F401  (fixtures do painel)

PHONE_ID = "1111"
CUSTOMER = "5511988887777"


def text(t):
    return SimpleNamespace(type="text", text=t)


def tool(name, inp, tool_id):
    return SimpleNamespace(type="tool_use", name=name, input=inp, id=tool_id)


def resp(*blocks):
    return SimpleNamespace(content=list(blocks), stop_reason="tool_use" if any(b.type == "tool_use" for b in blocks) else "end_turn")


class FakeClaude:
    """Faz o papel da API: devolve as respostas na ordem e guarda o que recebeu."""

    def __init__(self, script):
        self.script, self.calls = list(script), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.calls.append(kw)
        return self.script.pop(0)


def script(monkeypatch, *responses):
    fake = FakeClaude(responses)
    monkeypatch.setattr(wa_agent, "_client", lambda: fake)
    return fake


@pytest.fixture
def bot(app, tenant, open_store, monkeypatch):
    """Loja com o robô ligado, a chave da IA e o envio à Meta capturado."""
    app.config.update(ANTHROPIC_API_KEY="teste", WA_ACCESS_TOKEN="token")
    tenant.wa_phone_id = PHONE_ID
    tenant.wa_options = json.dumps({"enabled": True})
    db.session.commit()
    sent = []
    monkeypatch.setattr(wa_cloud, "_post", lambda phone_id, body: sent.append(body) or "wamid.out")
    return sent


def payload(body=None, button=None, kind="text", msg_id="wamid.1"):
    m = {"from": CUSTOMER, "id": msg_id, "timestamp": "0", "type": kind}
    if kind == "text":
        m["text"] = {"body": body}
    elif kind == "interactive":
        m["interactive"] = {"type": "button_reply", "button_reply": {"id": button, "title": button}}
    elif kind == "audio":
        m["audio"] = {"id": "a1"}
    value = {"messaging_product": "whatsapp", "metadata": {"phone_number_id": PHONE_ID},
             "contacts": [{"wa_id": CUSTOMER, "profile": {"name": "Ana Souza"}}], "messages": [m]}
    return {"object": "whatsapp_business_account", "entry": [{"id": "x", "changes": [{"field": "messages", "value": value}]}]}


def post(client, body, secret=None):
    raw = json.dumps(body).encode()
    headers = {"X-Hub-Signature-256": "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()} if secret else {}
    return client.post("/webhooks/whatsapp", data=raw, content_type="application/json", headers=headers)


def paulista():
    p = Product.query.filter_by(name="Paulista").one()
    return p.category_id, p.variants[0].label, p.id, Decimal(str(p.variants[0].price))


def texts(sent):
    return [b["text"]["body"] if b["type"] == "text" else b["interactive"]["body"]["text"] for b in sent]


def conv():
    return WaConversation.query.filter_by(wa_id=CUSTOMER).one()


def order_script(monkeypatch):
    cat, size, pid, _ = paulista()
    return script(monkeypatch, resp(
        text("Anotado!"),
        tool("adicionar_item", {"categoria_id": cat, "tamanho": size, "sabores": [pid]}, "a"),
        tool("definir_entrega", {"modo": "entrega", "rua": "Rua A", "numero": "10", "bairro": "Bairro Alto"}, "b"),
        tool("definir_pagamento", {"forma": "dinheiro"}, "c"),
        tool("mostrar_resumo", {}, "d")))


def test_full_order_by_whatsapp(client, bot, monkeypatch):
    fake = order_script(monkeypatch)
    assert post(client, payload("quero uma paulista, entrega na rua A 10, bairro alto, dinheiro")).status_code == 200
    assert texts(bot)[0] == "Anotado!"
    summary = bot[1]
    assert summary["type"] == "interactive" and "Total" in summary["interactive"]["body"]["text"]
    assert [b["reply"]["id"] for b in summary["interactive"]["action"]["buttons"]] == ["confirmar", "corrigir"]
    assert "Paulista" in fake.calls[0]["system"][0]["text"]  # cardápio com códigos vai para a IA
    assert Order.query.count() == 0  # nada gravado antes do Confirmar

    assert post(client, payload(button="confirmar", kind="interactive", msg_id="wamid.2")).status_code == 200
    order = Order.query.one()
    _, _, _, price = paulista()
    assert (order.channel, order.status, order.customer_name, order.customer_phone) == ("whatsapp", "pendente", "Ana Souza", "+" + CUSTOMER)
    assert order.subtotal == price and order.total == price + order.delivery_fee
    assert any(f"Pedido nº {order.ticket} recebido" in t for t in texts(bot))
    assert conv().order_id == order.id and wa_flow.state(conv())["cart"] == []


def test_order_status_is_sent_to_the_customer(client, bot, monkeypatch, panel):
    order_script(monkeypatch)
    post(client, payload("quero uma paulista"))
    post(client, payload(button="confirmar", kind="interactive", msg_id="wamid.2"))
    order = Order.query.one()
    panel.post(f"/demo/admin/pedidos/{order.id}/status", data={"status": "confirmado"})
    assert texts(bot)[-1] == f"Seu pedido nº {order.ticket} foi confirmado e já está sendo preparado."


def test_robot_calls_the_store_after_failed_attempts(client, bot, monkeypatch):
    cat, size, _, _ = paulista()
    wrong = {"categoria_id": cat, "tamanho": size, "sabores": [999999]}
    fake = script(monkeypatch, resp(tool("adicionar_item", wrong, "a")), resp(text("Não achei esse sabor. Qual seria?")),
                  resp(tool("adicionar_item", wrong, "b")), resp(text("Ainda não achei.")))
    post(client, payload("quero a de jiló"))
    assert conv().status == "robo" and fake.calls[1]["messages"][-1]["content"][0]["is_error"] is True
    post(client, payload("a de jiló mesmo", msg_id="wamid.2"))
    c = conv()
    assert (c.status, c.attention) == ("atendente", True) and "não entendeu" in c.attention_reason
    post(client, payload("alô?", msg_id="wamid.3"))  # com a loja: o robô fica quieto
    assert len(fake.calls) == 4 and conv().attention_reason == "Mensagem nova do cliente"


def test_keyword_audio_and_closed_store_skip_the_ai(client, bot, monkeypatch, tenant):
    fake = script(monkeypatch)
    post(client, payload("quero falar com um atendente"))
    assert conv().status == "atendente" and texts(bot)[-1].startswith("Vou chamar alguém da loja")
    wa_flow.release(conv(), SimpleNamespace(username="dono"))
    post(client, payload(kind="audio", msg_id="wamid.2"))
    assert conv().status == "atendente" and "áudio" in conv().attention_reason
    wa_flow.release(conv(), SimpleNamespace(username="dono"))
    tenant.is_open_override = False
    db.session.commit()
    post(client, payload("boa noite", msg_id="wamid.3"))
    post(client, payload("tem pizza?", msg_id="wamid.4"))
    assert sum("está fechada agora" in t for t in texts(bot)) == 1 and fake.calls == []


def test_ai_failure_hands_over_to_the_store(client, bot, monkeypatch):
    def broken(*a, **kw):
        raise wa_agent.AgentError("a IA não respondeu")
    monkeypatch.setattr(wa_agent, "turn", broken)
    post(client, payload("oi"))
    assert conv().status == "atendente" and "a IA não respondeu" in conv().attention_reason


def test_webhook_checks_token_signature_and_repeats(app, client, bot, monkeypatch):
    app.config.update(WA_VERIFY_TOKEN="combinado", WA_APP_SECRET="segredo")
    ok = client.get("/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=combinado&hub.challenge=42")
    assert (ok.status_code, ok.get_data(as_text=True)) == (200, "42")
    assert client.get("/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=errado&hub.challenge=42").status_code == 403
    assert post(client, payload("oi")).status_code == 403
    fake = script(monkeypatch, resp(text("Oi! O que vai ser hoje?")))
    assert post(client, payload("oi"), secret="segredo").status_code == 200
    assert post(client, payload("oi"), secret="segredo").status_code == 200  # a Meta repetiu o aviso
    assert WaMessage.query.filter_by(direction="in").count() == 1 and len(fake.calls) == 1


def test_panel_take_reply_and_release(client, bot, monkeypatch, panel):
    script(monkeypatch, resp(text("Oi!")))
    post(client, payload("oi"))
    c = conv()
    assert panel.get("/demo/admin/conversas?filtro=todas").status_code == 200
    assert "Ana Souza" in panel.get(f"/demo/admin/conversas/{c.id}").get_data(as_text=True)
    panel.post(f"/demo/admin/conversas/{c.id}/assumir")
    panel.post(f"/demo/admin/conversas/{c.id}/responder", data={"text": "Oi Ana, aqui é a Bia da loja."})
    assert texts(bot)[-1] == "Oi Ana, aqui é a Bia da loja."
    assert WaMessage.query.filter_by(author="atendente").count() == 1
    panel.post(f"/demo/admin/conversas/{c.id}/devolver")
    assert conv().status == "robo"
    assert panel.get("/demo/admin/conversas/alerta").get_json() == {"attention": 0}


def test_settings_and_simulator(app, client, bot, monkeypatch, panel, tenant):
    assert panel.get("/demo/admin/atendimento-whatsapp").status_code == 200
    form = {"wa_phone_id": "2222", "enabled": "1", "max_attempts": "3", "keywords": "gerente", "greeting": "Fala{nome}!"}
    panel.post("/demo/admin/atendimento-whatsapp", data=form)
    db.session.refresh(tenant)
    saved = json.loads(tenant.wa_options)
    assert tenant.wa_phone_id == "2222" and saved["max_attempts"] == 3 and saved["greeting"] == "Fala{nome}!"
    assert saved["handoff"].startswith("Vou chamar")  # mensagem apagada volta ao padrão

    order_script(monkeypatch)
    assert panel.get("/demo/admin/conversas/testar").status_code == 200
    r = panel.post("/demo/admin/conversas/testar", json={"text": "quero uma paulista"}).get_json()
    assert r["ok"] and any("[Confirmar pedido]" in m["body"] for m in r["messages"])
    r = panel.post("/demo/admin/conversas/testar", json={"button": "confirmar"}).get_json()
    assert any("não foi gravado" in m["body"] for m in r["messages"]) and Order.query.count() == 0
    assert bot == []  # nada foi para a Meta


def test_staff_sees_conversations_but_not_settings(client, tenant):
    from tests.test_admin import login, make_admin

    staff = make_admin(tenant, username="caixa")
    staff.role = "funcionario"
    db.session.commit()
    login(client, username="caixa")
    assert client.get("/demo/admin/conversas").status_code == 200
    assert client.get("/demo/admin/atendimento-whatsapp").status_code == 403
