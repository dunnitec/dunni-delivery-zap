# Levantamento de funcionalidades — Delivery para Pizzarias (modelo base)

Objetivo: inventariar tudo o que o software faz, associado ao menu em que aparece, para decidir depois
o que fica e o que sai na versão SaaS enxuta. **Este documento só descreve; não recomenda cortes.**

Como ler:
- **ID**: código para você marcar (ex.: `P-31`). Sugestão de marcação: ✅ fica · 🔧 fica simplificado · ➕ módulo opcional · ❌ sai.
- **Peso**: tamanho aproximado do código dedicado (seção G).
- **Acoplamento**: quanto a funcionalidade está entranhada no núcleo (pedido, preço, banco). Tirar algo muito acoplado
  exige mexer no `place_order` / `pricing` / modelos e nas migrações (seção H).

---

## 0. Visão geral

| Área | Onde fica | Funcionalidades |
|---|---|---|
| A. Site do cliente (`/<slug>/`) | 1 página única + conta + acompanhamento + app | 35 (S-01…S-35) |
| B. Painel do dono | 19 abas + "Ver site" | 94 (P-01…P-94) |
| C. Painel do funcionário | 3 abas + Minha senha | 3 (F-01…F-03) |
| D. Telas escondidas | PDV, TV da retirada, etiquetas | 7 (X-01…X-07) |
| E. Plataforma (`/plataforma/`) | painel de quem vende o SaaS | 7 (L-01…L-07) |
| F. Transversal / infra | segurança, PWA, CLI, deploy | 9 (T-01…T-09) |

Menu do dono (como nos prints):
`Início · Pedidos · Entregas · Estoque · Cardápio · Promoções · Cupons · Fidelidade · Avisos · Bordas e adicionais ·
Entrega · Relatórios · Custos · Contas · Equipe · Clientes · Loja · Aparência · Conta · Ver site ↗`

Tipos de categoria do cardápio (`Category.kind`): **pizza**, **doce**, **lanche** (lanche/porção/prato),
**montar** ("monte o seu": açaí, marmita), **bebida**, **metro** (combo de preço fixo).
Tipos de loja (`business_type`): pizzaria, lanchonete, açaí, restaurante, doceria, outro — só muda palavras.

---

## A. SITE DO CLIENTE (`/<slug>/`)

Arquivos: `templates/index.html`, `static/js/delivery.js` (~800 linhas), `static/css/delivery.css`,
`routes/public.py`, `routes/orders.py`, `routes/account.py`, `services/menu_data.py`, `pricing.py`, `order_create.py`.

### A1. Vitrine e navegação
| ID | Funcionalidade | Observações |
| --- | --- | --- |
| S-01 | Cabeçalho com logo/nome, slogan, foto do topo e carrossel de banners | Imagens vêm da aba Aparência |
| S-02 | Barra "Aberto/Fechado · tempo de entrega · formas de pagamento" | Pode ser ocultada (opção do site) |
| S-03 | Status aberto/fechado atualizado sem recarregar (`/api/status`) | Decisão sempre no servidor, horário de Brasília |
| S-04 | Recados no topo do cardápio (até 10) | Aba Loja |
| S-05 | Busca/filtro do cardápio e navegação por categorias | Filtro pode ser ocultado |
| S-06 | Cartões por categoria com "a partir de R$", foto, selo e preço riscado de promoção | Título da categoria personalizável (ícone, cor, subtítulo, foto) |
| S-07 | Layout grade ou lista; tema claro/escuro; cor principal; fonte do nome (7 fontes) | Aba Aparência |
| S-08 | Combo do dia: faixa de fotos no topo, só nos dias da semana configurados, um toque põe na cesta | Alto acoplamento (`Product.daily_days`) |
| S-09 | Vídeo "Como pedir" (botão opcional) | Só por variável `HOWTO_VIDEO`; arquivo no volume |
| S-10 | Aviso/popup de promoção ao entrar no site |  |
| S-11 | Vitrine de cupons no topo ("Pegar") |  |

### A2. Montagem do item (modal em etapas)
| ID | Funcionalidade | Observações |
| --- | --- | --- |
| S-12 | Tamanho e de 1 a N sabores (meio a meio) — cobra o sabor mais caro | Núcleo do preço |
| S-13 | Meio a meio entre linhas diferentes (ex.: Premium com Doces), configurável por categoria | `mix_sources` |
| S-14 | Borda recheada (grupos), com regras de onde aparece (por tamanho/categoria) | Abas Bordas e adicionais |
| S-15 | Adicionais por ingrediente (inteira/meia), máximo por pizza |  |
| S-16 | Combo de preço fixo com até N sabores, brindes e pergunta ao cliente (ex.: sabor do refrigerante) | `kind=metro` |
| S-17 | "Monte o seu" (açaí/marmita): tamanho + complementos grátis até N + extras pagos | `kind=montar` |
| S-18 | Lanche/porção/prato com preço por tamanho e adicionais | `kind=lanche` |
| S-19 | Bebidas com quantidade e tela "Quer uma bebida?" depois da borda | Pode ser desligado |
| S-20 | "Quer pedir mais alguma pizza?"; sabores numa tela só ou uma por tela | Opções do site |
| S-21 | Foto do sabor na lista; "vale no seu prêmio" nos sabores da fidelidade |  |

### A3. Cesta, checkout e envio
| ID | Funcionalidade | Observações |
| --- | --- | --- |
| S-22 | Cesta (lateral no desktop, barra no celular) e checkout: entrega ou retirada, endereço, troco, observações |  |
| S-23 | Frete por bairro (tabela) **ou** por km (CEP → ViaCEP → mapa → rota); acréscimo apartamento/condomínio; "a combinar" | Depende de serviços gratuitos externos + cache |
| S-24 | Pedido mínimo |  |
| S-25 | Pagamento: Dinheiro (com troco), Pix (QR Code + copia e cola), Débito, Crédito; dividir a conta em partes iguais | Pix não confirma sozinho |
| S-26 | Envio: grava o pedido (idempotente) e abre o WhatsApp da loja com a mensagem pronta; número do pedido; previsão de entrega/retirada | **Fluxo central do produto** |

### A4. Conta do cliente, fidelidade, rastreio e app
| ID | Funcionalidade | Observações |
| --- | --- | --- |
| S-27 | Cadastro/login por telefone + senha numérica (PIN), bloqueio por tentativas, troca de senha | Cookie próprio assinado |
| S-28 | Endereço e dados salvos / preenchidos automaticamente no checkout |  |
| S-29 | Cartões de selos no site (progresso, "chegando", prêmio) e pizza grátis no checkout | Altera o cálculo do pedido |
| S-30 | Desconto no 1º pedido de quem se cadastra |  |
| S-31 | Cupom digitado no pagamento (valida e mostra prévia) | Vale o maior entre cupom e 1º pedido |
| S-32 | Acompanhamento do pedido por link (`/pedido/<token>`): etapas, previsão, Pix |  |
| S-33 | App instalável (PWA): manifest, ícones gerados, service worker, página offline |  |
| S-34 | Avisos no celular (Web Push): "Ativar avisos", preferência de promoções | Exige chaves VAPID |
| S-35 | Resumo dos pedidos do cliente na conta |  |

---

## B. PAINEL DO DONO — ABA POR ABA

### B1. Início
| ID | Funcionalidade |
| --- | --- |
| P-01 | Abrir/fechar a loja na hora e "voltar a seguir o horário" |
| P-02 | Fechamento do dia no próprio Início + imprimir fechamento |
| P-03 | "Tempo agora": ajustar prazo de entrega e de retirada em passos de ±5 min |
| P-04 | Cartões: pedidos pendentes, itens esgotados, promoções no ar |
| P-05 | "Primeiros passos" (trocar senha, pôr fotos, cadastrar bebidas) |
| P-06 | Atalhos (ver site, preços, horário, taxas) |

### B2. Pedidos
| ID | Funcionalidade |
| --- | --- |
| P-07 | Lista dos últimos 100 pedidos, filtro por status, atualização automática a cada 15 s |
| P-08 | Aviso sonoro e alerta no título da aba para pedido novo |
| P-09 | Confirmar / cancelar / "saiu" / "entregue" / voltar para confirmado |
| P-10 | Impressão automática do cupom ao confirmar (térmica) e reimpressão |
| P-11 | Etiqueta do pedido (Zebra, tamanho configurável) |
| P-12 | Marcar "Pix recebido" |
| P-13 | Retirada: "Avisar que está pronto" (push + abre WhatsApp do cliente) |
| P-14 | Notificação automática ao cliente a cada mudança (confirmado, cancelado, Pix, pronto) |
| P-15 | Origem do pedido (site/balcão/mesa/telefone); número que reinicia a cada dia de expediente |
| P-16 | Detalhe: endereço, km, tipo de residência, desconto/cupom, divisão da conta, previsão |

### B3. Entregas (comandas de motoboy)
| ID | Funcionalidade |
| --- | --- |
| P-17 | Fila "Prontos para sair" e criação de comanda para um motoboy |
| P-18 | Comanda impressa (endereços + dinheiro a conferir); impressão automática opcional |
| P-19 | "Na rua": dar baixa quando volta; tirar pedido não entregue da comanda |
| P-20 | Histórico das últimas comandas baixadas |
| P-21 | Cadastro de motoboys (ativar/desativar) |

### B4. Estoque
| ID | Funcionalidade |
| --- | --- |
| P-22 | Liga/desliga rápido de sabores, tamanhos, bebidas, bordas e adicionais (some do site na hora) |
| P-23 | Busca e "desativar todos os encontrados" (ex.: acabou calabresa) |

> Não há controle de quantidade: é só disponível/esgotado.

### B5. Cardápio
| ID | Funcionalidade |
| --- | --- |
| P-24 | Visão geral das categorias; ordenar (↑↓); excluir categoria |
| P-25 | Criar categoria escolhendo o tipo (pizza, doce, lanche, montar, bebida, combo) |
| P-26 | Tamanhos por categoria (nome, nº máx. de sabores, pedaços); renomear tamanho em tudo |
| P-27 | Sabores: nome, descrição, preço por tamanho, ativar, excluir, "aceita borda" (calzone/esfiha) |
| P-28 | Combo: preço, linhas de onde saem os sabores, brindes, pergunta ao cliente |
| P-29 | Complementos grátis ("monte o seu") |
| P-30 | Aparência da categoria no site (ícone, cor, subtítulo, foto) |
| P-31 | Meio a meio com outra categoria |
| P-32 | Combo do dia (dias da semana por item) |
| P-33 | Fotos dos sabores: envio pelo celular, redimensiona e converte para WebP; importação em lote por pasta (CLI) |

### B6. Promoções
| ID | Funcionalidade |
| --- | --- |
| P-34 | Promoção por % ou preço fixo, em categoria inteira ou sabores/tamanho específicos |
| P-35 | Dias da semana + período; pausar/excluir; status (no ar, hoje não, agendada, encerrada) |
| P-36 | Selo, preço riscado e popup (com imagem opcional) no site; exemplo de preço no formulário |

### B7. Cupons
| ID | Funcionalidade |
| --- | --- |
| P-37 | Cupom por % ou R$, pedido mínimo, período, limite de usos, 1 uso por cliente |
| P-38 | Mostrar na vitrine ou só por código; pausar/excluir; cancelamento devolve o uso |

### B8. Fidelidade
| ID | Funcionalidade |
| --- | --- |
| P-39 | Vários cartões de selos: categorias que contam, meta, categoria/tamanho/sabores do prêmio |
| P-40 | Desconto no 1º pedido (% ou R$) |
| P-41 | Gerar nova senha de cliente (também na aba Clientes) |

### B9. Avisos
| ID | Funcionalidade |
| --- | --- |
| P-42 | Campanhas de push: agora ou agendadas, repetir toda semana, público (todos/cadastrados/sumidos), limite semanal |
| P-43 | Agendador interno em segundo plano que dispara as campanhas |

### B10. Bordas e adicionais
| ID | Funcionalidade |
| --- | --- |
| P-44 | Bordas por grupo (CRUD, preços) e regras de onde cada tipo aparece |
| P-45 | Adicionais (CRUD, preço inteira/meia) |

### B11. Entrega (frete)
| ID | Funcionalidade |
| --- | --- |
| P-46 | Modo de cobrança: por bairro **ou** por km |
| P-47 | Tabela de bairros e taxas (CRUD) |
| P-48 | Km: preço/km, taxa fixa até X km, limite máximo, "preço por km de perto" (liga por `KM_NEAR_SLUGS`) |
| P-49 | Localizar a pizzaria no mapa (CEP + número, ou coordenadas coladas do Google Maps) |
| P-50 | Acréscimo para apartamento e condomínio |

### B12. Relatórios
| ID | Funcionalidade |
| --- | --- |
| P-51 | Seletor de período (hoje, mês, datas) com comparação com o período anterior |
| P-52 | **Resumo** |
| P-53 | **Vendas** (por dia, por dia da semana, calendário do mês) |
| P-54 | **Fechamento** do dia (+ impressão) |
| P-55 | **Lucro real** (DRE simples: vendido − maquininha − custo − gastos) |
| P-56 | **Produtos** (por sabor/bebida: quantidade, custo, lucro, markup, curva ABC) |
| P-57 | **Pagamentos** |
| P-58 | **Clientes** |
| P-59 | **Entregas** |
| P-60 | **Gastos** |
| P-61 | **Cancelados** |
| P-62 | Exportar CSV (Excel) e imprimir/PDF |
| P-63 | Ranking de sabores com fração do meio a meio (`OrderItemFlavor`) |

### B13. Custos
| ID | Funcionalidade |
| --- | --- |
| P-64 | Custo em R$ por sabor/tamanho, ou % estimado por linha; custo de borda |
| P-65 | Taxa da maquininha por forma de pagamento (%) |
| P-66 | Custo gravado em cada item na hora da venda (base do lucro) |

### B14. Contas
| ID | Funcionalidade |
| --- | --- |
| P-67 | Lançar gastos por categoria (mercado, gás, aluguel…) e apagar |
| P-68 | Vendido por forma de pagamento × gastos por tipo × "sobrou", por dia ou mês |

### B15. Equipe
| ID | Funcionalidade |
| --- | --- |
| P-69 | Motoboys: forma de pagamento (taxa, por entrega, diária, diária+entrega) e botão "Pagar" |
| P-70 | Funcionários: cadastro, diarista ou mensalista, "Quem trabalhou hoje" |
| P-71 | Pagar funcionário e lançar vale (adiantamento); saldo a pagar no mês |
| P-72 | Pagamentos entram automaticamente em Contas |

### B16. Clientes
| ID | Funcionalidade |
| --- | --- |
| P-73 | Cadastro automático por telefone no 1º pedido; busca; abrir WhatsApp |
| P-74 | Marca quem se cadastrou no site; gerar nova senha |
| P-75 | Apagar dados do cliente (LGPD) mantendo os valores dos relatórios |

### B17. Loja
| ID | Funcionalidade |
| --- | --- |
| P-76 | Dados: nome, tipo de loja, Instagram, slogan, endereço, WhatsApp que recebe pedidos |
| P-77 | Pagamento e pedido: formas aceitas, pedido mínimo |
| P-78 | Pix pelo site: chave, tipo, nome e cidade (gera BR Code estático) |
| P-79 | Impressora: tamanho da etiqueta, papel, tamanho da letra do cupom, impressão automática, comanda do motoboy automática |
| P-80 | Atalho de impressão direta no navegador (sem janela de diálogo) |
| P-81 | Recados no topo do cardápio |
| P-82 | Horário de atendimento por dia da semana (inclui virada de madrugada); abrir/fechar manual |
| P-83 | Tempos de entrega e retirada (mínimo–máximo) |

### B18. Aparência
| ID | Funcionalidade |
| --- | --- |
| P-84 | "Como o site funciona": filtro, sabores numa tela só, bordas agrupadas, layout, tema, barra de info, fotos, oferta de bebida, "mais uma pizza?" |
| P-85 | Cor principal e fonte do nome |
| P-86 | Banners do carrossel (enviar, ordenar, remover) |
| P-87 | Foto do topo e imagem de fundo |
| P-88 | Ícone do app no celular |

### B19. Conta
| ID | Funcionalidade |
| --- | --- |
| P-89 | Trocar a própria senha (a provisória é sinalizada até a troca) |
| P-90 | Usuários do painel: perfis **dono** e **funcionário**, redefinir senha, excluir |
| P-91 | Bloqueio por tentativas de login (15 min após 5 erros) + limite por IP |

### B20. Transversais do painel
| ID | Funcionalidade |
| --- | --- |
| P-92 | "Ver site ↗" (atalho para o site público) |
| P-93 | Ajuda "Como usar esta tela" em cada aba |
| P-94 | Contador de pedidos pendentes na aba Pedidos |

---

## C. PAINEL DO FUNCIONÁRIO
| ID | Funcionalidade |
| --- | --- |
| F-01 | Vê só Pedidos, Entregas e Estoque |
| F-02 | Opera pedidos (confirmar/cancelar/avisar, Pix recebido, etiqueta), lança pedido no PDV, abre a TV da retirada e dá baixa em comandas |
| F-03 | Trocar a própria senha ("Minha senha") |

## D. TELAS ESCONDIDAS (não aparecem como aba)
| ID | Funcionalidade | Onde se chega |
| --- | --- | --- |
| X-01 | **PDV**: lançar pedido de balcão, mesa ou telefone/WhatsApp (entrega opcional), com taxa manual | Botão em Pedidos |
| X-02 | Cliente no PDV: busca pelo telefone, mostra nome e selos; pizza grátis e 1º pedido marcáveis | PDV |
| X-03 | Frete por km dentro do PDV | PDV |
| X-04 | **TV da retirada**: painel "Preparando / Pronto" com atualização automática | Link em Pedidos |
| X-05 | Etiqueta do pedido e da comanda (Zebra) | Pedidos / Entregas |
| X-06 | Impressão do fechamento do dia | Início / Relatórios |
| X-07 | Rotas de dados do auto-refresh (`/pedidos/novos`, `/retirada/tv/dados`) | interno |

## E. PLATAFORMA (`/plataforma/`) — painel de quem vende o SaaS
| ID | Funcionalidade |
|---|---|
| L-01 | Login separado do operador (com bloqueio) e troca de senha |
| L-02 | Lista de lojas com status |
| L-03 | Criar loja nova (slug, nome, WhatsApp) + usuário do dono com senha provisória fácil de ditar |
| L-04 | Copiar o cardápio de outra loja (categorias, sabores, preços, fotos, bordas, adicionais) |
| L-05 | Suspender / reativar a loja (site e painel saem do ar com página "suspenso") |
| L-06 | Redefinir a senha do dono |
| L-07 | Abrir o painel da loja como o dono (suporte) e anotações internas (contato, valor, vencimento) |

## F. TRANSVERSAL / INFRA
| ID | Funcionalidade | Observação |
|---|---|---|
| T-01 | Multi-tenant por slug (`/<slug>/`, `/<slug>/admin/`) | Isolamento por `tenant_id` em todas as consultas |
| T-02 | Segurança: hash de senha, CSRF, sessão de 12 h, cookie seguro, throttle de login, preços recalculados no servidor | |
| T-03 | Carga inicial por JSON (`seed.py`) e CLI: `create-admin`, `create-platform-admin`, `import-photos`, `import-static-banners`, `importar-enderecos` | |
| T-04 | Banco de endereços do IBGE (CNEFE) por cidade, para achar o número exato da casa | Pesado; só serve ao frete por km |
| T-05 | Prévia estática em um HTML único (`build_static_preview.py`) | Ferramenta de venda |
| T-06 | Páginas de erro em português (CSRF expirado, arquivo grande) | |
| T-07 | Deploy Docker + Fly.io (SQLite em volume; PostgreSQL suportado); migrações Alembic (40 versões) | |
| T-08 | Fotos em WebP no volume (`/uploads/`), nome com hash para cache | |
| T-09 | Suíte de testes (~731) | |

---

## G. Peso aproximado por bloco (linhas de código dedicadas)

| Bloco | Principais arquivos | ≈ Linhas |
|---|---|---|
| Relatórios + custos | `report_book`, `reports`, `costs`, `templates/admin/reports/*` | ~1.100 |
| Frete por km + endereços IBGE | `geo`, `addresses`, partes de `admin.py`/`public.py` | ~850 |
| Financeiro (Contas + Equipe) | `finance`, `routes/finance`, templates | ~650 |
| Push / app / campanhas | `push`, `push_admin`, `sw.js`, PWA em `public.py` | ~600 |
| Fidelidade + 1º pedido | `loyalty`, `loyalty_admin`, partes do JS | ~550 |
| Promoções + cupons | `promotions`, `promos`, `coupons` (serviço e rota) | ~700 |
| Motoboys / comandas | `dispatch` + templates + etiqueta | ~450 |
| PDV (balcão/mesa/telefone) | `pos.py`, `pos.js` (441), `pos.html` | ~600 |
| Plataforma (SaaS) | `platform`, `tenant_setup`, templates | ~450 |
| Núcleo (cardápio, preço, pedido, WhatsApp, Pix) | `models`, `pricing`, `order_create`, `delivery.js`, `menu_data`, `pix`, `hours` | ~3.500 |

(Estimativas por soma de arquivos; não são medição exata.)

## H. Dependências que importam na hora de cortar
1. **`place_order()`** (`order_create.py`) junta frete, fidelidade, 1º pedido, cupom, promoção, custo e Pix num único fluxo.
   Tirar fidelidade, cupom, promoção ou km exige limpar esse fluxo e o `pricing.py`.
2. **Fidelidade ↔ Clientes ↔ Conta do cliente ↔ PDV**: o PDV mostra selos e 1º pedido; sem fidelidade, o cadastro do cliente perde a razão de ser.
3. **Relatórios ↔ Custos ↔ Contas ↔ Equipe ↔ Motoboys**: o "Lucro real" usa custos, taxa da maquininha e gastos; pagar motoboy/funcionário vira gasto.
4. **Push ↔ Pedidos**: confirmar, cancelar e "pronto" disparam push; a fidelidade também.
5. **Combo do dia, combo (metro), monte o seu, lanche** moram no mesmo modelo `Category/Product/Variant` e no mesmo `delivery.js`.
6. **Esquema do banco**: colunas de funções cortadas continuam nas 40 migrações. Para o SaaS enxuto, vale considerar uma migração
   inicial nova e limpa em vez de carregar todo o histórico.
7. **Rastreio, Pix e dividir a conta** são pequenos e quase independentes (baixo custo de manter).

## I. Pontos de dor percebidos no painel (a partir dos prints)
- **19 abas** em duas linhas; seis são só "configurar" (Bordas e adicionais, Entrega, Custos, Loja, Aparência, Conta) e poderiam
  virar uma área *Configurações*.
- Nomes parecidos para assuntos diferentes: **Entregas** (comandas), **Entrega** (frete) e **Equipe** (pagamento de motoboy).
- **Promoções**, **Cupons**, **Fidelidade** e **Avisos** são quatro abas de marketing separadas.
- Financeiro espalhado em **Relatórios** (10 sub-relatórios), **Custos**, **Contas** e **Equipe**.
- **Início** mistura operação (abrir/fechar, tempos), gestão (fechamento) e onboarding ("Primeiros passos").
- "**Estoque**" é liga/desliga, não controle de estoque; o nome pode confundir.
