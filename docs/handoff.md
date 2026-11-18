# Handoff — onde o projeto está (18/11/2026)

Resumo de tudo que foi feito nas conversas com o Claude entre 10/11 e 18/11/2026, para continuar o trabalho
numa conta nova sem o histórico das conversas. Atualize este arquivo quando fechar ou abrir frentes de trabalho.

## 1. Linha do tempo (o que já foi feito)

| Data | O que | Onde |
|---|---|---|
| 10/11 | Análise completa do sistema original da loja piloto (stack, funcionalidades, riscos) | conversa |
| 10/11 | Versão limpa sem nenhum dado da loja piloto: imagens, cardápio, endereço, WhatsApp, nomes de sabores; testes com a loja fictícia "Pizzaria Modelo" (slug `demo`) | commit `9465f50` |
| 11/11 | Levantamento das 155 funcionalidades, por área e aba do painel | `docs/levantamento-funcionalidades.md` |
| 11/11 | Remoção dos planos Essencial/Completo (toda função liberada; migração `e1f4a7c9b236` apaga `tenants.plan`) | commit `692dc41` |
| 11/11 | Classificação Essencial (52) / Relevante (54) / Opcional (49) com pesquisa de ~25 concorrentes (iFood, Anota AI, Goomer, Consumer...) | `docs/classificacao-funcionalidades.md` |
| 12/11 | Repositório único passa a ser `dunnitec/dunni-delivery` (privado); `delivery-pizzaria` excluído | GitHub |
| 12/11 | Decisões de produto registradas (ver seção 2) | `docs/decisoes-produto.md` |
| 12/11 | Planilha com levantamento e classificação | `docs/funcionalidades.xlsx` |
| 13/11 | 3 protótipos da página da loja (Loja / Vitrine / Cardápio rápido), para validar em grupo pelo WhatsApp | `prototipos/` |
| 16/11 | **Escolhido o layout 3 "Cardápio rápido"** e aplicado no site real; acompanhamento e loja suspensa no mesmo visual | commit `d8d81db` |
| 16/11 | 3 modelos do painel (A Lateral / B Seções / C Central) | `prototipos/painel/` |
| 16/11 | **Escolhido o Modelo A "Lateral"** e aplicado no painel real (menu em 5 grupos, visual neutro, gaveta no celular) | commit `30f0033` |
| 16/11 | Busca do cardápio no padrão iFood: "Buscar no cardápio" + seletor de categorias, preso no topo | commit `197126e` |

Estado dos testes no fim: **723 passam** (`python -m pytest -q`).

## 2. Decisões de produto já tomadas (não reabrir sem o dono pedir)
Detalhes em `docs/decisoes-produto.md`.
- **Público:** qualquer delivery (pizzaria, lanchonete, açaí, restaurante, doceria). Lanche e "monte o seu" ficam.
- **WhatsApp:** gratuito, por links `wa.me`. **Sem a API paga da Meta.** Avisos automáticos pelo Web Push (já existe).
  O estudo de preços da API oficial está guardado no doc, caso a decisão mude. Nunca usar Z-API/Evolution API.
- **Gestão financeira** (Custos, Contas, Equipe, lucro real) **fica**: ajuda a vender o produto.
- **Frete por km fica** (mais certeiro que bairro). **Entregas/motoboys ficam.**
- **Planos removidos**; serão redesenhados depois, junto com a escolha final de funcionalidades.
- **Layout do site:** "Cardápio rápido" (preços em tabela por tamanho, comanda ao lado), branco + vermelho, fonte Archivo.
- **Layout do painel:** Modelo A (menu lateral em 5 grupos), cores neutras, fonte IBM Plex Sans.
- **Menu do painel:** Operação (Início, Pedidos, Entregas, Esgotados) · Cardápio (Itens e preços, Bordas e
  adicionais, Fotos dos itens) · Promoções e clientes (Promoções, Cupons, Fidelidade, Avisos no celular, Clientes) ·
  Financeiro (Relatórios, Contas e gastos, Custo dos produtos, Equipe e pagamentos) · Configurações (Loja e
  horário, Pagamento e Pix, Impressora, Taxas de entrega, Aparência do site, Usuários e senha).

## 3. O que está pela metade
1. **Painel no Modelo A: só a casca e as telas principais foram ajustadas.** O menu, a barra do topo, o celular
   e o visual de Início, Pedidos, Esgotados e Cardápio seguem o modelo. As outras telas (Relatórios, Contas,
   Equipe, Promoções, Fidelidade, Loja, Aparência...) só herdaram cores, fonte e botões; não foram redesenhadas
   como no protótipo. Referência visual: `prototipos/painel/Dunni-Painel-Modelo-A-Lateral.html`.
2. **"Pagamento e Pix" e "Impressora"** aparecem no menu, mas são âncoras dentro de "Loja e horário"
   (`store.html#pagamento`, `#impressora`). Separar em telas próprias exige rotas novas.
3. **Aparência do site com opções mortas:** grade/lista, tema claro/escuro, "sabores numa tela ou um por tela",
   "Quer mais uma pizza?" e imagem de fundo não fazem mais nada no layout novo. Tirar do painel
   (`templates/admin/visual.html`, `services/site_options.py`) e ajustar `tests/test_site_options.py`.
4. **Classificação não reflete as decisões.** Em `docs/classificacao-funcionalidades.md` e `funcionalidades.xlsx`,
   lanche, "monte o seu" e a gestão financeira aparecem como Opcionais; pelas decisões, viram Relevantes.
   Foi oferecido aplicar e o dono ainda não respondeu.
5. **Escolha final do que fica/sai do produto enxuto** não foi feita. Base: a classificação e as decisões.

## 4. Próximas tarefas sugeridas (backlog)
- Terminar o redesenho das telas do painel no padrão do Modelo A (item 3.1), começando por Relatórios e Loja.
- Separar "Pagamento e Pix" e "Impressora" em telas (3.2) e limpar a Aparência (3.3).
- Varredura de qualidade: código sem uso (`vulture`), cobertura dos testes, revisão de segurança e performance.
  Os comandos do plugin agent-skills (`/review`, `/ship`) revisam só a mudança atual: passar o escopo.
- Lacunas que o mercado tem e o produto não (`docs/classificacao-funcionalidades.md`, seção 6): Pix automático
  e cartão online (hoje o Pix é conferido à mão), nota fiscal NFC-e, integração com iFood/99Food, tela de cozinha (KDS).
- Novo desenho dos planos de assinatura do SaaS (depois do corte de funcionalidades).
- Deploy: `fly.toml` está genérico (`pizzaria-delivery`, volume `app_data`); nunca foi publicado.
  O banco de produção é SQLite em volume (uma máquina só); para crescer, PostgreSQL (`DATABASE_URL`).

## 5. Ainda não testado
- Frete por km com CEP real (o código veio do sistema original, sem mudança de lógica).
- App instalável (PWA) e avisos Web Push num celular de verdade; seletor de categorias num celular de verdade.
- Painel inteiro no celular (só as telas principais foram conferidas em 375 px).
- Leitor de tela e medição de contraste com ferramenta.

## 6. Arquivos e ambiente fora do código do app
- `prototipos/`: protótipos aprovados e descartados. `prototipos/compartilhar/` tem os 3 layouts do site em
  arquivo único (para WhatsApp); `prototipos/painel/` tem os 3 modelos do painel. Regerar os do site:
  `python prototipos/gerar_compartilhar.py` (usa o Chrome sem janela). O layout escolhido é o 3; o painel, o A.
- `scripts/servidor_demo.py`: loja de exemplo completa e servidor (ver CLAUDE.md).
- Fora do repositório, na máquina do dono: `..\_scripts\` (scripts usados uma vez: limpeza da loja piloto,
  remoção dos planos, geração da planilha) e `..\.venv-modelo\` (venv com tudo instalado).
- Contas no `gh` da máquina: `dunnitec` (ativa, dona do repositório), `ejmacedo` e `acokorte-ti`.
- Plugin instalado no Claude Code: **agent-skills** (Addy Osmani), escopo de usuário.
