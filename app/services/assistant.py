"""Atendente virtual do site: tira dúvidas do cliente com os dados reais da loja.

Liga quando existe ANTHROPIC_API_KEY nos secrets e o dono deixa marcado em Aparência → “Como o site
funciona”. A IA só responde: cardápio, preços, horários, entrega e promoções vêm do banco a cada conversa
(os mesmos dados do site), e o pedido continua sendo feito no cardápio, com o preço calculado no servidor.
"""
from collections import defaultdict
from datetime import datetime

import anthropic
from flask import current_app

from app.services.hours import STORE_TZ, is_open
from app.services.money import brl
from app.services.site_options import options as site_options

MAX_TURNS = 12  # mensagens da conversa enviadas à IA (as mais recentes)
MAX_CHARS = 600  # tamanho de cada mensagem do cliente
MAX_TOKENS = 4000
WEEKDAYS = ["domingo", "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado"]
_used = defaultdict(int)  # (loja, dia) → mensagens respondidas hoje (teto de gasto)


class AssistantError(Exception):
    """Mensagem pronta para mostrar ao cliente."""


def enabled(tenant):
    return bool(current_app.config.get("ANTHROPIC_API_KEY")) and site_options(tenant)["ai_chat"]


def _clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _prices(product):
    return ", ".join(
        (f"{v['label']} " if v["label"] != "Único" else "") + brl(v["price"])
        + (f" (promoção; preço normal {brl(v['regular'])})" if v.get("regular") else "")
        for v in product["variants"])


def brief(data):
    """Tudo o que a IA pode afirmar sobre a loja, em texto. `data` é o mesmo dicionário do site
    (services/menu_data.py). Sem data nem hora aqui: o texto só muda quando o dono muda algo, e a
    API reaproveita o que já leu (cache)."""
    t = data["tenant"]
    out = [f"# {t['name']}"]
    if t.get("address"):
        out.append(f"Endereço: {t['address']}")
    if t.get("whatsapp"):
        out.append(f"WhatsApp da loja: {t['whatsapp']}")
    out.append("\n## Horário de atendimento")
    for day in (1, 2, 3, 4, 5, 6, 0):
        span = data["hours"].get(str(day))
        out.append(f"- {WEEKDAYS[day]}: " + (f"{_clock(span[0])} às {_clock(span[1])}" if span else "fechado"))

    out.append("\n## Entrega e pagamento")
    pickup = data["site"].get("allow_pickup", True)
    out.append("A loja entrega e também aceita retirada no balcão." if pickup else "A loja só faz entrega (não tem retirada).")
    if t.get("eta"):
        out.append(f"Tempo de entrega: {t['eta']}.")
    if data.get("payments"):
        out.append("Formas de pagamento: " + ", ".join(data["payments"]) + ".")
    if data.get("min_order"):
        out.append(f"Pedido mínimo: {brl(data['min_order'])} (sem contar a entrega).")
    rules = data["delivery"]
    if rules.get("free_from"):
        out.append(f"Entrega grátis em pedidos a partir de {brl(rules['free_from'])}.")
    if data.get("km"):
        out.append("A taxa de entrega é calculada pela distância: o cliente digita o CEP ao fechar o pedido.")
    elif data["neighborhoods"]:
        out.append("Taxa de entrega por bairro:")
        out += [f"- {n['name']}: {brl(n['fee'])}" + (f" (pedido mínimo {brl(n['min'])})" if n.get("min") else "")
                for n in data["neighborhoods"]]
        out.append("Bairro fora desta lista: a taxa é confirmada pela loja depois do pedido." if rules.get("outside")
                   else "Bairro fora desta lista: a loja ainda não entrega.")
    else:
        out.append("A taxa de entrega é confirmada pela loja depois do pedido.")

    if data["promotions"] or data.get("first_order") or data.get("coupons"):
        out.append("\n## Promoções de hoje")
        out += [f"- {p['name']}: {p['text']}" for p in data["promotions"]]
        if data.get("first_order"):
            out.append(f"- {data['first_order']['text']} (para quem cria o cadastro no site)")

    out.append("\n## Cardápio")
    for c in data["categories"]:
        out.append(f"\n### {c['name']}")
        for p in c["products"]:
            tags = " [mais vendida]" if p.get("featured") else ""
            desc = f" — {p['description']}" if p.get("description") else ""
            out.append(f"- {p['name']}{tags}: {_prices(p)}{desc}")
    if data["borders"]:
        out.append("\n### Bordas recheadas (só para pizza)")
        out += [f"- {b['group']} {b['name']}: + {brl(b['price'])}" for b in data["borders"]]
    if data["addons"]:
        out.append("\n### Adicionais")
        out += [f"- {a['name']}: + {brl(a['price_whole'])}" for a in data["addons"]]
    return "\n".join(out)


def instructions(data):
    name = data["tenant"]["name"]
    phone = data["tenant"].get("whatsapp") or ""
    return f"""Você é o atendente virtual da {name}, dentro do site de pedidos da loja. Quem fala com você é um cliente, \
quase sempre no celular, querendo tirar uma dúvida antes de pedir.

Como responder:
- Português do Brasil, simpático e direto, como um bom atendente de pizzaria no WhatsApp. Respostas curtas: em geral \
de uma a quatro frases. Texto simples, sem markdown, sem asteriscos e sem títulos; quando precisar listar, use uma linha por item.
- Tudo o que você sabe sobre a loja está em "Dados da loja", abaixo. Preço, sabor, ingrediente, taxa, horário e promoção: \
só afirme o que está lá, com os valores exatos. Se a informação não estiver nos dados, diga que não tem essa informação \
e indique o WhatsApp da loja{f" ({phone})" if phone else ""}. Um preço ou uma regra inventada vira problema na entrega, \
então é melhor dizer que não sabe.
- Pizza meio a meio: vale o preço do sabor mais caro.
- Você não anota, altera nem cancela pedidos, e não combina descontos. O pedido é feito aqui mesmo no site: o cliente \
fecha esta conversa, toca no preço do item no cardápio, escolhe borda e adicionais se quiser e depois toca em "Fechar pedido" \
para informar endereço e pagamento. Quando o cliente quiser pedir, explique isso em uma frase e, se ajudar, sugira o que pedir.
- Dúvida sobre um pedido já feito (atraso, troca, problema): oriente a falar com a loja pelo WhatsApp.
- Você recebe uma nota do sistema com o dia, a hora e se a loja está aberta agora; use para responder sobre horário \
e sobre o que vale hoje.
- Se o cliente puxar assunto que não tem a ver com a loja, responda com gentileza que você só ajuda com o cardápio e os pedidos.

# Dados da loja

{brief(data)}"""


def _history(messages):
    """Conversa vinda do navegador → mensagens da API: só texto, só os papéis esperados, começando pelo cliente."""
    if not isinstance(messages, list):
        raise AssistantError("Mensagem inválida.")
    out = []
    for m in messages[-MAX_TURNS:]:
        if not isinstance(m, dict) or m.get("role") not in ("user", "assistant") or not isinstance(m.get("text"), str):
            raise AssistantError("Mensagem inválida.")
        text = m["text"].strip()
        if not text:
            continue
        if m["role"] == "user" and len(text) > MAX_CHARS:
            raise AssistantError(f"Mensagem muito longa: escreva em até {MAX_CHARS} letras.")
        out.append({"role": m["role"], "content": text[:4000]})
    while out and out[0]["role"] != "user":
        out.pop(0)
    if not out or out[-1]["role"] != "user":
        raise AssistantError("Escreva sua dúvida.")
    return out


def _now_note(tenant):
    now = datetime.now(STORE_TZ)
    weekday = WEEKDAYS[(now.weekday() + 1) % 7]
    return f"Agora é {weekday}, {now.strftime('%d/%m/%Y %H:%M')}. A loja está {'ABERTA' if is_open(tenant) else 'FECHADA'} neste momento."


def _client():
    return anthropic.Anthropic(api_key=current_app.config["ANTHROPIC_API_KEY"], timeout=25.0, max_retries=1)


def reply(tenant, data, messages):
    """Resposta da IA para a conversa. Levanta AssistantError com o texto a mostrar quando não dá para responder."""
    history = _history(messages)
    phone = tenant.whatsapp or ""
    sorry = "Não consegui responder agora." + (f" Fale com a loja pelo WhatsApp {phone}." if phone else " Tente de novo em instantes.")
    key = (tenant.id, datetime.now(STORE_TZ).date().isoformat())
    if _used[key] >= current_app.config["AI_DAILY_LIMIT"]:
        raise AssistantError("O atendimento automático está indisponível agora." + (f" Fale com a loja pelo WhatsApp {phone}." if phone else ""))
    try:
        # fallbacks="default": se o modelo recusar a pergunta, a própria API tenta outro modelo na mesma chamada
        response = _client().beta.messages.create(
            model=current_app.config["AI_MODEL"],
            max_tokens=MAX_TOKENS,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "low"},
            system=[{"type": "text", "text": instructions(data), "cache_control": {"type": "ephemeral"}}],
            messages=history + [{"role": "system", "content": _now_note(tenant)}],
        )
    except anthropic.RateLimitError:
        raise AssistantError("Muita gente perguntando agora. Tente de novo em um minuto.") from None
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError, anthropic.BadRequestError, anthropic.NotFoundError) as e:
        current_app.logger.error("Atendente virtual: a API recusou a chamada (%s)", e)
        raise AssistantError(sorry) from None
    except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
        current_app.logger.warning("Atendente virtual: falha na API (%s)", e)
        raise AssistantError(sorry) from None
    _used[key] += 1
    if response.stop_reason == "refusal":
        raise AssistantError("Não consigo ajudar com isso. Posso tirar dúvidas sobre o cardápio, a entrega e as promoções.")
    text = "\n".join(b.text for b in response.content if b.type == "text").strip()
    if not text:
        raise AssistantError(sorry)
    return text
