# Handoff — onde o projeto está (16/12/2026)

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
| 12/11 | Repositório único passa a ser `dunnitec/dunni-delivery` (privado; hoje `dunnitec/fomio`); `delivery-pizzaria` excluído | GitHub |
| 12/11 | Decisões de produto registradas (ver seção 2) | `docs/decisoes-produto.md` |
| 12/11 | Planilha com levantamento e classificação | `docs/funcionalidades.xlsx` |
| 13/11 | 3 protótipos da página da loja (Loja / Vitrine / Cardápio rápido), para validar em grupo pelo WhatsApp | `prototipos/` |
| 16/11 | **Escolhido o layout 3 "Cardápio rápido"** e aplicado no site real; acompanhamento e loja suspensa no mesmo visual | commit `d8d81db` |
| 16/11 | 3 modelos do painel (A Lateral / B Seções / C Central) | `prototipos/painel/` |
| 16/11 | **Escolhido o Modelo A "Lateral"** e aplicado no painel real (menu em 5 grupos, visual neutro, gaveta no celular) | commit `30f0033` |
| 16/11 | Busca do cardápio no padrão iFood: "Buscar no cardápio" + seletor de categorias, preso no topo | commit `197126e` |
| 18/11 | **Todas as telas do painel no padrão do Modelo A**: cabeçalho padrão (título igual ao menu, frase do que a tela faz, botões), faixa de números, seletor segmentado, tabelas, barra de salvar escura quando há alteração, cartões de escolha sem emoji; textos de ajuda sem os nomes antigos das abas. **Não está no código oficial** (ver 16/12) | commit `3ad91ae` |
| 16/12 | **Código trocado pela versão oficial** (a da loja em produção), sem o nome daquela loja: loja padrão `dunnitec`, domínio padrão `fomio.com.br`, sem a logo. Vieram Pix automático (Mercado Pago), atendente com IA, promoção com bebida, regras de taxa por bairro, CEP no fechamento, renomear categoria, sabor mais vendido, loja só com entrega e outros | este repositório |
| 16/12 | Criado `dunnitec/dunni-delivery-zap`, cópia deste repositório, para os testes de comunicação com o WhatsApp | GitHub |
| 16/12 | **O sistema passa a se chamar Fomio**; repositórios renomeados para `dunnitec/fomio` e `dunnitec/fomio-zap` (o GitHub redireciona os nomes antigos) | GitHub |

Estado dos testes no fim: **775 passam** (`python -m pytest -q`, 16/12).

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
0. **O código agora é o oficial.** O que foi feito aqui entre 16/11 e 18/11 e não estava nele (o acabamento das
   telas do painel) ficou só no histórico, no commit `3ad91ae`. Para trazer de volta, é preciso aplicar por cima.
1. **"Pagamento e Pix" e "Impressora"** aparecem no menu, mas são âncoras dentro de "Loja e horário"
   (`store.html#pagamento`, `#impressora`). Separar em telas próprias exige rotas novas.
2. **Aparência do site com opções mortas:** grade/lista, tema claro/escuro, "sabores numa tela ou um por tela",
   "Quer mais uma pizza?" e imagem de fundo não fazem mais nada no layout novo. Tirar do painel
   (`templates/admin/visual.html`, `services/site_options.py`) e ajustar `tests/test_site_options.py`.
3. **Classificação não reflete as decisões.** Em `docs/classificacao-funcionalidades.md` e `funcionalidades.xlsx`,
   lanche, "monte o seu" e a gestão financeira aparecem como Opcionais; pelas decisões, viram Relevantes.
   Foi oferecido aplicar e o dono ainda não respondeu.
4. **Escolha final do que fica/sai do produto enxuto** não foi feita. Base: a classificação e as decisões.

## 4. Próximas tarefas sugeridas (backlog)
- Separar "Pagamento e Pix" e "Impressora" em telas (3.1) e limpar a Aparência (3.2).
- Varredura de qualidade: código sem uso (`vulture`), cobertura dos testes, revisão de segurança e performance.
  Os comandos do plugin agent-skills (`/review`, `/ship`) revisam só a mudança atual: passar o escopo.
- Lacunas que o mercado tem e o produto não (`docs/classificacao-funcionalidades.md`, seção 6): cartão online
  (o Pix automático já existe, pelo Mercado Pago), nota fiscal NFC-e, integração com iFood/99Food, tela de cozinha (KDS).
- Novo desenho dos planos de assinatura do SaaS (depois do corte de funcionalidades).
- Deploy: `fly.toml` usa o app `fomio-zap` e o volume `dunnitec_data`; este repositório nunca foi publicado.
  O banco de produção é SQLite em volume (uma máquina só); para crescer, PostgreSQL (`DATABASE_URL`).

## 5. Ainda não testado
- Frete por km com CEP real (o código veio do sistema original, sem mudança de lógica).
- App instalável (PWA) e avisos Web Push num celular de verdade; seletor de categorias num celular de verdade.
- Painel num celular de verdade. No navegador, as 28 telas foram conferidas em 375 px, sem rolagem lateral.
- Leitor de tela e medição de contraste com ferramenta.

## 6. Arquivos e ambiente fora do código do app
- `prototipos/`: protótipos aprovados e descartados. `prototipos/compartilhar/` tem os 3 layouts do site em
  arquivo único (para WhatsApp); `prototipos/painel/` tem os 3 modelos do painel. Regerar os do site:
  `python prototipos/gerar_compartilhar.py` (usa o Chrome sem janela). O layout escolhido é o 3; o painel, o A.
- `prototipos/compartilhar/Fomio-Painel-Atual.html`: o painel **como está no código**, todas as telas num arquivo só,
  com pedidos de exemplo, para conferir o layout ou mandar no WhatsApp. Gerar de novo depois de mexer no painel:
  `python prototipos/gerar_painel.py` (com o venv do projeto; não precisa de servidor nem de Chrome).
- `scripts/servidor_demo.py`: loja de exemplo completa e servidor (ver CLAUDE.md).
- Fora do repositório, na máquina do dono: `..\_scripts\` (scripts usados uma vez: limpeza da loja piloto,
  remoção dos planos, geração da planilha) e `..\.venv-modelo\` (venv com tudo instalado).
- GitHub nesta máquina: o `gh` mostra a conta `ejmacedo`, e o token em uso age como `dunnitec` (dona dos repositórios).
- Plugin instalado no Claude Code: **agent-skills** (Addy Osmani), escopo de usuário.
