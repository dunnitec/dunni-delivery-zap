"""Mensagens e regras do robô do WhatsApp, editadas pelo dono em Configurações → Atendimento WhatsApp.

Ficam num JSON em Tenant.wa_options; o que o dono não mexeu usa o padrão (DEFAULTS). Nas mensagens, {nome}, {loja},
{numero}, {total}, {previsao}, {link} e {horario} são trocados pelos dados da conversa e do pedido.
"""
import json
import unicodedata

MESSAGES = {  # chave: (rótulo no painel, texto padrão)
    "greeting": ("Boas-vindas (o robô começa a primeira conversa assim)",
                 "Oi{nome}! Aqui é o atendimento da {loja}. Me diga o que você quer pedir que eu anoto para você."),
    "closed": ("Loja fechada",
               "Oi{nome}! A {loja} está fechada agora ({horario}). Quando abrirmos, é só mandar o seu pedido por aqui."),
    "handoff": ("Quando passa a conversa para a loja",
                "Vou chamar alguém da loja para continuar com você. É só um instante."),
    "order_received": ("Pedido recebido",
                       "Pedido nº {numero} recebido! Total: {total}. {previsao}\nAcompanhe por aqui: {link}"),
    "status_confirmado": ("Pedido confirmado pela loja", "Seu pedido nº {numero} foi confirmado e já está sendo preparado."),
    "status_saiu": ("Saiu para entrega", "Seu pedido nº {numero} saiu para entrega!"),
    "status_pronto": ("Pronto para retirar", "Seu pedido nº {numero} está pronto para retirar."),
    "status_cancelado": ("Pedido cancelado", "Seu pedido nº {numero} foi cancelado. Se tiver alguma dúvida, responda esta mensagem."),
}
DEFAULT_KEYWORDS = ("atendente, atendimento humano, falar com alguém, falar com uma pessoa, gerente, reclamação, "
                    "reclamar, cancelar o pedido, cancelar meu pedido, meu pedido não chegou, atrasado")
DEFAULTS = {
    "enabled": False,  # robô respondendo os clientes (desligado: as mensagens só aparecem no painel)
    "max_attempts": 2,  # tentativas sem entender o pedido antes de chamar a loja
    "keywords": DEFAULT_KEYWORDS,  # palavras que passam a conversa direto para a loja
    "audio_handoff": True,  # áudio passa para a loja (o robô ainda não ouve áudio)
    "notify_status": True,  # avisa o cliente pelo WhatsApp quando a loja confirma, despacha, deixa pronto ou cancela
    "style": "",  # instruções extras do dono sobre o jeito de falar
    **{key: text for key, (_, text) in MESSAGES.items()},
}
MAX_TEXT = 1000


def _plain(text):
    return unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().casefold()


def options(tenant):
    try:
        saved = json.loads(tenant.wa_options) if tenant.wa_options else {}
    except ValueError:
        saved = {}
    out = dict(DEFAULTS)
    out.update({k: v for k, v in saved.items() if k in DEFAULTS})
    try:
        out["max_attempts"] = min(5, max(1, int(out["max_attempts"])))
    except (TypeError, ValueError):
        out["max_attempts"] = DEFAULTS["max_attempts"]
    for key in MESSAGES:
        if not str(out.get(key) or "").strip():
            out[key] = DEFAULTS[key]
    return out


def keywords(opts):
    """Lista normalizada (sem acento e sem maiúsculas) das palavras que chamam a loja."""
    return [_plain(k).strip() for k in str(opts["keywords"]).split(",") if _plain(k).strip()]


def wants_person(text, opts):
    plain = " ".join(_plain(text).split())
    return any(k in plain for k in keywords(opts))


def from_form(form):
    """Lê o formulário do painel; caixas desmarcadas não vêm no formulário (= False)."""
    out = {
        "enabled": form.get("enabled") == "1",
        "audio_handoff": form.get("audio_handoff") == "1",
        "notify_status": form.get("notify_status") == "1",
        "keywords": " ".join((form.get("keywords") or "").split())[:MAX_TEXT],
        "style": (form.get("style") or "").strip()[:MAX_TEXT],
    }
    try:
        out["max_attempts"] = min(5, max(1, int(form.get("max_attempts") or DEFAULTS["max_attempts"])))
    except ValueError:
        out["max_attempts"] = DEFAULTS["max_attempts"]
    for key in MESSAGES:
        out[key] = (form.get(key) or "").strip()[:MAX_TEXT] or DEFAULTS[key]
    return out


def render(text, **values):
    """Troca {chave} pelos valores; chave desconhecida fica como está (o dono pode ter digitado chaves)."""
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text.strip()
