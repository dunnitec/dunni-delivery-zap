"""Canal: API oficial do WhatsApp (Cloud API da Meta). Recebe pelo webhook (routes/whatsapp.py) e envia pela Graph API.

Variáveis (secrets do servidor): WA_ACCESS_TOKEN (token de sistema da Meta), WA_VERIFY_TOKEN (texto combinado no painel
da Meta para validar o webhook), WA_APP_SECRET (a Meta assina cada aviso com ele; em produção, sem ele, nenhum aviso é
aceito) e WA_GRAPH_VERSION. Cada loja guarda o "Phone number ID" do seu número em Tenant.wa_phone_id.
"""
import hashlib
import hmac

import requests
from flask import current_app

GRAPH = "https://graph.facebook.com"
TIMEOUT = 15
MAX_BODY = 4096
MAX_BUTTON_BODY = 1024


class SendError(Exception):
    """A Meta recusou ou não respondeu; a mensagem é mostrada no painel."""


def configured():
    return bool(current_app.config.get("WA_ACCESS_TOKEN"))


def verify_signature(raw, header):
    """Confere a assinatura X-Hub-Signature-256 do aviso. Sem o segredo configurado só aceita fora da produção."""
    secret = current_app.config.get("WA_APP_SECRET") or ""
    if not secret:
        return not current_app.config.get("PRODUCTION")
    expected = "sha256=" + hmac.new(secret.encode(), raw or b"", hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header or "")


def parse(payload):
    """Aviso da Meta → mensagens recebidas, já simplificadas. Avisos de status (entregue, lida) são ignorados."""
    events = []
    for entry in (payload or {}).get("entry") or []:
        for change in entry.get("changes") or []:
            value = change.get("value") or {}
            phone_id = str((value.get("metadata") or {}).get("phone_number_id") or "")
            names = {c.get("wa_id"): (c.get("profile") or {}).get("name") or "" for c in value.get("contacts") or []}
            for m in value.get("messages") or []:
                kind = m.get("type")
                ev = {"phone_id": phone_id, "wa_id": str(m.get("from") or ""), "name": names.get(m.get("from"), ""),
                      "id": m.get("id") or "", "kind": "other", "text": f"[{kind}]", "button": ""}
                if kind == "text":
                    ev.update(kind="text", text=(m.get("text") or {}).get("body", ""))
                elif kind == "interactive":
                    reply = (m.get("interactive") or {}).get("button_reply") or (m.get("interactive") or {}).get("list_reply") or {}
                    ev.update(kind="button", button=reply.get("id", ""), text=reply.get("title", ""))
                elif kind == "button":
                    ev.update(kind="button", button=(m.get("button") or {}).get("payload", ""), text=(m.get("button") or {}).get("text", ""))
                elif kind in ("audio", "voice"):
                    ev.update(kind="audio", text="[áudio]")
                elif kind == "image":
                    ev.update(kind="image", text=(m.get("image") or {}).get("caption") or "[foto]")
                elif kind == "location":
                    loc = m.get("location") or {}
                    ev.update(kind="location", text="[localização] " + " ".join(
                        str(loc.get(k)) for k in ("name", "address", "latitude", "longitude") if loc.get(k)))
                if ev["wa_id"]:
                    events.append(ev)
    return events


def _post(phone_id, body):
    if not configured() or not phone_id:
        raise SendError("o WhatsApp ainda não está configurado nesta loja")
    version = current_app.config.get("WA_GRAPH_VERSION") or "v23.0"
    try:
        r = requests.post(f"{GRAPH}/{version}/{phone_id}/messages", json=body, timeout=TIMEOUT,
                          headers={"Authorization": f"Bearer {current_app.config['WA_ACCESS_TOKEN']}"})
    except requests.RequestException as e:
        raise SendError(f"sem resposta da Meta ({e.__class__.__name__})") from None
    if r.status_code >= 400:
        try:
            detail = (r.json().get("error") or {}).get("message") or r.text
        except ValueError:
            detail = r.text
        raise SendError(f"Meta respondeu {r.status_code}: {str(detail)[:200]}")
    try:
        return ((r.json().get("messages") or [{}])[0]).get("id")
    except ValueError:
        return None


def send_text(phone_id, to, text):
    return _post(phone_id, {"messaging_product": "whatsapp", "recipient_type": "individual", "to": to,
                            "type": "text", "text": {"preview_url": True, "body": text[:MAX_BODY]}})


def send_buttons(phone_id, to, text, buttons):
    """Mensagem com até 3 botões de resposta: buttons = [(id, título até 20 letras)]."""
    return _post(phone_id, {
        "messaging_product": "whatsapp", "recipient_type": "individual", "to": to, "type": "interactive",
        "interactive": {"type": "button", "body": {"text": text[:MAX_BUTTON_BODY]},
                        "action": {"buttons": [{"type": "reply", "reply": {"id": bid, "title": title[:20]}}
                                               for bid, title in buttons[:3]]}},
    })
