# Decisões de produto — Dunni Delivery

Registro das decisões tomadas sobre o escopo do produto. Elas **valem por cima** da classificação em
[classificacao-funcionalidades.md](classificacao-funcionalidades.md), que continua sendo a leitura do mercado
feita antes das decisões.

Data: 12/11/2026.

## 1. Decisões

| # | Pergunta | Decisão | Efeito na classificação |
|---|---|---|---|
| D1 | Público-alvo | **Qualquer delivery** (pizzaria, lanchonete, açaí, restaurante, doceria) | S-17, S-18 e P-29 sobem de Opcional para **Relevante**. Os tipos de loja ficam. |
| D2 | Canal para avisar o cliente | **WhatsApp**, pela tecnologia oficial e atual do mercado (seção 2) | Aviso de status (P-14) vira **Essencial**, agora por WhatsApp. O bloco de Web Push (S-34, P-42, P-43) passa a ser **substituído** por WhatsApp. |
| D3 | Gestão financeira | **Fica**. Agrega na decisão do cliente de contratar | P-55 e P-64 a P-72 sobem de Opcional para **Relevante** (diferencial de venda). |
| D4 | Frete por km | **Fica**. É mais certeiro que o frete por bairro | Sem mudança: S-23, P-46 a P-49 e X-03 continuam como estão. |
| D5 | Entregas e motoboys | **Ficam** | Sem mudança: P-17 a P-21 continuam Relevantes. |
| D6 | Repositório | **Privado**: `dunnitec/dunni-delivery` é o único repositório do produto | — |

### Itens afetados pela D2 (WhatsApp no lugar do push)

| ID | Hoje | Depois |
|---|---|---|
| S-32 | Acompanhamento por link | Continua. O link passa a ir na mensagem de WhatsApp. |
| S-33 | App instalável (PWA) | A decidir. Sem o push, o PWA perde o principal motivo de existir. |
| S-34 | Avisos por Web Push | Sai, substituído pelo WhatsApp. |
| P-13 | "Avisar que está pronto" (push + abre o WhatsApp do cliente) | Vira mensagem automática de WhatsApp. |
| P-14 | Aviso automático a cada mudança do pedido (push) | **Essencial**, por WhatsApp (modelo de utilidade). |
| P-42 | Campanhas de push agendadas | Vira campanha por WhatsApp (modelo de marketing, mais caro, ver seção 2). |
| P-43 | Agendador interno das campanhas | Continua, agora disparando WhatsApp. |
| P-88 | Ícone do app no celular | Segue a decisão sobre o PWA (S-33). |

## 2. WhatsApp: precisa de API? É pago?

**Resposta curta:** sim, precisa da **API oficial da Meta (WhatsApp Business Platform / Cloud API)**, e ela é
**paga por mensagem enviada**. Não há mensalidade da Meta. O custo para um delivery é baixo porque os avisos de
pedido são da categoria mais barata.

### 2.1. Por que a API oficial, e não as "APIs não oficiais"
Ferramentas como Z-API e Evolution API (biblioteca Baileys) conectam o número escaneando o QR Code do WhatsApp Web.
Isso vai contra os termos da Meta e pode levar ao **banimento do número**, que para um delivery é perder o principal
canal de vendas. Fontes de mercado relatam que a Meta passou a detectar esse tipo de conexão com mais precisão em 2026.
Para um produto vendido a várias lojas, o risco é inaceitável.

### 2.2. Coexistência: o dono continua usando o app no celular
Desde 2025 (e no Brasil em 2026) a Meta permite **conectar à API o mesmo número que já está no app WhatsApp Business**,
sem tirar o app do celular. O sistema manda os avisos pela API e o dono continua conversando pelo app. Isso resolve a
principal objeção do dono de delivery ("não quero perder meu WhatsApp"). Limitações citadas: grupos e listas de
transmissão do app não sincronizam com a API, e a ativação passa por um parceiro (BSP) ou pelo fluxo de cadastro da Meta.

### 2.3. Preço oficial no Brasil (tabela da Meta em vigor desde 01/10/2026)

| Categoria | Para quê | Preço por mensagem entregue |
|---|---|---|
| **Utilidade** | Pedido confirmado, saiu para entrega, pronto para retirar, Pix recebido | **R$ 0,035** |
| **Marketing** | Promoções, cupons, "estamos com saudade", campanhas | **R$ 0,3217** (cerca de 9× mais caro) |
| Autenticação | Código de verificação (ex.: confirmar cadastro) | R$ 0,035 |
| Serviço | Respostas livres dentro de 24 h depois que o cliente escreve | Grátis até 1.000/mês por número; depois R$ 0,035 |
| Mensagens recebidas do cliente | — | Grátis |

Mudança recente que importa: **desde 01/10/2026 os modelos de utilidade são cobrados mesmo dentro da janela de 24 h**
(antes eram grátis nessa situação). Também desde julho de 2026 as contas brasileiras podem ser cobradas em reais.

### 2.4. Quanto isso custa para uma loja (estimativa)
Exemplo: 1.000 pedidos/mês, com 3 avisos por pedido (confirmado, saiu para entrega, entregue) = 3.000 mensagens de utilidade.
- Meta: 3.000 × R$ 0,035 = **R$ 105/mês**.
- Uma campanha de marketing para 500 clientes: 500 × R$ 0,3217 = **R$ 160,85** por disparo.

Formas de reduzir o custo: mandar só os avisos que importam (ex.: "confirmado" e "saiu para entrega"), classificar bem
os modelos (aviso de pedido é utilidade, não marketing) e usar marketing com moderação.

### 2.5. Como integrar (opções de arquitetura)

| Caminho | Como funciona | Custo extra além da Meta |
|---|---|---|
| **Cloud API direta (Meta)** | O sistema chama a API da Meta direto. Cada loja conecta seu número (cadastro incorporado / "Embedded Signup" como provedor de tecnologia). | Nenhum, mas exige aprovação da Meta como provedor e mais trabalho de integração. |
| **Por um parceiro (BSP)** | Um provedor oficial (ex.: 360dialog, Gupshup, Twilio) faz a ponte e o cadastro das lojas. | Taxa do provedor (por mensagem ou licença mensal por número). |

Quem paga a Meta: cada loja tem sua conta (WABA) com cartão cadastrado, ou o Dunni Delivery centraliza e repassa no preço.
Essa escolha é comercial e precisa ser decidida antes de implementar.

### 2.6. Pendências para decidir antes de implementar
1. Integração direta com a Meta ou via BSP.
2. Quem paga as mensagens: a loja direto à Meta ou o Dunni Delivery repassando.
3. Quais avisos automáticos cada loja recebe por padrão.
4. Se o PWA (S-33) e o ícone do app (P-88) ficam sem o push.

### Fontes (consultadas em 12/11/2026)
- Meta — Pricing on the WhatsApp Business Platform: https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing
- Tabela em reais e mudança de 01/10/2026: https://vectalk.com.br/blog/en/whatsapp-api-pricing-brazil/ · https://www.socialhub.pro/blog/preco-whatsapp-api-2026-brasil/ · https://www.iset.com.br/blog/whatsapp-api-cobranca-mensagens-2026/ · https://teiasoftware.com.br/blog/quanto-custa-api-oficial-whatsapp
- Coexistência app + API: https://x-apps.com.br/whatsapp-coex-guia-completo/ · https://blog.cubosuite.com.br/z-api-ou-api-oficial-coexistencia/ · https://www.socialhub.pro/blog/coexistencia-whatsapp-business-app-api/
- Risco das APIs não oficiais: https://www.socialhub.pro/blog/whatsapp-business-api-2026/ · https://tecnois.com.br/whatsapp-nao-oficial-evolution-api-banimento-2026/ · https://www.tenessihub.com.br/seo/bloqueios-por-uso-de-apis-nao-oficiais/
- Custos de provedores (BSP): https://aissist.io/insights/whatsapp-business-api-pricing

Observação: as tabelas de preço vêm da página oficial da Meta e de vários sites que a reproduzem; os valores batem entre si.
Preços da Meta mudam com frequência; confira a página oficial antes de fechar o preço do produto.
