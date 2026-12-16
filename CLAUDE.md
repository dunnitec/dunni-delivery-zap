# Dunni Delivery — guia para o Claude

Lido automaticamente pelo Claude ao abrir este projeto. O histórico detalhado, o que está pela metade
e as próximas tarefas estão em [docs/handoff.md](docs/handoff.md). **Leia o handoff antes de propor trabalho novo.**

## O que é
SaaS de delivery multi-loja (qualquer tipo de comida, foco inicial em pizzaria), em Flask. Cada loja tem o site
de pedidos em `/<slug>/`, o painel do dono em `/<slug>/admin/` e há um painel da plataforma em `/plataforma/`
(quem vende o sistema cria/suspende lojas). Nasceu de um sistema feito para uma loja real (a "loja piloto");
este repositório é a versão limpa, sem nenhum dado dela.

- Repositório: `dunnitec/dunni-delivery` (privado), branch `main`. É o **único** repositório do produto.
- O repositório original da loja piloto é outro, na mesma conta do GitHub; ele não é mexido daqui.

## Como trabalhar com o dono do projeto
- Tudo em **português do Brasil**, linguagem simples.
- Ele valida visual por **HTML que pode mandar no WhatsApp** (arquivo único, sem servidor) — ver `prototipos/`.
- Antes de commitar/enviar, pergunte. Commits em português, mensagem dizendo o porquê, **sem linhas de coautoria**.
- **Push para o GitHub:** a conta com acesso é `dunnitec`. No Windows dele, o `git push` precisa rodar no
  terminal do app (onde o `gh`/Git Credential Manager está logado como dunnitec). Pelo shell do Claude, o Git
  Credential Manager pode travar esperando uma janela de login — se travar, peça para ele concluir o login no navegador.

## Rodar, testar e ver
```bash
python -m venv venv && venv\Scripts\activate && pip install -r requirements-dev.txt
python -m pytest -q                 # 723 testes, ~3 min; todos passam hoje
python scripts/servidor_demo.py     # loja de exemplo completa em http://127.0.0.1:5055/demo/
```
- Painel da demo: `/demo/admin/`, usuário `dono`, senha `demo12345` (banco recriado a cada partida em `instance/demo.db`).
- Na máquina dele já existe um venv pronto em `C:\Users\eduardo.macedo\Documents\app-pizzaria\.venv-modelo`.
- `.claude/launch.json` tem dois servidores para a prévia: `site-demo` (porta 5055) e `prototipos` (porta 8765).
- Instalação do zero (sem demo): `flask db upgrade`, `python seed.py data/exemplo/cardapio.json`,
  `flask create-admin demo dono`, `flask create-platform-admin admin`, `python run.py`.

## Mapa do código
- `app/models.py` — todas as tabelas. Migrações em `migrations/versions/` (Alembic; última: `e1f4a7c9b236` remove planos).
- `app/services/order_create.py` (`place_order`) — **coração do pedido**: valida, recalcula preço (`pricing.py`),
  frete (bairro ou km, `geo.py`), descontos (fidelidade, 1º pedido, cupom — vale o maior), Pix, grava e monta a
  mensagem do WhatsApp. Usado pelo site e pelo PDV (balcão/mesa/telefone).
- `app/services/pricing.py` — regra de preço oficial. Meio a meio cobra o sabor mais caro; adicional usa
  `price_half` **só em tamanho pequeno** (regex `broto|pequen|mini|individual|meia`), não no meio a meio.
- `app/routes/` — `public.py` (site), `orders.py` (API do pedido), `account.py` (conta do cliente), `admin*.py`,
  `finance.py`, `dispatch.py`, `pos.py`, `promos.py`, `coupons.py`, `loyalty_admin.py`, `push_admin.py`, `platform.py`.
- Site do cliente: `app/templates/index.html` + `app/static/js/delivery.js` + `app/static/css/delivery.css`
  (layout "Cardápio rápido"). Acompanhamento: `templates/track.html`.
- Painel: `app/templates/admin/base.html` (casca: menu lateral em 5 grupos) + `app/static/css/admin.css`
  (os blocos do "Modelo A" no fim do arquivo valem por cima dos estilos antigos) + `app/static/js/admin.js`.
  Cada tela monta o cabeçalho pelos blocos `page_title`, `lead`, `head_actions` e `back`/`back_label` do
  `base.html` (não escreva `<h1>` direto no conteúdo); o título deve ser o mesmo nome do menu.
- `docs/` — levantamento das 155 funcionalidades, classificação (Essencial/Relevante/Opcional), decisões de
  produto, planilha `funcionalidades.xlsx` e o `handoff.md`.

## Cuidados que já custaram tempo
- `base.html` do painel define variáveis no topo: use nomes exclusivos (`nav_groups`, `nav_ns`, `nav_icon`).
  Um `groups` genérico colidiu com a variável da tela de bordas e derrubou `/admin/extras`.
- O JS do painel depende de `[data-pending]` (contador de pendentes) e `.pill[data-status]` (aberta/fechada).
- O JS do site depende dos ids `#cats`, `#ticket`, `#q`, `#cat-sel`, `#mbar`, `#ovl`/`#md`. O navegador só manda
  o que foi escolhido (ids); o preço é sempre recalculado no servidor.
- Telas do painel não abrem em iframe (`X-Frame-Options: DENY`), exceto as de impressão.
- Opções antigas da Aparência (grade/lista, tema claro/escuro, sabores um por tela, "mais uma pizza?", imagem de
  fundo) **não têm efeito** no layout novo — ainda aparecem no painel (ver pendências no handoff).
- WhatsApp: decisão de produto é **não usar a API paga da Meta**; os avisos automáticos ficam no Web Push e as
  mensagens de WhatsApp são links `wa.me` (alguém toca em Enviar). Nunca usar APIs não oficiais (risco de banimento).
