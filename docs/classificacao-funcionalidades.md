# Classificação das funcionalidades: Essencial · Relevante · Opcional

Base: [levantamento-funcionalidades.md](levantamento-funcionalidades.md) (155 funcionalidades). Esta classificação cruza **o que o mercado oferece** (pesquisa em sites e páginas de produto de concorrentes), **o que o único cliente real pediu** (histórico do projeto) e **o impacto na operação de uma pizzaria**.

> **Atualização (12/11/2026):** as decisões de produto em [decisoes-produto.md](decisoes-produto.md) mudam parte desta
> classificação (público = qualquer delivery; gestão financeira, frete por km e motoboys ficam; WhatsApp continua gratuito, sem API).
> Esta página continua sendo a leitura do mercado feita antes dessas decisões.

## 1. Resumo

| Classe | Qtde | Significado |
|---|---|---|
| **Essencial** | 52 | Sem isso a pizzaria não consegue vender/operar pelo canal próprio, ou o produto não se sustenta como SaaS. Aparece em praticamente todos os concorrentes. |
| **Relevante** | 54 | Está na maioria dos concorrentes e traz valor claro (retenção, ticket médio, gestão), mas a loja funciona sem. Entra na versão enxuta se o público-alvo realmente usar. |
| **Opcional** | 49 | Nicho, pedido de uma única loja, pouca evidência de demanda ou custo alto de manter. Candidata a sair ou a módulo à parte. |

| Área | Essencial | Relevante | Opcional |
|---|---|---|---|
| A. Site do cliente | 12 | 11 | 12 |
| B. Painel do dono | 27 | 35 | 32 |
| C. Painel do funcionário | 1 | 2 | 0 |
| D. Telas escondidas | 2 | 2 | 3 |
| E. Plataforma | 5 | 2 | 0 |
| F. Transversal / infra | 5 | 2 | 2 |

## 2. Como classifiquei (critérios)

- **Essencial**: (a) é o fluxo de pedido de pizzaria (tamanho, meio a meio, borda, adicionais, bebida, entrega/retirada, WhatsApp), ou (b) o dono precisa para operar o dia a dia (receber, confirmar, imprimir, pausar item, horário), ou (c) é requisito de plataforma/segurança. Regra prática: se quase todos os concorrentes têm **e** o dono sente falta no mesmo dia.
- **Relevante**: concorrentes grandes têm (fidelidade, cupom, relatórios, motoboy, mapa de frete), mas uma pizzaria pequena vende sem isso.
- **Opcional**: feito para uma loja só (loja piloto), nenhum concorrente cita, ou depende de trabalho pesado do dono (ficha técnica, folha de pagamento).
- Quando um item mistura partes de classes diferentes (ex.: frete por bairro × por km), classifiquei pela parte principal e expliquei a divisão no motivo.

## 3. Fontes e limites da evidência

**Pedidos de cliente (interno).** O histórico do projeto (75 commits, 06/10 a 09/11/2026) mostra que quase tudo veio de **uma loja**, a loja piloto. Exemplos: 'Relatório 26/10' com 32 itens de homologação, impressoras Bematech MP-4200 e Zebra, 'combo de preço fixo', 'previsão de entrega como no iFood', 'preço por km para perto' (só para a loja piloto), vídeo 'como pedir' (só para a loja piloto). Isso prova que o dono usa, mas **não** prova que outras pizzarias vão querer.

**Concorrentes e apps (externo).** Páginas oficiais e blogs de: Anota AI, Goomer, OlaClick, Consumer/MenuDino, Delivery Direto, Brendi, Expresso Delivery, Sischef, Delivex, Foomy, Food Sistemas, KCMS, 4Ticket, Controle na Mão, Rei do Delivery, ClickPede, Mostralo, Xefo/Foodi, Codech, Fidelimax. Pesquisa feita em 11/11/2026.

**Limites que você deve ter em mente:**
- Quase tudo vem de **material de venda dos próprios fornecedores**: mostra o que eles oferecem, não o que os clientes realmente usam. Não encontrei dados independentes de uso por funcionalidade.
- Números de resultado (aumento de recompra, redução de ligações) são promessas de fornecedores e **não usei como prova**.
- A amostra de cliente real é **uma** pizzaria. Antes de cortar algo marcado Relevante, vale perguntar a 3 a 5 donos de pizzaria.
- Associar cada funcionalidade a um pedido da loja piloto é **inferência pelas mensagens de commit**; não há registro formal dos pedidos do cliente.
- Não houve telemetria: não sei quais telas a loja piloto realmente abre. Se tiver acesso, um mês de logs de acesso do painel melhoraria esta classificação.

## 4. Classificação completa

Ordem: primeiro todas as **Essenciais**, depois as **Relevantes** e por último as **Opcionais**. Dentro de cada classe, as funcionalidades seguem agrupadas por área.

### 4.1. 🟢 Essenciais (52)

#### A. Site do cliente

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| S-01 | Cabeçalho com logo/nome, slogan, foto do topo e carrossel de banners | 🟢 Essencial | Marca (logo/nome) é básica em todos os cardápios próprios (Goomer, Anota AI, Delivex, Expresso). O carrossel de banners é o detalhe opcional. |
| S-03 | Status aberto/fechado atualizado sem recarregar (/api/status) | 🟢 Essencial | Horário de funcionamento e loja fechada são requisito de todo canal próprio (Codech: 'horário configurável'). |
| S-05 | Busca/filtro do cardápio e navegação por categorias | 🟢 Essencial | Navegar por categorias é básico. A caixa de busca/filtro é só conforto. |
| S-06 | Cartões por categoria com "a partir de R$", foto, selo e preço riscado de promoção | 🟢 Essencial | Foto, descrição e preço por item são o centro do cardápio digital (Anota AI: 'fotografe as pizzas mais pedidas'). |
| S-12 | Tamanho e de 1 a N sabores (meio a meio) — cobra o sabor mais caro | 🟢 Essencial | Meio a meio cobrando o sabor mais caro: citado por Rei do Delivery, Brendi, Anota AI, ClickPede, Consumer (até 8 sabores), Food Sistemas, Delivex. É a razão de existir de um sistema para pizzaria. |
| S-14 | Borda recheada (grupos), com regras de onde aparece (por tamanho/categoria) | 🟢 Essencial | Borda recheada com preço por tamanho: 'o adicional que mais vende' (Mostralo). Todos os sistemas de pizzaria têm. Regras 'onde aparece' são refinamento. |
| S-15 | Adicionais por ingrediente (inteira/meia), máximo por pizza | 🟢 Essencial | Adicionais pagos por pizza: Mostralo, Foodi, Food Sistemas ('adicionais por metade'), ClickPede. |
| S-19 | Bebidas com quantidade e tela "Quer uma bebida?" depois da borda | 🟢 Essencial | Bebida é item de qualquer cardápio de pizzaria; oferecer na finalização é a prática recomendada (Foodi, Brendi). |
| S-22 | Cesta (lateral no desktop, barra no celular) e checkout: entrega ou retirada, endereço, troco, observações | 🟢 Essencial | Cesta e checkout com entrega/retirada, endereço, troco e observação: em todos os concorrentes. |
| S-23 | Frete por bairro (tabela) ou por km (CEP → ViaCEP → mapa → rota); acréscimo apartamento/condomínio; "a combinar" | 🟢 Essencial | Taxa por bairro é o mínimo (Expresso, Sischef, Delivex). Por km/mapa é relevante (Sischef, Delivex, Controle na Mão); acréscimo apto/condomínio é opcional. |
| S-25 | Pagamento: Dinheiro (com troco), Pix (QR Code + copia e cola), Débito, Crédito; dividir a conta em partes iguais | 🟢 Essencial | Dinheiro/cartão na entrega + Pix. ATENÇÃO: o mercado já oferece Pix automático e cartão online (Anota AI, Expresso, Codech, Delivex, 4Ticket); o Pix daqui é manual (ver lacunas). Dividir a conta é opcional. |
| S-26 | Envio: grava o pedido (idempotente) e abre o WhatsApp da loja com a mensagem pronta; número do pedido; previsão de entrega/retirada | 🟢 Essencial | Gravar o pedido e abrir o WhatsApp com mensagem pronta é o fluxo mais comum de cardápio sem comissão (Rei do Delivery, ClickPede, Brendi, Codech). |

#### B. Painel do dono

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| P-01 | Abrir/fechar a loja na hora e "voltar a seguir o horário" | 🟢 Essencial | Abrir/fechar a loja na hora (feriado, imprevisto, pico). |
| P-07 | Lista dos últimos 100 pedidos, filtro por status, atualização automática a cada 15 s | 🟢 Essencial | Painel de pedidos em tempo real é o núcleo de toda plataforma (Codech, Foomy, Expresso). |
| P-08 | Aviso sonoro e alerta no título da aba para pedido novo | 🟢 Essencial | Aviso sonoro de pedido novo (Foomy: 'tela da cozinha com aviso sonoro'). |
| P-09 | Confirmar / cancelar / "saiu" / "entregue" / voltar para confirmado | 🟢 Essencial | Confirmar, cancelar, saiu, entregue: ciclo básico do pedido. |
| P-10 | Impressão automática do cupom ao confirmar (térmica) e reimpressão | 🟢 Essencial | Impressão automática ao aceitar: Delivex, Expresso, Consumer, Sischef. A loja piloto configurou bobina 80 mm (17/10) e várias correções de cupom. |
| P-12 | Marcar "Pix recebido" | 🟢 Essencial | Hoje o Pix é conferido à mão. Essencial enquanto não houver Pix automático; some quando houver confirmação automática. |
| P-16 | Detalhe: endereço, km, tipo de residência, desconto/cupom, divisão da conta, previsão | 🟢 Essencial | Detalhe do pedido completo (endereço, itens, pagamento) é básico. |
| P-22 | Liga/desliga rápido de sabores, tamanhos, bebidas, bordas e adicionais (some do site na hora) | 🟢 Essencial | Pausar item esgotado: básico (Rei do Delivery, Mostralo). |
| P-24 | Visão geral das categorias; ordenar (↑↓); excluir categoria | 🟢 Essencial | Organizar categorias do cardápio. |
| P-25 | Criar categoria escolhendo o tipo (pizza, doce, lanche, montar, bebida, combo) | 🟢 Essencial | Criar categoria (pizza, doce, bebida). |
| P-26 | Tamanhos por categoria (nome, nº máx. de sabores, pedaços); renomear tamanho em tudo | 🟢 Essencial | Tamanhos com limite de sabores: todos os sistemas de pizzaria. |
| P-27 | Sabores: nome, descrição, preço por tamanho, ativar, excluir, "aceita borda" (calzone/esfiha) | 🟢 Essencial | Cadastro de sabores e preços. |
| P-33 | Fotos dos sabores: envio pelo celular, redimensiona e converte para WebP; importação em lote por pasta (CLI) | 🟢 Essencial | Enviar foto do sabor pelo celular é o que torna o cardápio vendedor. Importação em lote por CLI é opcional. |
| P-44 | Bordas por grupo (CRUD, preços) e regras de onde cada tipo aparece | 🟢 Essencial | Cadastro de bordas e preços. |
| P-45 | Adicionais (CRUD, preço inteira/meia) | 🟢 Essencial | Cadastro de adicionais e preços. |
| P-46 | Modo de cobrança: por bairro ou por km | 🟢 Essencial | Escolher bairro ou km: bairro é essencial, km é relevante (S-23). |
| P-47 | Tabela de bairros e taxas (CRUD) | 🟢 Essencial | Tabela de bairros e taxas. |
| P-52 | Resumo | 🟢 Essencial | Resumo de vendas, pedidos e ticket médio: todo concorrente tem (Foomy, Food Sistemas). |
| P-76 | Dados: nome, tipo de loja, Instagram, slogan, endereço, WhatsApp que recebe pedidos | 🟢 Essencial | Dados da loja e WhatsApp que recebe pedidos. |
| P-77 | Pagamento e pedido: formas aceitas, pedido mínimo | 🟢 Essencial | Formas de pagamento aceitas e pedido mínimo. |
| P-79 | Impressora: tamanho da etiqueta, papel, tamanho da letra do cupom, impressão automática, comanda do motoboy automática | 🟢 Essencial | Impressão: papel 80/58 mm e impressão automática. Etiqueta Zebra e comanda automática são opcionais. |
| P-82 | Horário de atendimento por dia da semana (inclui virada de madrugada); abrir/fechar manual | 🟢 Essencial | Horário por dia da semana (inclui madrugada). |
| P-83 | Tempos de entrega e retirada (mínimo–máximo) | 🟢 Essencial | Tempo de entrega/retirada: 'prazo' é exibido por todos os concorrentes. |
| P-89 | Trocar a própria senha (a provisória é sinalizada até a troca) | 🟢 Essencial | Trocar senha provisória. |
| P-91 | Bloqueio por tentativas de login (15 min após 5 erros) + limite por IP | 🟢 Essencial | Bloqueio contra tentativa de senha: segurança básica. |
| P-92 | "Ver site ↗" (atalho para o site público) | 🟢 Essencial | Atalho para o site. |
| P-94 | Contador de pedidos pendentes na aba Pedidos | 🟢 Essencial | Contador de pedidos pendentes. |

#### C. Painel do funcionário

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| F-03 | Trocar a própria senha ("Minha senha") | 🟢 Essencial | Trocar a própria senha. |

#### D. Telas escondidas

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| X-01 | PDV: lançar pedido de balcão, mesa ou telefone/WhatsApp (entrega opcional), com taxa manual | 🟢 Essencial | Lançar pedido de telefone/balcão: Brendi, KCMS, Expresso e Consumer centralizam telefone, WhatsApp e balcão. Mesa é opcional. |
| X-07 | Rotas de dados do auto-refresh (/pedidos/novos, /retirada/tv/dados) | 🟢 Essencial | Rotas internas de atualização. |

#### E. Plataforma

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| L-01 | Login separado do operador (com bloqueio) e troca de senha | 🟢 Essencial | Acesso do operador do SaaS. |
| L-02 | Lista de lojas com status | 🟢 Essencial | Visão das lojas clientes. |
| L-03 | Criar loja nova (slug, nome, WhatsApp) + usuário do dono com senha provisória fácil de ditar | 🟢 Essencial | Criar loja com dono: núcleo do SaaS (hoje manual). |
| L-05 | Suspender / reativar a loja (site e painel saem do ar com página "suspenso") | 🟢 Essencial | Suspender/reativar: necessário para cobrança e inadimplência. |
| L-06 | Redefinir a senha do dono | 🟢 Essencial | Redefinir senha do dono: suporte básico. |

#### F. Transversal / infra

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| T-01 | Multi-tenant por slug (/<slug>/, /<slug>/admin/) | 🟢 Essencial | Multi-tenant por loja. |
| T-02 | Segurança: hash de senha, CSRF, sessão de 12 h, cookie seguro, throttle de login, preços recalculados no servidor | 🟢 Essencial | Segurança de senhas, CSRF, preço recalculado no servidor. |
| T-07 | Deploy Docker + Fly.io (SQLite em volume; PostgreSQL suportado); migrações Alembic (40 versões) | 🟢 Essencial | Deploy, banco e migrações. |
| T-08 | Fotos em WebP no volume (/uploads/), nome com hash para cache | 🟢 Essencial | Armazenamento e otimização de fotos. |
| T-09 | Suíte de testes (~731) | 🟢 Essencial | Testes automatizados. |

### 4.2. 🟡 Relevantes (54)

#### A. Site do cliente

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| S-02 | Barra "Aberto/Fechado · tempo de entrega · formas de pagamento" | 🟡 Relevante | Aberto/fechado + prazo + pagamentos na vitrine reduz dúvida; concorrentes mostram horário e prazo. Não impede vender. |
| S-07 | Layout grade ou lista; tema claro/escuro; cor principal; fonte do nome (7 fontes) | 🟡 Relevante | Cor e logo da marca: Expresso, Foomy e Delivex vendem 'a sua marca'. Escolha de 7 fontes e layout grade/lista é excesso. |
| S-16 | Combo de preço fixo com até N sabores, brindes e pergunta ao cliente (ex.: sabor do refrigerante) | 🟡 Relevante | Combos de preço fechado aparecem em Mostralo, Food Sistemas, Expresso e Brendi como alavanca de ticket médio. |
| S-21 | Foto do sabor na lista; "vale no seu prêmio" nos sabores da fidelidade | 🟡 Relevante | Foto do sabor na escolha reduz dúvida e é padrão em cardápios digitais; já coberto em S-06. |
| S-24 | Pedido mínimo | 🟡 Relevante | Pedido mínimo configurável (Codech, Expresso, Mostralo); protege a margem, mas não bloqueia a venda. |
| S-27 | Cadastro/login por telefone + senha numérica (PIN), bloqueio por tentativas, troca de senha | 🟡 Relevante | Cadastro do cliente/base própria é o argumento central contra o iFood (Delivery Direto, Codech, Consumer). Login por telefone + PIN é uma forma simples. |
| S-28 | Endereço e dados salvos / preenchidos automaticamente no checkout | 🟡 Relevante | Endereço salvo agiliza a recompra; depende de S-27. |
| S-29 | Cartões de selos no site (progresso, "chegando", prêmio) e pizza grátis no checkout | 🟡 Relevante | Fidelidade é comum (Goomer, Expresso, Consumer, Delivery Direto, Fidelimax). Pizzarias costumam funcionar melhor com pontos/selos (Brendi). |
| S-30 | Desconto no 1º pedido de quem se cadastra | 🟡 Relevante | Cupom/desconto de primeira compra no canal próprio: Expresso (OLA10), Codech, Mostralo. |
| S-31 | Cupom digitado no pagamento (valida e mostra prévia) | 🟡 Relevante | Cupom por código: Codech, Consumer, Delivery Direto, Expresso, Mostralo. Quase essencial para migrar clientes do iFood. |
| S-32 | Acompanhamento do pedido por link (/pedido/<token>): etapas, previsão, Pix | 🟡 Relevante | Acompanhamento/aviso de status reduz 'cadê meu pedido' (Delivex, Mais PDV, Quantum). No mercado o canal dominante é WhatsApp, não link. |

#### B. Painel do dono

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| P-02 | Fechamento do dia no próprio Início + imprimir fechamento | 🟡 Relevante | Resumo e fechamento do dia no início: dono de pizzaria quer ver 'quanto vendi hoje' (relatórios de Foomy, Food Sistemas). |
| P-03 | "Tempo agora": ajustar prazo de entrega e de retirada em passos de ±5 min | 🟡 Relevante | Ajustar prazo na noite cheia: pedido de rotina do dono (previsão 'como no iFood', loja piloto 19/10). |
| P-05 | "Primeiros passos" (trocar senha, pôr fotos, cadastrar bebidas) | 🟡 Relevante | Checklist de primeiros passos: importante para onboarding self-service de um SaaS. |
| P-13 | Retirada: "Avisar que está pronto" (push + abre WhatsApp do cliente) | 🟡 Relevante | Avisar retirada pronta: útil para balcão; loja piloto (09/11). |
| P-14 | Notificação automática ao cliente a cada mudança (confirmado, cancelado, Pix, pronto) | 🟡 Relevante | Avisar o cliente a cada etapa: padrão (Delivex, Mais PDV); falta o canal WhatsApp. |
| P-15 | Origem do pedido (site/balcão/mesa/telefone); número que reinicia a cada dia de expediente | 🟡 Relevante | Origem do pedido (site/balcão/telefone) e número que zera por dia: necessário para relatórios por canal (Controle na Mão). |
| P-17 | Fila "Prontos para sair" e criação de comanda para um motoboy | 🟡 Relevante | Atribuir pedidos a motoboy: Sischef, Delivex, Consumer (app do entregador). |
| P-18 | Comanda impressa (endereços + dinheiro a conferir); impressão automática opcional | 🟡 Relevante | Comanda do motoboy impressa com dinheiro a conferir: Sischef calcula o acerto; loja piloto (16/10). |
| P-19 | "Na rua": dar baixa quando volta; tirar pedido não entregue da comanda | 🟡 Relevante | Baixa na volta do motoboy / acerto do caixa: Sischef, Delivex. |
| P-21 | Cadastro de motoboys (ativar/desativar) | 🟡 Relevante | Cadastro de motoboys: pré-requisito das comandas. |
| P-23 | Busca e "desativar todos os encontrados" (ex.: acabou calabresa) | 🟡 Relevante | Desativar vários itens por ingrediente: ganho de tempo; pizzaria tem muito sabor com o mesmo ingrediente. |
| P-28 | Combo: preço, linhas de onde saem os sabores, brindes, pergunta ao cliente | 🟡 Relevante | Configurar combos: ver S-16. |
| P-34 | Promoção por % ou preço fixo, em categoria inteira ou sabores/tamanho específicos | 🟡 Relevante | Promoções por categoria/sabor/tamanho: 'terça da pizza', promoções automáticas (Food Sistemas, Expresso: 8 tipos). |
| P-35 | Dias da semana + período; pausar/excluir; status (no ar, hoje não, agendada, encerrada) | 🟡 Relevante | Dia da semana e período: é a mecânica da 'terça da pizza'. |
| P-37 | Cupom por % ou R$, pedido mínimo, período, limite de usos, 1 uso por cliente | 🟡 Relevante | Cupom com valor/percentual, mínimo, validade, limite: Codech, Consumer, Mostralo. |
| P-39 | Vários cartões de selos: categorias que contam, meta, categoria/tamanho/sabores do prêmio | 🟡 Relevante | Cartão de selos: Goomer, Expresso, Consumer. Vários cartões com prêmio por sabor é complexidade acima do necessário. |
| P-40 | Desconto no 1º pedido (% ou R$) | 🟡 Relevante | Desconto de 1º pedido: comum e simples (Expresso, Mostralo). |
| P-41 | Gerar nova senha de cliente (também na aba Clientes) | 🟡 Relevante | Reset de senha do cliente: necessário se houver conta com PIN. |
| P-48 | Km: preço/km, taxa fixa até X km, limite máximo, "preço por km de perto" (liga por KM_NEAR_SLUGS) | 🟡 Relevante | Parâmetros do frete por km: Sischef, Delivex, Controle na Mão. 'Preço por km de perto' é só loja piloto (09/11). |
| P-49 | Localizar a pizzaria no mapa (CEP + número, ou coordenadas coladas do Google Maps) | 🟡 Relevante | Localizar a loja no mapa: pré-requisito do frete por km. |
| P-51 | Seletor de período (hoje, mês, datas) com comparação com o período anterior | 🟡 Relevante | Período e comparação com o anterior: padrão em dashboards (Foomy +18% vs. sexta passada). |
| P-53 | Vendas (por dia, por dia da semana, calendário do mês) | 🟡 Relevante | Vendas por dia, horário e dia da semana: Foomy e Food Sistemas citam horário de pico. |
| P-54 | Fechamento do dia (+ impressão) | 🟡 Relevante | Fechamento do dia: loja piloto pediu cupom de fechamento (30/10). |
| P-56 | Produtos (por sabor/bebida: quantidade, custo, lucro, markup, curva ABC) | 🟡 Relevante | Sabores mais vendidos / curva ABC: Food Sistemas ('sabores mais pedidos, borda mais vendida'). |
| P-58 | Clientes | 🟡 Relevante | Clientes novos/recorrentes/sumidos: base própria é o ativo do canal direto (Brendi: segmentação). |
| P-62 | Exportar CSV (Excel) e imprimir/PDF | 🟡 Relevante | Exportar planilha/imprimir: pedido comum do contador. |
| P-63 | Ranking de sabores com fração do meio a meio (OrderItemFlavor) | 🟡 Relevante | Ranking de sabores com fração do meio a meio: dado para decisão de cardápio. |
| P-73 | Cadastro automático por telefone no 1º pedido; busca; abrir WhatsApp | 🟡 Relevante | Cadastro automático por telefone: construir base própria (Delivery Direto, Codech). |
| P-75 | Apagar dados do cliente (LGPD) mantendo os valores dos relatórios | 🟡 Relevante | Apagar dados do cliente (LGPD): obrigação legal. |
| P-78 | Pix pelo site: chave, tipo, nome e cidade (gera BR Code estático) | 🟡 Relevante | Chave Pix e QR Code: o mercado migrou para Pix automático (ver lacunas), mas o QR estático resolve hoje sem custo. |
| P-80 | Atalho de impressão direta no navegador (sem janela de diálogo) | 🟡 Relevante | Impressão direta sem diálogo: dor real de quem imprime pedido (Delivex oferece programa de impressão). |
| P-85 | Cor principal e fonte do nome | 🟡 Relevante | Cor da marca; escolha de fonte é opcional. |
| P-86 | Banners do carrossel (enviar, ordenar, remover) | 🟡 Relevante | Banners (promoções, combos): Mostralo cita 'banners'; a loja piloto usa 3 banners. |
| P-90 | Usuários do painel: perfis dono e funcionário, redefinir senha, excluir | 🟡 Relevante | Perfis dono/atendente: Delivex tem dono, gerente e atendente com registro de quem fez o quê. |
| P-93 | Ajuda "Como usar esta tela" em cada aba | 🟡 Relevante | Ajuda em cada tela: ajuda no onboarding self-service. |

#### C. Painel do funcionário

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| F-01 | Vê só Pedidos, Entregas e Estoque | 🟡 Relevante | Visão restrita para atendente (Delivex). |
| F-02 | Opera pedidos (confirmar/cancelar/avisar, Pix recebido, etiqueta), lança pedido no PDV, abre a TV da retirada e dá baixa em comandas | 🟡 Relevante | Operar pedidos, PDV e entregas sem acesso a configurações. |

#### D. Telas escondidas

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| X-02 | Cliente no PDV: busca pelo telefone, mostra nome e selos; pizza grátis e 1º pedido marcáveis | 🟡 Relevante | Puxar cliente pelo telefone (nome, endereço): loja piloto (05/11). |
| X-03 | Frete por km dentro do PDV | 🟡 Relevante | Frete por km no PDV: acompanha S-23. |

#### E. Plataforma

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| L-04 | Copiar o cardápio de outra loja (categorias, sabores, preços, fotos, bordas, adicionais) | 🟡 Relevante | Copiar cardápio: acelera onboarding (Consumer e Brendi vendem 'implantação em 48h' e importação de cardápio). |
| L-07 | Abrir o painel da loja como o dono (suporte) e anotações internas (contato, valor, vencimento) | 🟡 Relevante | Entrar no painel da loja para suporte. |

#### F. Transversal / infra

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| T-03 | Carga inicial por JSON (seed.py) e CLI: create-admin, create-platform-admin, import-photos, import-static-banners, importar-enderecos | 🟡 Relevante | Seed/CLI: ferramentas internas; num SaaS o cadastro vira self-service. |
| T-06 | Páginas de erro em português (CSRF expirado, arquivo grande) | 🟡 Relevante | Mensagens de erro claras em português. |

### 4.3. ⚪ Opcionais (49)

#### A. Site do cliente

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| S-04 | Recados no topo do cardápio (até 10) | ⚪ Opcional | Recados no topo: nenhum concorrente cita como diferencial; o dono resolve com banner ou descrição. |
| S-08 | Combo do dia: faixa de fotos no topo, só nos dias da semana configurados, um toque põe na cesta | ⚪ Opcional | Combo do dia por dia da semana: loja piloto (09/11). Parecido com 'terça da pizza' de concorrentes, mas já coberto por promoções. |
| S-09 | Vídeo "Como pedir" (botão opcional) | ⚪ Opcional | Vídeo 'Como pedir' só existe para a loja piloto (variável HOWTO_VIDEO). |
| S-10 | Aviso/popup de promoção ao entrar no site | ⚪ Opcional | Popup de promoção ao entrar: nenhuma evidência de demanda; selo e preço riscado já comunicam. |
| S-11 | Vitrine de cupons no topo ("Pegar") | ⚪ Opcional | Vitrine de cupons com 'Pegar': concorrentes usam cupom por código/primeira compra, não vitrine. |
| S-13 | Meio a meio entre linhas diferentes (ex.: Premium com Doces), configurável por categoria | ⚪ Opcional | Meio a meio entre linhas de preço diferentes (Premium com Doce): regra específica da loja piloto (09/11). |
| S-17 | "Monte o seu" (açaí/marmita): tamanho + complementos grátis até N + extras pagos | ⚪ Opcional | 'Monte o seu' (açaí/marmita) serve a outro segmento; decisão de posicionamento (ver seção 5). |
| S-18 | Lanche/porção/prato com preço por tamanho e adicionais | ⚪ Opcional | Lanche/porção/prato: idem; só vale se o SaaS for para qualquer delivery, não só pizzaria. |
| S-20 | "Quer pedir mais alguma pizza?"; sabores numa tela só ou uma por tela | ⚪ Opcional | 'Mais uma pizza?' e fluxo de sabores numa tela só: ajustes de UX sob medida (loja piloto). |
| S-33 | App instalável (PWA): manifest, ícones gerados, service worker, página offline | ⚪ Opcional | PWA instalável: a Delivex permite adicionar à tela inicial, mas o cardápio abre no navegador sem app; Foomy e Expresso vendem app nativo. Ganho incremental. |
| S-34 | Avisos no celular (Web Push): "Ativar avisos", preferência de promoções | ⚪ Opcional | Web Push: concorrentes avisam por WhatsApp; push no iPhone só com app instalado. Mantém custo de VAPID e agendador. |
| S-35 | Resumo dos pedidos do cliente na conta | ⚪ Opcional | Histórico de pedidos na conta: conforto, não decide a compra. |

#### B. Painel do dono

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| P-04 | Cartões: pedidos pendentes, itens esgotados, promoções no ar | ⚪ Opcional | Cartões de atalho (pendentes, esgotados, promoções): redundantes com as abas. |
| P-06 | Atalhos (ver site, preços, horário, taxas) | ⚪ Opcional | Atalhos de navegação: conveniência. |
| P-11 | Etiqueta do pedido (Zebra, tamanho configurável) | ⚪ Opcional | Etiqueta Zebra: hardware específico da loja piloto (16/10); concorrentes imprimem em térmica 58/80 mm. |
| P-20 | Histórico das últimas comandas baixadas | ⚪ Opcional | Histórico de comandas baixadas: relatório de entregas já cobre. |
| P-29 | Complementos grátis ("monte o seu") | ⚪ Opcional | Complementos grátis do 'monte o seu': só para açaí/marmita. |
| P-30 | Aparência da categoria no site (ícone, cor, subtítulo, foto) | ⚪ Opcional | Ícone, cor e foto do título de cada categoria: personalização fina. |
| P-31 | Meio a meio com outra categoria | ⚪ Opcional | Meio a meio entre categorias: regra da loja piloto. |
| P-32 | Combo do dia (dias da semana por item) | ⚪ Opcional | Combo do dia: ver S-08. |
| P-36 | Selo, preço riscado e popup (com imagem opcional) no site; exemplo de preço no formulário | ⚪ Opcional | Popup e imagem da promoção: enfeite. |
| P-38 | Mostrar na vitrine ou só por código; pausar/excluir; cancelamento devolve o uso | ⚪ Opcional | Vitrine no site e pausar/excluir: refinamentos. |
| P-42 | Campanhas de push: agora ou agendadas, repetir toda semana, público (todos/cadastrados/sumidos), limite semanal | ⚪ Opcional | Campanhas push: o mercado dispara por WhatsApp (Expresso, Sisfood, Delivex: R$ 0,05/mensagem). Push é canal de nicho. |
| P-43 | Agendador interno em segundo plano que dispara as campanhas | ⚪ Opcional | Agendador interno: só existe para as campanhas push. |
| P-50 | Acréscimo para apartamento e condomínio | ⚪ Opcional | Acréscimo para apartamento/condomínio: regra da loja piloto (29/10). |
| P-55 | Lucro real (DRE simples: vendido − maquininha − custo − gastos) | ⚪ Opcional | Lucro real exige cadastrar custo de tudo e gastos; ERPs (Controle na Mão, Food Sistemas) fazem, mas o dono pequeno raramente preenche. |
| P-57 | Pagamentos | ⚪ Opcional | Relatório de pagamentos: o resumo e o fechamento já mostram por forma de pagamento. |
| P-59 | Entregas | ⚪ Opcional | Relatório de entregas e km. |
| P-60 | Gastos | ⚪ Opcional | Relatório de gastos e equipe. |
| P-61 | Cancelados | ⚪ Opcional | Relatório de cancelados. |
| P-64 | Custo em R$ por sabor/tamanho, ou % estimado por linha; custo de borda | ⚪ Opcional | Custo por sabor (ficha técnica): ERPs têm, mas é trabalho pesado para o dono; só faz sentido em plano de gestão. |
| P-65 | Taxa da maquininha por forma de pagamento (%) | ⚪ Opcional | Taxa da maquininha: só alimenta o lucro real. |
| P-66 | Custo gravado em cada item na hora da venda (base do lucro) | ⚪ Opcional | Custo gravado por item: só alimenta o lucro real. |
| P-67 | Lançar gastos por categoria (mercado, gás, aluguel…) e apagar | ⚪ Opcional | Lançar gastos: é financeiro/ERP, fora do núcleo de pedidos. |
| P-68 | Vendido por forma de pagamento × gastos por tipo × "sobrou", por dia ou mês | ⚪ Opcional | Vendido × gastos × sobrou: idem. |
| P-69 | Motoboys: forma de pagamento (taxa, por entrega, diária, diária+entrega) e botão "Pagar" | ⚪ Opcional | Pagamento de motoboy por diária/entrega: Sischef calcula acerto; ainda assim é RH/financeiro. |
| P-70 | Funcionários: cadastro, diarista ou mensalista, "Quem trabalhou hoje" | ⚪ Opcional | Folha de diaristas/mensalistas: fora do escopo de um canal de delivery. |
| P-71 | Pagar funcionário e lançar vale (adiantamento); saldo a pagar no mês | ⚪ Opcional | Vale e saldo de funcionário: idem. |
| P-72 | Pagamentos entram automaticamente em Contas | ⚪ Opcional | Pagamentos entram em Contas: depende de P-67 a P-71. |
| P-74 | Marca quem se cadastrou no site; gerar nova senha | ⚪ Opcional | Marcar quem tem conta no site: detalhe de P-41/S-27. |
| P-81 | Recados no topo do cardápio | ⚪ Opcional | Recados no topo. |
| P-84 | "Como o site funciona": filtro, sabores numa tela só, bordas agrupadas, layout, tema, barra de info, fotos, oferta de bebida, "mais uma pizza?" | ⚪ Opcional | Dez opções de comportamento do site: nasceram de ajustes sob medida para a loja piloto. |
| P-87 | Foto do topo e imagem de fundo | ⚪ Opcional | Foto do topo e imagem de fundo. |
| P-88 | Ícone do app no celular | ⚪ Opcional | Ícone do app (PWA). |

#### D. Telas escondidas

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| X-04 | TV da retirada: painel "Preparando / Pronto" com atualização automática | ⚪ Opcional | TV de retirada: pedido da loja piloto (09/11); sem evidência no mercado de pizzaria de bairro. |
| X-05 | Etiqueta do pedido e da comanda (Zebra) | ⚪ Opcional | Etiquetas Zebra: ver P-11. |
| X-06 | Impressão do fechamento do dia | ⚪ Opcional | Imprimir fechamento: conforto. |

#### F. Transversal / infra

| ID | Funcionalidade | Classe | Evidência / motivo |
|---|---|---|---|
| T-04 | Banco de endereços do IBGE (CNEFE) por cidade, para achar o número exato da casa | ⚪ Opcional | Base do IBGE por cidade: só serve ao frete exato por km, carga pesada. |
| T-05 | Prévia estática em um HTML único (build_static_preview.py) | ⚪ Opcional | Prévia estática em HTML: ferramenta comercial. |

## 5. Decisões estratégicas que mudam a classificação

1. **Só pizzaria ou qualquer delivery?** Lanche/porção (S-18), 'monte o seu' (S-17, P-29) e os tipos de loja existem para outros segmentos. Se o SaaS for só para pizzaria, saem. Se for delivery geral, S-18 sobe para Relevante. O mercado tem os dois lados: páginas e módulos específicos para pizzaria (Consumer, Sischef, KCMS, Food Sistemas) e plataformas genéricas de food service (Goomer, Anota AI).
2. **Canal de aviso: WhatsApp ou push?** O mercado usa WhatsApp para avisar status e disparar campanhas (Delivex, Expresso, Sisfood, Codech). Aqui o aviso é Web Push (S-33, S-34, P-14, P-42, P-43). Se trocar para WhatsApp, todo o bloco de push/PWA/agendador sai e o aviso de status vira Essencial.
3. **Gestão financeira dentro do produto?** Custos, Contas, Equipe e lucro real (P-55, P-64 a P-72) viram um mini-ERP. Concorrentes de gestão (Controle na Mão, Food Sistemas, Consumer) têm, mas os de canal próprio (Rei do Delivery, ClickPede, Delivery Direto) não. Se o foco for canal de venda, esse bloco é o maior candidato a sair (≈ 1.800 linhas, ver seção G do levantamento).
4. **Frete por km:** Relevante pelo mercado (Sischef, Delivex, Controle na Mão), mas é o bloco mais pesado e depende de serviços gratuitos de mapa e da base do IBGE (S-23, P-46 a P-49, X-03, T-04). Alternativa que o mercado também usa: raio/área desenhada no mapa.
5. **Entregas e motoboys (P-17 a P-21):** relevante só para quem tem frota própria; pizzaria que usa motoboy avulso pode ficar só com taxa e endereço impressos.

## 6. Lacunas: o que o mercado oferece e este software não tem

Não era o pedido, mas a pesquisa mostrou itens que concorrentes tratam como padrão e que podem pesar mais que vários Opcionais acima:

| Lacuna | Evidência no mercado | Impacto |
|---|---|---|
| **Pix automático e cartão online** | Anota AI, Expresso, Codech ('pedido só entra na fila quando o pagamento cai'), 4Ticket, Delivex (estorno automático), Sischef | Alto. Hoje o Pix é conferido à mão (P-12) e o cliente pode pedir e não pagar. |
| **Aviso e atendimento por WhatsApp (API oficial / robô)** | Anota AI (núcleo do produto), Expresso, Consumer, Controle na Mão, Delivex | Alto. É o canal principal do cliente de pizzaria. |
| **Nota fiscal (NFC-e)** | ControleNaMão, Food Sistemas, OlaClick. O SAT encerrou em 31/12/2025 e a NFC-e é obrigatória desde 01/01/2026 em SP, segundo a consultoria RR; MEI e Simples têm regras próprias | Médio. Muitas lojas resolvem em outro sistema; vira exigência de venda para quem emite no PDV. |
| **Integração com iFood/99Food** | Brendi, Consumer, KCMS, Xefo, Expresso, Sischef ('centralizar iFood e WhatsApp na mesma tela') | Médio. Muitas pizzarias usam iFood e canal próprio juntos. |
| **Tela de cozinha (KDS) / impressão por setor** | Sischef (forno, balcão, expedição), Foomy, Controle na Mão | Médio. Pizzaria grande precisa; de bairro, não. |
| **Estoque de insumos com ficha técnica** | Consumer, Controle na Mão, Food Sistemas | Baixo para canal próprio, alto para ERP. O 'Estoque' daqui é só liga/desliga. |
| **Cashback e rastreio de campanhas (pixel Meta/Google)** | Expresso, Fidelimax, Delivery Direto | Baixo a médio. |
| **Cardápio por QR Code para mesa** | Goomer, Delivex, Controle na Mão | Baixo se o foco for delivery. |

## 7. Próximo passo sugerido

Montar a versão enxuta a partir das duas primeiras classes: **todas as Essenciais** + as **Relevantes** que o seu público-alvo realmente usa. As Opcionais ficam fora da primeira versão ou viram módulos pagos. Antes de remover código, validar com 3 a 5 donos de pizzaria as Relevantes mais pesadas (frete por km, motoboys, fidelidade, relatórios).

## Fontes consultadas

- https://reidodelivery.com.br/blog/cardapio-digital-para-pizzaria
- https://anota.ai/blog/cardapio-digital-para-pizzaria/
- https://foodi.com.br/blog/cardapio-digital-para-pizzaria.php
- https://www.kcms.com.br/sistema-para-pizzaria/
- https://brendi.com.br/blog/como-criar-cardapio-digital-pizzaria/
- https://brendi.com.br/blog/sistema-delivery-para-pizzaria/
- https://brendi.com.br/blog/programa-fidelidade-delivery/
- https://www.clickpede.com.br/blog/cardapio-digital-pizzaria
- https://mostralo.com.br/guia/cardapio-digital-para-pizzaria
- https://foodsistemas.com.br/segmentos/sistema-para-pizzaria/
- https://olaclick.com/sistema-para-pizzaria/
- https://visio.ai/pt/r/goomer-vs-anota-ai-cardapio-digital-delivery-2026
- https://anota.ai/
- https://expressodelivery.com.br/segmentos/pizzaria
- https://expressodelivery.com.br/funcionalidades/cardapio-digital
- https://sischef.com/sistema-para-pizzaria/
- https://delivex.com.br/
- https://codech.com.br/delivery-proprio-sem-taxas-o-guia-completo-para-restaurantes-em-2026/
- https://consumer.com.br/sistema-para-pizzarias
- https://site.deliverydireto.com.br/
- https://app.foomy.com.br/
- https://www.4ticket.com.br/sistema-para-pizzaria
- https://controlenamao.com.br/segmentos/sistema-para-pizzarias/
- https://foodi.com.br/blog/clube-de-recompra-delivery.php
- https://www.fidelimax.com.br/segmentos/restaurantes
- https://maispdv.com/blog/sistema-de-delivery-integrado-whatsapp-guia-completo
- https://www.consultoriarr.com.br/nota-fiscal-para-restaurante/
- https://blog-parceiros.ifood.com.br/nota-fiscal-restaurante/
