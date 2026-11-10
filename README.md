# Delivery para Pizzarias — modelo base

Plataforma de pedidos online para pizzarias (e lanchonetes, açaí, restaurantes, docerias),
feita em Flask + SQLAlchemy e **multi-tenant**: várias lojas na mesma instalação, cada uma
com seu site em `/<slug>/` e seu painel em `/<slug>/admin/`.

O cliente monta o pedido no site, o servidor recalcula os preços e grava o pedido, e o
WhatsApp da loja abre com a mensagem pronta. O pagamento é na entrega ou na retirada
(Dinheiro, Pix, Débito, Crédito). O Pix tem QR Code com o valor do pedido.

Esta branch é o **modelo cru**: não traz nenhuma loja real. `data/exemplo/cardapio.json` é só
um ponto de partida fictício ("Pizzaria Modelo", slug `demo`).

## Como rodar localmente

```bash
python -m venv venv
venv\Scripts\activate        # Windows (Linux/Mac: source venv/bin/activate)
pip install -r requirements-dev.txt

copy .env.example .env                       # ajuste se quiser usar Postgres
flask db upgrade                             # cria as tabelas (SQLite por padrão: app.db)
python seed.py data/exemplo/cardapio.json    # loja de exemplo
flask create-admin demo dono                 # usuário do painel da loja (pede a senha)
flask create-platform-admin admin            # usuário do painel da plataforma
python run.py
```

- Site: `http://localhost:5000/demo/`
- Painel da loja: `http://localhost:5000/demo/admin/`
- Painel da plataforma: `http://localhost:5000/plataforma/`

Testes: `python -m pytest`. Eles usam a loja fictícia de `tests/fixtures/cardapio_teste.json`.

## Adicionando uma pizzaria

Há dois caminhos:

1. **Pelo painel da plataforma** (`/plataforma/`): crie a loja, escolha o plano e, se quiser,
   copie o cardápio de outra loja. O sistema gera a senha provisória do dono.
2. **Por arquivo**: copie `data/exemplo/cardapio.json` para `data/<slug>/cardapio.json`, edite
   e rode `python seed.py data/<slug>/cardapio.json`, depois `flask create-admin <slug> <usuario>`.

A loja fica no ar em `/<slug>/` sem mudança de código. Depois da carga inicial, **o banco é a
fonte da verdade**: o dono mantém cardápio, fotos, banners, horários e frete pelo painel.
`seed.py` se recusa a rodar sobre um cardápio existente. Para recomeçar do arquivo, use `--reset`
(apaga o cardápio da loja e mantém os pedidos).

Imagens padrão opcionais da loja (antes do dono enviar pelo painel):
`app/static/img/<slug>/logo.webp`, `banner*.webp` e `fundo.webp`.

## Funcionalidades

**Site do cliente**: cardápio com busca e fotos; meio a meio cobrando o sabor mais caro; bordas,
adicionais, combos de preço fixo, "monte o seu" e bebidas; entrega (frete por bairro ou por km
pelo CEP) ou retirada; Pix com QR Code; dividir a conta; cadastro com fidelidade, desconto no 1º
pedido e cupons; acompanhamento do pedido por link; app no celular (PWA) com avisos (Web Push).

**Painel da loja**: pedidos em tempo real com som e impressão de cupom; PDV de balcão, mesa e
telefone; cardápio, estoque, fotos e visual do site; entrega; promoções, cupons, fidelidade e
avisos; motoboys e comandas; contas, equipe e custos; relatórios (fechamento, lucro, curva ABC,
pagamentos, clientes, entregas, cancelados) com exportação CSV; usuários dono e funcionário.

**Painel da plataforma**: cria lojas, define o plano (Essencial ou Completo, ver
`app/services/plans.py`), suspende lojas e redefine a senha do dono.

**Segurança**: senhas só como hash, bloqueio após senhas erradas, CSRF em todo formulário, cada
usuário acessa só a própria loja, e preços sempre recalculados no servidor.

## Estrutura

```
app/
  models.py         -> lojas, cardápio, pedidos, clientes, fidelidade, cupons, equipe, gastos...
  routes/           -> public (site), orders (API do pedido), account (conta do cliente),
                       admin* (painel da loja), platform (painel da plataforma)
  services/         -> regras de negócio: pricing, order_create, geo (frete por km), pix,
                       loyalty, coupons, promotions, reports, report_book, finance, push...
  templates/        -> site (index.html), painel (admin/), plataforma (platform/)
  static/           -> css e js do site, do painel e do PDV
data/exemplo/       -> cardápio de exemplo para a carga inicial
migrations/         -> versões do esquema do banco (flask db upgrade)
seed.py             -> carga inicial a partir de um cardapio.json
build_static_preview.py -> gera um HTML único de prévia (sem servidor) para mostrar ao cliente
tests/              -> testes automáticos (pytest)
```

## Configuração (variáveis de ambiente)

| Variável | Para quê |
|---|---|
| `SECRET_KEY` | Obrigatória em produção (`APP_ENV=production`) |
| `DATABASE_URL` | Banco; sem ela usa `app.db` (SQLite). Aceita PostgreSQL |
| `UPLOAD_FOLDER` | Onde ficam as fotos enviadas pelo painel |
| `DEFAULT_TENANT_SLUG` | Loja para onde a raiz `/` redireciona |
| `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT` | Avisos no celular (Web Push); sem elas ficam desligados |
| `HOWTO_VIDEO` | Vídeo "como pedir" (arquivo em `UPLOAD_FOLDER`); vazio = sem botão |
| `KM_NEAR_SLUGS` | Lojas com a opção de frete "até X km cobra R$ Y por km" (slugs separados por vírgula) |

## Deploy no Fly.io

Ajuste o nome do app em `fly.toml` e então:

```bash
fly apps create <nome-do-app>
fly secrets set SECRET_KEY=<chave>    # python -c "import secrets; print(secrets.token_hex(32))"
fly deploy --ha=false                 # cria o volume no 1º deploy; a partida roda "flask db upgrade"
fly ssh console                       # lá dentro: flask create-platform-admin <usuario>
```

O banco de produção é SQLite num volume persistente (`/data/app.db`), com snapshot diário
guardado por 14 dias. O volume pertence a uma única máquina, então não aumente o número de
máquinas (`fly scale count`). Para escalar, migre para PostgreSQL (`DATABASE_URL`).

Mudou um modelo em `app/models.py`? Gere a migração com `flask db migrate -m "descrição"`,
revise o arquivo em `migrations/versions/` e faça o commit. O próximo deploy aplica.
