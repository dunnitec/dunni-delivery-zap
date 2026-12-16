"""Atendimento pelo WhatsApp: recebe cada mensagem do cliente, decide quem responde (robô ou loja) e grava o pedido
quando o cliente confirma o resumo.

Regras que não dependem da IA ficam aqui, em código:
- conversa com a loja (status "atendente"): o robô fica quieto; a loja responde pelo painel (ou pelo app do celular);
- palavra da lista do dono, áudio (até o robô ouvir) ou N tentativas sem entender: passa para a loja e acende o alerta;
- loja fechada: manda a mensagem de fechado (uma vez por dia) e não chama a IA;
- o pedido só é gravado pelo botão "Confirmar" do resumo, com place_order (as mesmas regras e preços do site).
Conversa de teste do painel (wa_id "sim-…") passa por tudo isso, sem mandar nada à Meta e sem gravar o pedido.
"""
import json
import threading
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal

from flask import current_app

from app.extensions import db
from app.models import Tenant, WaConversation, WaMessage, utcnow
from app.services import mercadopago, wa_agent, wa_cloud
from app.services.delivery import find_hood, free_delivery, outside_allowed
from app.services.geo import cep_digits, km_on, quote
from app.services.hours import STORE_TZ, is_open, status_text
from app.services.menu_data import data_from_db
from app.services.money import brl
from app.services.order_create import place_order
from app.services.pix import for_order
from app.services.pricing import OrderError, price_item
from app.services.promotions import apply_drinks
from app.services.promotions import running as running_promos
from app.services.site_options import options as site_options
from app.services.wa_options import options as wa_options
from app.services.wa_options import render, wants_person

CONFIRM, FIX = "confirmar", "corrigir"
BUTTONS = [(CONFIRM, "Confirmar pedido"), (FIX, "Corrigir")]
WINDOW = timedelta(hours=24)  # depois disso a Meta só aceita mensagem aprovada (modelo)
HISTORY = 20  # mensagens de texto da conversa guardadas para a IA
NO_ASSETS = {"logo": "", "banners": [], "fundo": ""}
_locks = defaultdict(threading.Lock)  # uma mensagem por vez em cada conversa (neste processo)


class FlowError(ValueError):
    """Ação do painel que não dá para fazer; a mensagem é mostrada a quem atende."""


# ---------- estado da conversa ----------

def state(conv):
    try:
        saved = json.loads(conv.state_json) if conv.state_json else {}
    except ValueError:
        saved = {}
    st = {"cart": [], "delivery": None, "payment": None, "name": "", "fails": 0, "history": [], "summary": False,
          "closed_day": ""}
    st.update({k: v for k, v in saved.items() if k in st})
    return st


def save_state(conv, st):
    st["history"] = st["history"][-HISTORY:]
    conv.state_json = json.dumps(st, ensure_ascii=False, default=str)


def window_open(conv):
    return bool(conv.last_in_at) and utcnow() - conv.last_in_at < WINDOW


def _first_name(conv, st):
    return (st.get("name") or conv.name or "").split(" ")[0]


# ---------- mensagens ----------

def _log(conv, direction, author, body, kind="text", wa_message_id=None):
    db.session.add(WaMessage(conversation_id=conv.id, direction=direction, author=author, kind=kind,
                             body=(body or "")[:4000], wa_message_id=wa_message_id))
    conv.last_message_at = utcnow()


def _alert(conv, reason):
    conv.attention, conv.attention_reason, conv.attention_at = True, reason[:200], utcnow()


def say(tenant, conv, text, buttons=None, author="robo"):
    """Manda uma mensagem ao cliente (ou só grava, na conversa de teste). False se a Meta recusou."""
    text = (text or "").strip()
    if not text:
        return True
    if not conv.simulated:
        try:
            if buttons:
                wa_cloud.send_buttons(tenant.wa_phone_id, conv.wa_id, text, buttons)
            else:
                wa_cloud.send_text(tenant.wa_phone_id, conv.wa_id, text)
        except wa_cloud.SendError as e:
            _log(conv, "out", "sistema", f"Mensagem não enviada: {e}")
            _alert(conv, "Uma mensagem para o cliente não foi enviada. Responda pelo app do celular.")
            db.session.commit()
            return False
    _log(conv, "out", author, text + ("\n" + " ".join(f"[{t}]" for _, t in buttons) if buttons else ""),
         kind="button" if buttons else "text")
    db.session.commit()
    return True


def handoff(tenant, conv, reason, tell_customer=True):
    """Passa a conversa para a loja e acende o alerta no painel."""
    was_robot = conv.status != "atendente"
    conv.status = "atendente"
    _alert(conv, reason)
    _log(conv, "out", "sistema", f"Passou para a loja: {reason}")
    db.session.commit()
    if tell_customer and was_robot:
        say(tenant, conv, wa_options(tenant)["handoff"])


def take(conv, admin):
    conv.status, conv.attention = "atendente", False
    _log(conv, "out", "sistema", f"{admin.username} assumiu a conversa")
    db.session.commit()


def release(conv, admin):
    st = state(conv)
    st["fails"] = 0
    save_state(conv, st)
    conv.status, conv.attention = "robo", False
    _log(conv, "out", "sistema", f"{admin.username} devolveu a conversa ao robô")
    db.session.commit()


def resolve(conv):
    conv.attention = False
    db.session.commit()


def staff_reply(tenant, conv, text, admin):
    text = (text or "").strip()[:4000]
    if not text:
        raise FlowError("Escreva a mensagem.")
    if not conv.simulated and not window_open(conv):
        raise FlowError("Já passaram 24 horas desde a última mensagem do cliente: o WhatsApp só deixa a loja escrever "
                        "por uma mensagem aprovada. Fale pelo app do celular.")
    conv.status, conv.attention = "atendente", False
    if not say(tenant, conv, text, author="atendente"):
        raise FlowError("O WhatsApp não aceitou a mensagem. Tente de novo ou responda pelo app do celular.")
    st = state(conv)
    st["history"].append({"role": "assistant", "text": f"(atendente da loja) {text}"})
    save_state(conv, st)
    db.session.commit()


# ---------- entrada ----------

def conversation(tenant, wa_id, name=""):
    conv = WaConversation.query.filter_by(tenant_id=tenant.id, wa_id=wa_id).first()
    if not conv:
        conv = WaConversation(tenant_id=tenant.id, wa_id=wa_id)
        db.session.add(conv)
    if name:
        conv.name = name[:120]
    db.session.flush()
    return conv


def inbound(tenant, ev):
    """Uma mensagem do cliente (ev vem de wa_cloud.parse ou da conversa de teste do painel)."""
    if ev.get("id") and WaMessage.query.filter_by(wa_message_id=ev["id"]).first():
        return  # a Meta mandou o mesmo aviso de novo
    with _locks[(tenant.id, ev["wa_id"])]:
        conv = conversation(tenant, ev["wa_id"], ev.get("name") or "")
        _log(conv, "in", "cliente", ev.get("text") or "", kind=ev.get("kind") or "text", wa_message_id=ev.get("id") or None)
        conv.last_in_at = utcnow()
        db.session.commit()
        if conv.status == "atendente":  # a loja está atendendo: o robô fica quieto e o painel avisa
            _alert(conv, "Mensagem nova do cliente")
            db.session.commit()
            return
        opts = wa_options(tenant)
        if not opts["enabled"] and not conv.simulated:
            return  # robô desligado: a mensagem só aparece no painel
        _respond(tenant, conv, state(conv), ev, opts)


def _respond(tenant, conv, st, ev, opts):
    kind, text = ev.get("kind") or "text", (ev.get("text") or "").strip()
    if kind == "button" and ev.get("button") == CONFIRM:
        return _confirm(tenant, conv, st, opts, ev)
    if kind == "button" and ev.get("button") == FIX:
        st["summary"] = False
        text = "Quero corrigir o pedido."
    if kind == "audio":
        if opts["audio_handoff"]:
            return handoff(tenant, conv, "Cliente mandou áudio (o robô ainda não ouve áudio)")
        say(tenant, conv, "Ainda não consigo ouvir áudio. Pode me escrever o que você quer?")
        return
    if kind in ("image", "other") or not text:
        say(tenant, conv, "Por aqui eu só consigo ler mensagens de texto. Pode me escrever o que você quer?")
        return
    if wants_person(text, opts):
        return handoff(tenant, conv, f"Cliente pediu: “{text[:120]}”")
    if not is_open(tenant):
        today = datetime.now(STORE_TZ).date().isoformat()
        if st["closed_day"] != today:
            st["closed_day"] = today
            save_state(conv, st)
            say(tenant, conv, render(opts["closed"], nome=_name_part(conv, st), loja=tenant.name,
                                     horario=status_text(tenant)))
        return
    if not wa_agent.enabled():
        return handoff(tenant, conv, "O robô está sem a chave da IA configurada")
    if not wa_agent.within_limit(tenant):
        return handoff(tenant, conv, "O robô chegou ao limite de mensagens do dia")

    st["history"].append({"role": "user", "text": text[:1000]})
    data = data_from_db(tenant, order_url="", assets=NO_ASSETS)
    tools = Tools(tenant, conv, st, data)
    try:
        texts = wa_agent.turn(tenant, wa_agent.system(data, opts), st["history"], note(tenant, conv, st), tools.run)
    except wa_agent.AgentError as e:
        save_state(conv, st)
        db.session.commit()
        return handoff(tenant, conv, f"O robô não conseguiu responder: {e}")
    for t in texts:
        say(tenant, conv, t)
        st["history"].append({"role": "assistant", "text": t})
    if tools.summary:
        _send_summary(tenant, conv, tools.summary)
        st["history"].append({"role": "assistant", "text": "[resumo enviado, com os botões Confirmar e Corrigir]\n" + tools.summary})
    save_state(conv, st)
    db.session.commit()
    if tools.handoff_reason:
        handoff(tenant, conv, tools.handoff_reason, tell_customer=not texts)
    elif st["fails"] >= opts["max_attempts"]:
        handoff(tenant, conv, "O robô não entendeu o pedido depois de várias tentativas")


def _name_part(conv, st):
    first = _first_name(conv, st)
    return f", {first}" if first else ""


def _send_summary(tenant, conv, summary):
    if len(summary) <= wa_cloud.MAX_BUTTON_BODY - 30:
        say(tenant, conv, summary + "\n\nEstá tudo certo?", buttons=BUTTONS)
    else:  # resumo grande: o texto vai antes e os botões numa mensagem curta
        say(tenant, conv, summary)
        say(tenant, conv, "Está tudo certo?", buttons=BUTTONS)


def note(tenant, conv, st):
    now = datetime.now(STORE_TZ)
    lines = [f"Agora: {now.strftime('%d/%m/%Y %H:%M')}. A loja está {'ABERTA' if is_open(tenant) else 'FECHADA'}.",
             f"Nome do cliente: {st.get('name') or conv.name or 'não informado'}."]
    if st["cart"]:
        lines.append("Carrinho: " + "; ".join(f"{i}) {it['title']} = {brl(Decimal(it['total']))}" for i, it in enumerate(st["cart"], 1)))
    else:
        lines.append("Carrinho: vazio.")
    d = st.get("delivery")
    lines.append("Entrega: " + (d["text"] if d else "ainda não definida."))
    p = st.get("payment")
    lines.append("Pagamento: " + (p["text"] if p else "ainda não definido."))
    if st.get("summary"):
        lines.append("O resumo já foi enviado: o cliente precisa tocar em Confirmar pedido (ou Corrigir).")
    return "\n".join(lines)


# ---------- ferramentas da IA ----------

def _line_title(line):
    title = f"{line['quantity']}x {line['product_names']}"
    if line["variant_label"] and line["variant_label"] != "Único":
        title += f" ({line['variant_label']})"
    extras = [f"borda {line['border_name']}" if line["border_name"] else "", line["addon_names"], line["extras"],
              f"obs.: {line['notes']}" if line["notes"] else ""]
    return title + "".join(f", {e}" for e in extras if e)


def delivery_fee(tenant, d, subtotal):
    """(taxa ou None = a combinar, erro ou None) com as mesmas regras de place_order."""
    if d["mode"] == "retirada":
        return Decimal("0"), None
    if km_on(tenant):
        q = quote(tenant, cep_digits(d.get("cep")) or "", d.get("street", ""), d.get("neighborhood", ""), d.get("number", ""))
        if q["status"] == "far":
            km = f"{Decimal(str(q['km'])):.1f}".replace(".", ",")
            return None, f"Este endereço fica a cerca de {km} km, longe demais para entrega. Pode ser retirada na loja."
        fee = q["fee"] if q["status"] == "ok" else None
    else:
        hood = find_hood(tenant.id, d.get("neighborhood", ""))
        if not hood and not outside_allowed(tenant):
            return None, "A loja ainda não entrega neste bairro."
        if hood and hood.min_order and subtotal and subtotal < hood.min_order:
            return None, f"Para {hood.name} o pedido mínimo é de {brl(hood.min_order)} (sem a entrega)."
        fee = Decimal(str(hood.fee)) if hood else None
    if fee is not None and free_delivery(tenant, subtotal):
        fee = Decimal("0")
    return fee, None


class Tools:
    """Executa as ferramentas que a IA chama, sobre o estado da conversa."""

    def __init__(self, tenant, conv, st, data):
        self.tenant, self.conv, self.st, self.data = tenant, conv, st, data
        self.summary, self.handoff_reason = "", ""

    def run(self, name, args):
        handler = getattr(self, "t_" + name, None)
        if not handler:
            return "Ferramenta desconhecida.", True, False
        try:
            return handler(args)
        except OrderError as e:
            self.st["fails"] += 1
            return f"Não deu: {e}", True, False
        except (TypeError, ValueError, KeyError):
            self.st["fails"] += 1
            return "Dados da ferramenta inválidos. Confira os códigos no cardápio.", True, False

    def _cart_text(self):
        if not self.st["cart"]:
            return "Carrinho vazio."
        subtotal = sum(Decimal(it["total"]) for it in self.st["cart"])
        return "Carrinho: " + "; ".join(f"{i}) {it['title']} = {brl(Decimal(it['total']))}"
                                         for i, it in enumerate(self.st["cart"], 1)) + f". Subtotal: {brl(subtotal)}."

    def t_adicionar_item(self, a):
        raw = {"category_id": int(a["categoria_id"]), "variant": str(a.get("tamanho") or ""),
               "flavors": [int(x) for x in a.get("sabores") or []],
               "border_id": int(a["borda_id"]) if a.get("borda_id") else None,
               "addons": [{"id": int(x["id"]), "qty": int(x.get("quantidade") or 1)} for x in a.get("adicionais") or []],
               "picks": [str(x) for x in a.get("complementos") or []],
               "quantity": int(a.get("quantidade") or 1), "notes": str(a.get("observacao") or "")[:200]}
        line = price_item(self.tenant, raw)
        total = line["unit_price"] * line["quantity"]
        self.st["cart"].append({"raw": raw, "title": _line_title(line), "total": str(total)})
        self.st["fails"], self.st["summary"] = 0, False
        return f"Item {len(self.st['cart'])} adicionado: {_line_title(line)} = {brl(total)}. {self._cart_text()}", False, False

    def t_remover_item(self, a):
        n = int(a["numero"])
        if not 1 <= n <= len(self.st["cart"]):
            return "Não existe item com esse número no carrinho.", True, False
        gone = self.st["cart"].pop(n - 1)
        self.st["summary"] = False
        return f"Removido: {gone['title']}. {self._cart_text()}", False, False

    def t_definir_entrega(self, a):
        mode = a.get("modo")
        if mode == "retirada":
            if not site_options(self.tenant)["allow_pickup"]:
                return "Esta loja só faz entrega: peça o endereço.", True, False
            self.st["delivery"] = {"mode": "retirada", "text": "retirada na loja"}
            self.st["summary"] = False
            return "Retirada na loja anotada.", False, False
        if mode != "entrega":
            return "Modo deve ser entrega ou retirada.", True, False
        d = {"mode": "entrega", "street": str(a.get("rua") or "").strip()[:200], "number": str(a.get("numero") or "").strip()[:20],
             "neighborhood": str(a.get("bairro") or "").strip()[:120], "complement": str(a.get("complemento") or "").strip()[:120],
             "reference": str(a.get("referencia") or "").strip()[:200], "cep": str(a.get("cep") or "").strip()[:9]}
        if not d["street"] or not d["number"]:
            return "Falta a rua ou o número da casa: pergunte ao cliente.", True, False
        if not km_on(self.tenant) and not d["neighborhood"]:
            return "Falta o bairro: pergunte ao cliente.", True, False
        subtotal = sum((Decimal(it["total"]) for it in self.st["cart"]), Decimal("0"))
        fee, error = delivery_fee(self.tenant, d, subtotal)
        if error:
            hoods = [n["name"] for n in self.data["neighborhoods"]]
            return error + (f" Bairros atendidos: {', '.join(hoods)}." if hoods and not km_on(self.tenant) else ""), True, False
        where = f"{d['street']}, {d['number']}" + (f" - {d['neighborhood']}" if d["neighborhood"] else "")
        d["text"] = f"entrega em {where}, taxa " + (brl(fee) if fee is not None else "a combinar com a loja")
        self.st["delivery"] = d
        self.st["summary"] = False
        return f"Entrega anotada: {d['text']}.", False, False

    def t_definir_pagamento(self, a):
        accepted = [x.strip() for x in (self.tenant.accepted_payments or "Dinheiro,Pix,Débito,Crédito").split(",") if x.strip()]
        wanted = str(a.get("forma") or "").strip().casefold()
        method = next((x for x in accepted if x.casefold() == wanted or wanted in x.casefold()), None)
        if not method:
            return f"Forma não aceita. A loja aceita: {', '.join(accepted)}.", True, False
        change = a.get("troco_para") if method == "Dinheiro" else None
        change = Decimal(str(change)).quantize(Decimal("0.01")) if change else None
        self.st["payment"] = {"method": method, "change_for": str(change) if change else None,
                              "text": method + (f" (troco para {brl(change)})" if change else "")}
        self.st["summary"] = False
        return f"Pagamento anotado: {self.st['payment']['text']}.", False, False

    def t_definir_nome(self, a):
        self.st["name"] = str(a.get("nome") or "").strip()[:120]
        return f"Nome anotado: {self.st['name']}.", False, False

    def t_mostrar_resumo(self, a):
        missing = [w for w, ok in (("itens", self.st["cart"]), ("entrega ou retirada", self.st["delivery"]),
                                   ("forma de pagamento", self.st["payment"])) if not ok]
        if missing:
            return "Ainda falta: " + ", ".join(missing) + ".", True, False
        totals = preview(self.tenant, self.st)
        if totals["error"]:
            return totals["error"], True, False
        self.summary = totals["text"]
        self.st["summary"], self.st["fails"] = True, 0
        return "Resumo enviado ao cliente com os botões. Não escreva mais nada agora.", False, True

    def t_chamar_atendente(self, a):
        self.handoff_reason = "Robô: " + (str(a.get("motivo") or "").strip()[:150] or "pediu ajuda da loja")
        return "A loja foi avisada e vai assumir a conversa.", False, True


def preview(tenant, st):
    """Resumo com os preços de agora (os mesmos de place_order para pedido sem cupom). error = motivo para não fechar."""
    try:
        lines = apply_drinks(running_promos(tenant), [price_item(tenant, it["raw"]) for it in st["cart"]])
    except OrderError as e:
        return {"error": f"Um item do carrinho mudou: {e} Monte o item de novo.", "text": "", "total": None}
    subtotal = sum((line["line_total"] for line in lines), Decimal("0"))
    if tenant.min_order and subtotal < tenant.min_order:
        return {"error": f"O pedido mínimo é de {brl(tenant.min_order)} (sem a entrega).", "text": "", "total": None}
    d, p = st["delivery"], st["payment"]
    fee, error = delivery_fee(tenant, d, subtotal)
    if error:
        return {"error": error, "text": "", "total": None}
    total = subtotal + (fee or Decimal("0"))
    out = ["*Resumo do pedido*"] + [f"{_line_title(line)} — {brl(line['line_total'])}" for line in lines]
    out.append(f"Subtotal: {brl(subtotal)}")
    if d["mode"] == "entrega":
        out.append("Entrega: " + (brl(fee) if fee is not None else "a combinar com a loja"))
        out.append(f"Endereço: {d['street']}, {d['number']}" + (f" - {d['neighborhood']}" if d.get("neighborhood") else "")
                   + (f" ({d['complement']})" if d.get("complement") else ""))
    else:
        out.append("Retirada na loja")
    out.append(f"*Total: {brl(total)}*" + (" + entrega" if fee is None and d["mode"] == "entrega" else ""))
    out.append(f"Pagamento: {p['text']}")
    return {"error": None, "text": "\n".join(out), "total": total}


def _payload(conv, st, ev):
    d, p = st["delivery"], st["payment"]
    payload = {"client_ref": f"wa-{ev.get('id') or utcnow().timestamp()}"[:40], "items": [it["raw"] for it in st["cart"]],
               "customer_name": st.get("name") or conv.name or "Cliente WhatsApp", "customer_phone": "+" + conv.wa_id,
               "withdraw": d["mode"] == "retirada", "payment_method": p["method"], "change_for": p.get("change_for")}
    if d["mode"] == "entrega":
        payload.update(street=d["street"], number=d["number"], neighborhood=d.get("neighborhood", ""),
                       complement=d.get("complement", ""), reference=d.get("reference", ""), cep=d.get("cep", ""))
    return payload


def _confirm(tenant, conv, st, opts, ev):
    if not st["summary"] or not st["cart"]:
        say(tenant, conv, "Vamos montar o pedido primeiro: me diga o que você quer.")
        return
    if conv.simulated:  # teste do painel: mostra o que aconteceria, sem gravar
        totals = preview(tenant, st)
        say(tenant, conv, "(Teste do painel: o pedido não foi gravado.) "
            + (f"Total: {brl(totals['total'])}." if totals["total"] is not None else totals["error"]))
        st.update(cart=[], summary=False, fails=0)
        save_state(conv, st)
        db.session.commit()
        return
    try:
        order, fee = place_order(tenant, _payload(conv, st, ev), channel="whatsapp")
    except OrderError as e:
        st["summary"] = False
        st["fails"] += 1
        save_state(conv, st)
        db.session.commit()
        say(tenant, conv, f"Não consegui fechar o pedido: {e} Me diga o que quer mudar.")
        if st["fails"] >= opts["max_attempts"]:
            handoff(tenant, conv, f"O pedido não fechou: {e}")
        return
    conv.order_id = order.id
    base = (ev.get("base_url") or "").rstrip("/")
    pix_now = order.payment_method == "Pix" and (fee is not None or not order.delivery)
    if pix_now and order.total > 0 and mercadopago.enabled() and base:
        try:  # cobrança única no Mercado Pago, confirmada sozinha; se falhar, vale o Pix da chave da loja
            hook = f"{base}/{tenant.slug}/api/pix/aviso"
            mercadopago.create_charge(tenant, order, hook if hook.startswith("https://") or "localhost" in hook
                                      else "https://" + hook.split("://", 1)[-1])
        except mercadopago.ChargeError as e:
            current_app.logger.error("Pix automático do pedido %s (WhatsApp): %s", order.id, e)
    link = f"{base}/{tenant.slug}/pedido/{order.track_token}" if base else ""
    label = "Previsão de entrega" if order.delivery else "Pronto para retirar"
    say(tenant, conv, render(opts["order_received"], numero=order.ticket, total=brl(order.total),
                             previsao=f"{label}: {order.eta_text()}." if order.eta_text() else "", link=link,
                             nome=_name_part(conv, st), loja=tenant.name))
    pix = for_order(tenant, order) if pix_now else None
    if pix:
        say(tenant, conv, "Para pagar com Pix, copie o código da próxima mensagem e cole no app do banco (Pix copia e cola).")
        say(tenant, conv, pix["code"])
    st.update(cart=[], summary=False, fails=0)
    st["history"].append({"role": "assistant", "text": f"[pedido nº {order.ticket} gravado, total {brl(order.total)}]"})
    save_state(conv, st)
    db.session.commit()


# ---------- avisos de status e processamento em segundo plano ----------

STATUS_MESSAGES = {"confirmado": "status_confirmado", "saiu": "status_saiu", "pronto": "status_pronto",
                   "cancelado": "status_cancelado"}


def notify_status(tenant, order, status):
    """Avisa pelo WhatsApp o cliente que fez o pedido com o robô (dentro da janela de 24 h da Meta)."""
    try:
        if order.channel != "whatsapp" or status not in STATUS_MESSAGES:
            return
        opts = wa_options(tenant)
        conv = WaConversation.query.filter_by(tenant_id=tenant.id, order_id=order.id).first()
        if not opts["notify_status"] or not conv or conv.simulated or not window_open(conv):
            return
        say(tenant, conv, render(opts[STATUS_MESSAGES[status]], numero=order.ticket, loja=tenant.name,
                                 total=brl(order.total), nome=_name_part(conv, state(conv))))
    except Exception:  # aviso ao cliente nunca derruba a tela do painel
        current_app.logger.exception("Aviso de status pelo WhatsApp do pedido %s", order.id)


def dispatch(app, tenant_id, ev):
    """Trata a mensagem fora do pedido HTTP da Meta (ela espera resposta em poucos segundos)."""
    def handle():
        try:
            tenant = db.session.get(Tenant, tenant_id)
            if tenant:
                inbound(tenant, ev)
        except Exception:
            app.logger.exception("Robô do WhatsApp: erro ao tratar a mensagem %s", ev.get("id"))
            db.session.rollback()

    def work():
        with app.app_context():
            try:
                handle()
            finally:
                db.session.remove()

    if app.config.get("WA_SYNC") or app.testing:
        handle()  # testes: na mesma sessão do pedido
    else:
        threading.Thread(target=work, daemon=True).start()
