# Fomio — Site de Delivery

Fomio é o sistema de delivery da Dunnitec. A coluna `tenants.plan` do banco é antiga e não é mais usada (mantida para não mexer no banco).

Site de pedidos da pizzaria, feito em Flask + SQLAlchemy. A loja fica em
`/dunnitec/` (a home `/` redireciona para lá) e o painel em `/dunnitec/admin/`.

O cliente monta o pedido no site; ao finalizar, o pedido é gravado e o
WhatsApp da loja abre com a mensagem pronta.

## Como rodar localmente

```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements-dev.txt

copy .env.example .env
flask db upgrade                             # cria as tabelas (SQLite: dunnitec.db)
python seed.py data/dunnitec/cardapio.json   # cria a loja (cardápio começa vazio)
flask create-admin dunnitec dono             # cria o usuário do painel (pede a senha)
python run.py
```

Acesse `http://localhost:5000/dunnitec/` (site) e
`http://localhost:5000/dunnitec/admin/` (painel).

Testes: `python -m pytest` — usam uma loja fictícia em
`tests/fixtures/cardapio_teste.json`, que nunca vai para o site.

## Dados da loja

`data/dunnitec/cardapio.json` é a carga inicial: nome, endereço, WhatsApp,
horários e, se quiser, categorias, sabores, bordas, adicionais e bairros
(mesmo formato de `tests/fixtures/cardapio_teste.json`). Depois da primeira carga
**o banco é a fonte da verdade** e tudo é mantido pelo painel.

`python seed.py ...` se recusa a rodar sobre um cardápio existente. Para
recomeçar do arquivo use `--reset` (apaga o cardápio e as alterações feitas
pelo painel; os pedidos são mantidos).

Logo, banners e fundo são enviados pelo painel (Visual). Opcionalmente, podem
ficar como padrão em `app/static/img/dunnitec/` (`logo.webp`, `banner*.webp`,
`fundo.webp`).

## Painel (`/dunnitec/admin/`)

Pedidos, PDV/balcão, cardápio, bordas e adicionais, estoque, fotos, entrega
(por bairro ou por km), entregas/motoboys, promoções, cupons, fidelidade,
clientes, contas e custos, relatórios, equipe/usuários, avisos no celular e
dados da loja (horários, tempo de entrega, WhatsApp, Pix, abrir/fechar).

Segurança: senha guardada só como hash, bloqueio de 15 minutos após 5 senhas
erradas, token CSRF em todo formulário. Esqueceu a senha? Rode
`flask create-admin dunnitec <usuario>` de novo.

## Estrutura

```
app/
  models.py          -> tabelas (loja, cardápio, pedidos, clientes, usuários...)
  routes/            -> site (public, orders, account) e painel (admin, pos, dispatch, promos...)
  services/          -> regras: preço, horários, frete, WhatsApp, Pix, relatórios...
  templates/, static/
  cli.py             -> comandos flask (create-admin, importar-enderecos, import-photos...)
data/dunnitec/cardapio.json -> carga inicial da loja
migrations/          -> versões do esquema do banco (flask db upgrade)
seed.py              -> carga inicial do cardapio.json para o banco
tests/               -> testes automáticos (pytest)
```

## Deploy no Fly.io (região gru / São Paulo)

O banco de produção é um arquivo SQLite (`/data/dunnitec.db`) num volume
persistente do Fly, definido em `fly.toml` (`[mounts]`).

```bash
fly apps create fomio-zap
fly secrets set SECRET_KEY=<chave>    # python -c "import secrets; print(secrets.token_hex(32))"
fly deploy --ha=false         # cria o volume no 1º deploy; a partida roda "flask db upgrade"
fly ssh console -C "python seed.py data/dunnitec/cardapio.json"   # só na primeira vez
fly ssh console               # e, lá dentro: flask create-admin dunnitec <usuario>
```

A imagem define `APP_ENV=production`: sem `SECRET_KEY` própria a aplicação
não sobe, e o cookie de login do painel só trafega por HTTPS.

Avisos no celular (Web Push) ficam desligados até definir `VAPID_PUBLIC_KEY`,
`VAPID_PRIVATE_KEY` e `VAPID_SUBJECT` (o endereço do site) nos secrets.

**Bairros de entrega:** `flask importar-bairros dunnitec data/dunnitec/bairros_exemplo.txt` cadastra os bairros de
um arquivo (um por linha), desligados e com taxa zero; o dono põe a taxa e marca “atende” em Taxas de entrega.

**Pix automático (Mercado Pago):** com a credencial de produção da conta do dono nos secrets
(`fly secrets set MP_ACCESS_TOKEN=APP_USR-...`), cada pedido pago com Pix gera uma cobrança própria e é
confirmado sozinho quando o cliente paga (`app/services/mercadopago.py`). Sem a credencial, vale o Pix
pela chave da loja, conferido à mão no painel.

**Atendente virtual (IA):** com a chave da API da Anthropic nos secrets (`fly secrets set ANTHROPIC_API_KEY=sk-ant-...`),
o site ganha o botão “Dúvidas?”: a IA responde o cliente com o cardápio, as taxas, os horários e as promoções do banco
(`app/services/assistant.py`). Ela só tira dúvidas; o pedido continua sendo feito no cardápio. `AI_DAILY_LIMIT`
(padrão 300) é o teto de respostas por dia e `AI_MODEL` troca o modelo. O dono liga e desliga em Aparência → Como o site funciona.

**Backup:** o Fly tira um snapshot diário do volume (guardados por 14 dias,
`snapshot_retention`). Listar: `fly volumes snapshots list <id-do-volume>`;
restaurar: `fly volumes create dunnitec_data --snapshot-id <id> -s 1`. O volume
pertence a uma única máquina — não aumente o número de máquinas
(`fly scale count`).

Mudou um modelo em `app/models.py`? Gere a migração com
`flask db migrate -m "descrição"`, revise o arquivo criado em
`migrations/versions/` e faça o commit; o próximo deploy aplica.

## Atendimento pelo WhatsApp (robô que anota pedidos)

O cliente escreve no WhatsApp da loja; o robô (IA da Anthropic com as ferramentas do sistema) entende o pedido, confere
cada item no cardápio com a mesma regra de preço do site, pergunta entrega e pagamento e manda o resumo com os botões
**Confirmar pedido** e **Corrigir**. O pedido só é gravado no Confirmar e aparece em Pedidos com a origem
"WhatsApp (robô)". Quando o robô não entende (depois das tentativas escolhidas), o cliente pede uma pessoa, reclama ou
manda áudio, a conversa passa para a loja: o menu **Conversas** mostra o alerta, e a loja assume e responde pelo painel
(ou pelo app do celular, com a coexistência da Meta).

- Código: `app/services/wa_cloud.py` (canal da Meta), `wa_agent.py` (IA e ferramentas), `wa_flow.py` (regras, pedido,
  alerta), `wa_options.py` (mensagens e regras editáveis); telas em `app/routes/wa_admin.py`; webhook em `app/routes/whatsapp.py`.
- Painel: **Conversas** (assumir, responder, devolver ao robô; **Testar o robô** simula um cliente, sem WhatsApp e sem
  gravar pedido) e **Configurações → Atendimento WhatsApp** (liga o robô, número, mensagens e regras).
- Ligar na Meta: crie o app em developers.facebook.com (produto WhatsApp), pegue o "Phone number ID" (o número de teste
  da Meta serve para os testes), um token de sistema e o segredo do app. No servidor:
  `fly secrets set WA_ACCESS_TOKEN=... WA_APP_SECRET=... WA_VERIFY_TOKEN=<texto que você escolher> ANTHROPIC_API_KEY=...`.
  No painel da Meta, o webhook é `https://<seu-dominio>/webhooks/whatsapp`, com o mesmo `WA_VERIFY_TOKEN`, assinando o campo `messages`.
- Limites desta versão: o robô ainda não ouve áudio (passa para a loja); fora da janela de 24 h da Meta a loja só fala
  com o cliente por modelo aprovado (pelo app do celular); avisos de status só para pedidos feitos pelo robô.

