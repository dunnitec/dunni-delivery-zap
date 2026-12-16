"""Cérebro do robô do WhatsApp: a IA entende o cliente e usa ferramentas para montar o pedido.

A IA nunca calcula preço nem grava pedido: cada ferramenta é executada pelo sistema (services/wa_flow.py), que confere
no cardápio com as mesmas funções do site (pricing.price_item) e devolve o resultado para a IA. O pedido só é gravado
quando o cliente toca em "Confirmar" no resumo que o sistema manda.

Usa a mesma chave da Anthropic do atendente do site (ANTHROPIC_API_KEY) e o modelo de AI_MODEL.
"""
from collections import defaultdict
from datetime import datetime

import anthropic
from flask import current_app

from app.services.assistant import brief
from app.services.hours import STORE_TZ
from app.services.money import brl

MAX_TOKENS = 4000
MAX_STEPS = 8  # idas e voltas com as ferramentas para uma mensagem do cliente
_used = defaultdict(int)  # (loja, dia) → mensagens respondidas hoje (teto de gasto)
KIND_WORDS = {"pizza": "pizza", "doce": "pizza doce", "lanche": "lanche/porção", "montar": "monte o seu",
              "bebida": "bebida", "metro": "combo de preço fixo"}

TOOLS = [
    {"name": "adicionar_item",
     "description": "Põe um item no carrinho. O sistema confere no cardápio e devolve o preço certo, ou o motivo de não aceitar.",
     "input_schema": {"type": "object", "properties": {
         "categoria_id": {"type": "integer", "description": "código da categoria"},
         "tamanho": {"type": "string", "description": "nome do tamanho exatamente como no cardápio; tamanho único: Único"},
         "sabores": {"type": "array", "items": {"type": "integer"},
                     "description": "códigos dos sabores; meio a meio = 2 ou mais sabores no mesmo item"},
         "borda_id": {"type": "integer", "description": "código da borda; 0 = sem borda"},
         "adicionais": {"type": "array", "items": {"type": "object", "properties": {
             "id": {"type": "integer"}, "quantidade": {"type": "integer"}}, "required": ["id", "quantidade"]}},
         "complementos": {"type": "array", "items": {"type": "string"},
                          "description": "monte o seu: nomes dos complementos grátis, como no cardápio"},
         "quantidade": {"type": "integer", "description": "unidades iguais deste item (padrão 1)"},
         "observacao": {"type": "string", "description": "ex.: sem cebola"}},
         "required": ["categoria_id", "tamanho", "sabores"]}},
    {"name": "remover_item", "description": "Tira um item do carrinho pelo número dele na lista do carrinho.",
     "input_schema": {"type": "object", "properties": {"numero": {"type": "integer"}}, "required": ["numero"]}},
    {"name": "definir_entrega",
     "description": "Entrega (com o endereço) ou retirada na loja. Devolve a taxa de entrega ou o motivo de não atender.",
     "input_schema": {"type": "object", "properties": {
         "modo": {"type": "string", "enum": ["entrega", "retirada"]},
         "rua": {"type": "string"}, "numero": {"type": "string"}, "bairro": {"type": "string"},
         "complemento": {"type": "string"}, "referencia": {"type": "string"}, "cep": {"type": "string"}},
         "required": ["modo"]}},
    {"name": "definir_pagamento", "description": "Forma de pagamento do pedido.",
     "input_schema": {"type": "object", "properties": {
         "forma": {"type": "string", "description": "uma das formas aceitas pela loja"},
         "troco_para": {"type": "number", "description": "só dinheiro: valor da nota para o troco; 0 = sem troco"}},
         "required": ["forma"]}},
    {"name": "definir_nome", "description": "Nome do cliente para o pedido.",
     "input_schema": {"type": "object", "properties": {"nome": {"type": "string"}}, "required": ["nome"]}},
    {"name": "mostrar_resumo",
     "description": "Manda ao cliente o resumo com o total e os botões Confirmar e Corrigir. Use quando tiver itens, entrega e pagamento.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "chamar_atendente", "description": "Passa a conversa para uma pessoa da loja e avisa o painel.",
     "input_schema": {"type": "object", "properties": {
         "motivo": {"type": "string", "description": "frase curta para a loja: por que precisa de uma pessoa"}},
         "required": ["motivo"]}},
]


class AgentError(Exception):
    """A IA não conseguiu responder; a conversa passa para a loja."""


def enabled():
    return bool(current_app.config.get("ANTHROPIC_API_KEY"))


def within_limit(tenant):
    key = (tenant.id, datetime.now(STORE_TZ).date().isoformat())
    return _used[key] < current_app.config.get("WA_AI_DAILY_LIMIT", 1500)


def _count(tenant):
    _used[(tenant.id, datetime.now(STORE_TZ).date().isoformat())] += 1


def catalog(data):
    """Cardápio com os códigos que as ferramentas usam."""
    out = ["## Cardápio com códigos (use os códigos nas ferramentas)"]
    for c in data["categories"]:
        out.append(f"\n### [categoria {c['id']}] {c['name']} — {KIND_WORDS.get(c['kind'], c['kind'])}")
        if c.get("picks"):
            out.append(f"Complementos grátis ({c['picks'].get('label', 'complementos')}, o tamanho diz quantos): "
                       + ", ".join(c["picks"].get("options") or []))
        if c.get("mix"):
            out.append("Aceita meio a meio com sabores das categorias: " + ", ".join(c["mix"]))
        if c.get("combo"):
            out.append("Combo: os sabores vêm das categorias " + ", ".join(c["combo"].get("sources") or [])
                       + "; passe os códigos desses sabores em `sabores`.")
        if c.get("allows_addons"):
            out.append("Aceita adicionais.")
        for p in c["products"]:
            sizes = "; ".join(
                f"{v['label']} {brl(v['price'])}"
                + (f" (até {v['max_flavors']} sabores)" if c["kind"] in ("pizza", "doce") and v["max_flavors"] > 1 else "")
                + (f" ({v['max_flavors']} complementos grátis)" if c["kind"] == "montar" else "")
                for v in p["variants"])
            extra = (" — não aceita borda" if p.get("no_border") else "") + (f" — {p['description']}" if p.get("description") else "")
            out.append(f"- [sabor {p['id']}] {p['name']}: {sizes}{extra}")
    if data["borders"]:
        out.append("\n### Bordas (só pizza)")
        out += [f"- [borda {b['id']}] {b['group']} {b['name']}: + {brl(b['price'])}" for b in data["borders"]]
    if data["addons"]:
        out.append("\n### Adicionais")
        out += [f"- [adicional {a['id']}] {a['name']}: + {brl(a['price_whole'])} (em pizza pequena: {brl(a['price_half'])})"
                for a in data["addons"]]
    return "\n".join(out)


def system(data, opts):
    name = data["tenant"]["name"]
    store = brief(data).split("\n## Cardápio")[0]  # horários, entrega, pagamento e promoções (o cardápio vai com códigos)
    style = f"\nJeito de falar pedido pela loja: {opts['style']}" if opts.get("style") else ""
    return f"""Você é o atendente da {name} no WhatsApp. Seu trabalho é anotar pedidos e tirar dúvidas, usando só os dados abaixo.

Como atender:
- Português do Brasil, simpático e direto, frases curtas, como um bom atendente de delivery no WhatsApp. Texto simples: \
no máximo *negrito* com asteriscos, sem títulos e sem listas longas.
- Na primeira resposta da conversa, comece com a saudação da loja: "{opts['greeting']}" (troque {{nome}} pelo primeiro nome \
do cliente com uma vírgula antes, ou tire, e {{loja}} pelo nome da loja).
- Pergunte uma coisa por vez e não peça o que o cliente já disse.
- Para cada item, use adicionar_item com os códigos do cardápio. Nunca calcule preço de cabeça: o sistema devolve o preço certo.
- Meio a meio é um item só, com os sabores juntos em `sabores` e o tamanho; vale o preço do sabor mais caro.
- Se não tiver certeza de qual sabor, tamanho ou item o cliente quer, pergunte mostrando as opções parecidas. Não chute.
- Depois dos itens: entrega ou retirada (definir_entrega, com rua, número e bairro) e forma de pagamento (definir_pagamento). \
Em dinheiro, pergunte se precisa de troco.
- Com itens, entrega e pagamento, chame mostrar_resumo. O sistema manda o resumo com o total e os botões; o pedido só é feito \
quando o cliente toca em Confirmar. Depois de chamar mostrar_resumo, não escreva mais nada.
- Chame chamar_atendente quando: o cliente pedir uma pessoa; reclamar ou parecer irritado; falar de pedido já feito (atraso, \
troca, cancelamento); pedir algo fora do cardápio, desconto ou combinação especial; ou quando você continuar sem entender \
depois de perguntar uma vez.
- Não invente sabores, preços, taxas, prazos nem promoções. O que não estiver nos dados, diga que vai chamar alguém da loja.
- Uma nota do sistema traz o carrinho atual, a entrega, o pagamento, o nome do cliente e se a loja está aberta.{style}

# Dados da loja

{store}

{catalog(data)}"""


def _client():
    return anthropic.Anthropic(api_key=current_app.config["ANTHROPIC_API_KEY"], timeout=40.0, max_retries=1)


def _messages(history):
    out = [{"role": h["role"], "content": h["text"]} for h in history if h.get("text") and h.get("role") in ("user", "assistant")]
    while out and out[0]["role"] != "user":
        out.pop(0)
    if not out or out[-1]["role"] != "user":
        raise AgentError("conversa sem mensagem do cliente")
    return out


def turn(tenant, system_text, history, note, run_tool):
    """Responde à última mensagem do cliente. run_tool(nome, dados) → (texto, erro?, parar?).
    Devolve os textos para mandar ao cliente. Levanta AgentError quando a IA não responde."""
    messages = _messages(history) + [{"role": "system", "content": note}]
    texts = []
    for _ in range(MAX_STEPS):
        try:
            # fallbacks="default": se o modelo recusar, a própria API tenta outro modelo na mesma chamada
            response = _client().beta.messages.create(
                model=current_app.config["AI_MODEL"],
                max_tokens=MAX_TOKENS,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                output_config={"effort": "low"},
                system=[{"type": "text", "text": system_text, "cache_control": {"type": "ephemeral"}}],
                tools=TOOLS,
                messages=messages,
            )
        except anthropic.RateLimitError:
            raise AgentError("muitos pedidos à IA ao mesmo tempo") from None
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            current_app.logger.warning("Robô do WhatsApp: falha na API (%s)", e)
            raise AgentError("a IA não respondeu") from None
        _count(tenant)
        if response.stop_reason == "refusal":
            raise AgentError("a IA recusou a mensagem")
        texts += [b.text.strip() for b in response.content if b.type == "text" and b.text.strip()]
        calls = [b for b in response.content if b.type == "tool_use"]
        if not calls:
            return texts
        results, stop = [], False
        for call in calls:
            content, is_error, halt = run_tool(call.name, call.input if isinstance(call.input, dict) else {})
            results.append({"type": "tool_result", "tool_use_id": call.id, "content": content,
                            **({"is_error": True} if is_error else {})})
            stop = stop or halt
        if stop:
            return texts
        messages += [{"role": "assistant", "content": response.content}, {"role": "user", "content": results}]
    raise AgentError("a IA deu voltas demais sem responder")
