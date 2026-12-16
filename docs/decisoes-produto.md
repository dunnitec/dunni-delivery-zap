# Decisões de produto — Fomio

Registro das decisões tomadas sobre o escopo do produto. Elas **valem por cima** da classificação em
[classificacao-funcionalidades.md](classificacao-funcionalidades.md), que continua sendo a leitura do mercado
feita antes das decisões.

Data: 12/11/2026 (D2 revista no mesmo dia).

## 1. Decisões

| # | Pergunta | Decisão | Efeito na classificação |
|---|---|---|---|
| D1 | Público-alvo | **Qualquer delivery** (pizzaria, lanchonete, açaí, restaurante, doceria) | S-17, S-18 e P-29 sobem de Opcional para **Relevante**. Os tipos de loja ficam. |
| D2 | Canal para avisar o cliente | **WhatsApp gratuito, como já funciona hoje** (links wa.me). **Sem a API paga da Meta.** Os avisos automáticos continuam pelo Web Push. | Nenhuma mudança na classificação. Ver seção 2. |
| D3 | Gestão financeira | **Fica**. Agrega na decisão do cliente de contratar | P-55 e P-64 a P-72 sobem de Opcional para **Relevante** (diferencial de venda). |
| D4 | Frete por km | **Fica**. É mais certeiro que o frete por bairro | Sem mudança: S-23, P-46 a P-49 e X-03 continuam como estão. |
| D5 | Entregas e motoboys | **Ficam** | Sem mudança: P-17 a P-21 continuam Relevantes. |
| D6 | Repositório | **Privado**: `dunnitec/fomio` (antes `dunni-delivery`) é o repositório do produto; `dunnitec/fomio-zap` é a cópia para os testes do WhatsApp | — |

## 2. WhatsApp: decisão final (D2)

**Decisão:** não usar a API oficial da Meta. O sistema continua com o WhatsApp **gratuito**, do jeito que já funciona:

| Situação | Como funciona hoje | Custo |
|---|---|---|
| Cliente envia o pedido | O site grava o pedido e abre o WhatsApp da loja com a mensagem pronta (link `wa.me`). O cliente toca em Enviar. | Grátis |
| Loja avisa "pedido pronto" (retirada) | No painel, o botão abre o WhatsApp do cliente com a mensagem pronta. Quem atende toca em Enviar. | Grátis |
| Avisos automáticos (confirmado, saiu, cancelado, Pix recebido, fidelidade, campanhas) | Web Push no celular de quem ativou os avisos no site. | Grátis |

**O que isso significa na prática:**
- Nenhuma mensagem de WhatsApp sai **sozinha**. Toda mensagem por `wa.me` depende de alguém tocar em Enviar (o cliente ou quem atende).
- O único aviso **automático** gratuito é o Web Push. No iPhone ele só funciona com o site instalado na tela de início.
- Não usar APIs não oficiais (Z-API, Evolution API e similares) para automatizar o WhatsApp de graça: elas vão contra
  os termos da Meta e podem levar ao banimento do número da loja (seção 2.1 do estudo abaixo).
- Se no futuro o produto precisar de aviso automático por WhatsApp, o estudo abaixo mostra o caminho e o custo.

## 2A. Estudo de referência: API oficial do WhatsApp (não adotada)

Mantido para consulta, caso a decisão seja revista.

### Precisa de API? É pago?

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

Quem paga a Meta: cada loja tem sua conta (WABA) com cartão cadastrado, ou o Fomio centraliza e repassa no preço.
Essa escolha é comercial e precisa ser decidida antes de implementar.

### 2.6. Pendências se a API for adotada no futuro
1. Integração direta com a Meta ou via BSP.
2. Quem paga as mensagens: a loja direto à Meta ou o Fomio repassando.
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
