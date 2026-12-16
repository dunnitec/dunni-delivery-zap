"""Gera um HTML único com o painel como está hoje no código, para conferir o layout (e mandar por WhatsApp).

1. Monta a loja de exemplo do scripts/servidor_demo.py num banco em memória (sem subir servidor).
2. Cria dados de exemplo para as telas não ficarem vazias: pedidos em várias situações, um motoboy com
   comanda, um gasto e uma funcionária.
3. Abre cada tela do painel pelo cliente de teste do Flask, como o dono, e junta todas num arquivo só:
   o menu troca de tela sem servidor. O CSS vai dentro do arquivo; só as fontes vêm do Google.
   Nada é salvo: os botões de salvar e os formulários só mostram um aviso.

Uso (da raiz do projeto, com o venv do projeto): python prototipos/gerar_painel.py
Saída: prototipos/compartilhar/Fomio-Painel-Atual.html
"""
import base64
import html
import io
import re
import runpy
import sys
import tempfile
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "compartilhar" / "Fomio-Painel-Atual.html"
SLUG = "demo"
ADM = f"/{SLUG}/admin"
SENHA = "demo12345"  # a mesma da loja de demonstração (scripts/servidor_demo.py)

# telas do painel: (chave no endereço do arquivo, caminho dentro de /demo/admin)
TELAS = [
    ("inicio", "/"), ("pedidos", "/pedidos"), ("novo-pedido", "/pedidos/novo"), ("entregas", "/entregas"),
    ("esgotados", "/estoque"), ("cardapio", "/cardapio"), ("nova-categoria", "/cardapio/nova"),
    ("bordas", "/extras"), ("fotos", "/fotos"), ("promocoes", "/promocoes"), ("nova-promocao", "/promocoes/nova"),
    ("cupons", "/cupons"), ("fidelidade", "/fidelidade"), ("avisos", "/avisos"), ("clientes", "/clientes"),
    ("relatorios", "/relatorios"), ("contas", "/contas"), ("custos", "/custos"), ("equipe", "/equipe"),
    ("loja", "/loja"), ("taxas", "/entrega"), ("aparencia", "/visual"), ("usuarios", "/usuarios"), ("senha", "/senha"),
]
AVISO_SALVAR = "Cópia para conferir o layout: nada é salvo aqui."


def montar_loja():
    """Roda o servidor_demo no modo --exportar: banco em memória com a loja completa, sem subir servidor."""
    argv = sys.argv
    sys.argv = ["servidor_demo.py", "--exportar", str(Path(tempfile.mkdtemp()) / "dados.json")]
    try:
        with redirect_stdout(io.StringIO()):
            ns = runpy.run_path(str(ROOT / "scripts" / "servidor_demo.py"), run_name="servidor_demo")
    finally:
        sys.argv = argv
    app = ns["app"]
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    return app


def ok(resp, o_que, obrigatorio=True):
    if resp.status_code >= 400:
        msg = f"Falhou ao {o_que}: {resp.status_code} {resp.get_data(as_text=True)[:300]}"
        if obrigatorio:
            sys.exit(msg)
        print("aviso:", msg)
    return resp


def campo(obj, nome):
    return obj[nome] if isinstance(obj, dict) else getattr(obj, nome)


def criar_dados(app, client):
    """Dono, pedidos em várias situações, motoboy com comanda, um gasto e uma funcionária."""
    from app.extensions import db
    from app.models import EXPENSE_CATEGORIES, AdminUser, Category, Courier, Neighborhood, Order, Tenant

    with app.app_context():
        t = Tenant.query.filter_by(slug=SLUG).one()
        dono = AdminUser(tenant_id=t.id, username="dono", role="dono", password_changed=True)
        dono.set_password(SENHA)
        db.session.add(dono)
        db.session.commit()
        cats = {c.slug: c for c in Category.query.filter_by(tenant_id=t.id)}
        trad, bebidas = cats["tradicionais"], cats["bebidas"]
        tamanhos = trad.sizes()
        grande = next((campo(s, "label") for s in tamanhos if campo(s, "max_flavors") >= 2), campo(tamanhos[-1], "label"))
        sabores = [p.id for p in trad.products]
        bebida = bebidas.products[0]
        bebida_item = {"category_id": bebidas.id, "variant": bebida.variants[0].label, "flavors": [bebida.id], "quantity": 2}
        bairros = [h.name for h in Neighborhood.query.filter_by(tenant_id=t.id)]
        trad_id = trad.id

    ok(client.post(f"{ADM}/login", data={"username": "dono", "password": SENHA}), "entrar no painel")

    clientes = [  # nome, telefone, retirada?, pagamento
        ("Ana Souza", "(11) 90000-0001", False, "Pix"), ("Bruno Lima", "(11) 90000-0002", False, "Dinheiro"),
        ("Carla Dias", "(11) 90000-0003", False, "Crédito"), ("Diego Alves", "(11) 90000-0004", False, "Débito"),
        ("Elisa Prado", "(11) 90000-0005", True, "Pix"), ("Fábio Reis", "(11) 90000-0006", False, "Dinheiro"),
        ("Gabi Nunes", "(11) 90000-0007", True, "Crédito"), ("Hugo Melo", "(11) 90000-0008", False, "Pix"),
    ]
    for n, (nome, fone, retirada, pagamento) in enumerate(clientes):
        i = n % len(sabores)
        itens = [{"category_id": trad_id, "variant": grande, "flavors": sabores[i:i + 2] or sabores[:1], "quantity": 1}]
        if n % 2 == 0:
            itens.append(dict(bebida_item))
        p = {"withdraw": retirada, "customer_name": nome, "customer_phone": fone, "payment_method": pagamento, "items": itens}
        if not retirada:
            p.update(street="Rua das Flores", number=str(100 + n * 7), neighborhood=bairros[n % len(bairros)])
        ok(client.post(f"/{SLUG}/api/pedido", json=p), f"criar o pedido de {nome}")

    with app.app_context():
        ids = [o.id for o in Order.query.order_by(Order.id)]

    def situacao(oid, s):
        ok(client.post(f"{ADM}/pedidos/{oid}/status", data={"status": s}), f"mudar o pedido {oid} para {s}")

    # 0 e 1 ficam pendentes; 2 sai com o motoboy; 3 confirmado esperando; 4 retirada confirmada;
    # 5 entregue; 6 cancelado; 7 confirmado com Pix recebido
    for oid in (ids[2], ids[3], ids[4], ids[5], ids[7]):
        situacao(oid, "confirmado")
    situacao(ids[5], "entregue")
    situacao(ids[6], "cancelado")
    ok(client.post(f"{ADM}/pedidos/{ids[7]}/pix"), "marcar o Pix recebido", obrigatorio=False)

    ok(client.post(f"{ADM}/entregas/motoboys", data={"name": "Carlos", "phone": "(11) 90000-0100"}), "cadastrar o motoboy")
    with app.app_context():
        motoboy = Courier.query.filter_by(name="Carlos").one().id
    ok(client.post(f"{ADM}/entregas/nova", data={"courier_id": motoboy, "orders": [ids[2]]}), "montar a comanda")

    gasto = next(iter(EXPENSE_CATEGORIES))
    ok(client.post(f"{ADM}/contas/gasto", data={"category": gasto, "description": "Queijo e calabresa no atacado",
                                               "amount": "186,40", "day": date.today().isoformat()}), "lançar o gasto")
    ok(client.post(f"{ADM}/equipe/funcionario", data={"name": "Marina", "role": "Atendente", "pay_type": "diaria",
                                                     "pay_amount": "120,00"}), "cadastrar a funcionária")
    client.get(f"{ADM}/senha")  # consome os avisos verdes ("Pedido confirmado"...) antes de capturar as telas


def capturar(app, client):
    """Abre cada tela e devolve {chave: html}, mais os endereços de cada uma (para trocar os links)."""
    from app.models import Category, Promotion, Tenant

    with app.app_context():
        t = Tenant.query.filter_by(slug=SLUG).one()
        telas = list(TELAS)
        telas += [(f"categoria-{c.id}", f"/cardapio/{c.id}") for c in Category.query.filter_by(tenant_id=t.id).order_by(Category.sort_order)]
        telas += [(f"promocao-{p.id}", f"/promocoes/{p.id}") for p in Promotion.query.filter_by(tenant_id=t.id)]

    paginas, exatos, por_caminho = {}, {}, {}

    def abrir(chave, url):
        r = client.get(url)
        if r.status_code != 200:
            sys.exit(f"A tela {url} respondeu {r.status_code}.")
        paginas[chave] = r.get_data(as_text=True)
        exatos[url] = chave

    for chave, caminho in telas:
        abrir(chave, ADM + caminho)
        por_caminho.setdefault(caminho, chave)

    # relatórios: um por tipo, pelos próprios botões da tela (com o período deste mês)
    nav = re.search(r'<nav class="report-kinds[^"]*"[^>]*>(.*?)</nav>', paginas["relatorios"], re.S).group(1)
    for href in re.findall(r'href="([^"]+)"', nav):
        url = html.unescape(href)
        tipo = parse_qs(urlsplit(url).query).get("tipo", ["resumo"])[0]
        if tipo == "resumo":
            exatos[url] = "relatorios"
        else:
            abrir(f"relatorio-{tipo}", url)
    return paginas, exatos, por_caminho


def chave_do_link(url, exatos, por_caminho):
    sp = urlsplit(url)
    sem_ancora = url.split("#", 1)[0]
    if sem_ancora in exatos:
        return exatos[sem_ancora], sp.fragment
    caminho = sp.path[len(ADM):] or "/"
    if caminho != "/relatorios" and not parse_qs(sp.query).get("formato") and caminho in por_caminho:
        return por_caminho[caminho], sp.fragment  # ex.: Pedidos com filtro abre a lista de pedidos
    return None, ""


def trocar_links(doc, exatos, por_caminho):
    def troca(m):
        url = html.unescape(m.group(1))
        if url.startswith(("#", "http://", "https://", "mailto:", "tel:")):
            return m.group(0)
        if url.startswith(ADM):
            chave, ancora = chave_do_link(url, exatos, por_caminho)
            if chave:
                return f'href="#{chave}{"/" + ancora if ancora else ""}"'
        return 'href="#" data-fora'  # site da loja, etiquetas, planilha...: só no sistema de verdade
    return re.sub(r'href="([^"]*)"', troca, doc)


def embutir_imagens(doc, client):
    def troca(m):
        r = client.get(m.group(2))
        if r.status_code != 200:
            return m.group(1) + "data:," + m.group(3)
        dado = base64.b64encode(r.get_data()).decode()
        return f"{m.group(1)}data:{r.mimetype};base64,{dado}{m.group(3)}"
    return re.sub(r'(<img\b[^>]*?\bsrc=")(/[^"]+)(")', troca, doc)


CSS_EXTRA = """
/* só nesta cópia: aviso que nada é salvo */
.toast{position:fixed;left:50%;bottom:24px;transform:translate(-50%,20px);z-index:90;max-width:min(560px,calc(100vw - 32px));padding:12px 24px;background:var(--ink);color:#fff;border-radius:var(--r);font-size:14px;opacity:0;pointer-events:none;transition:opacity .2s,transform .2s}
.toast.show{opacity:1;transform:translate(-50%,0)}
@media (max-width:960px){.toast{bottom:76px}}
"""

JS = """
(function () {
  const telas = {};
  document.querySelectorAll(".scr").forEach((s) => { telas[s.dataset.tela] = s; });
  const crumb = document.querySelector(".crumb");
  const side = document.getElementById("side");
  const scrim = document.querySelector(".scrim");
  const toast = document.querySelector(".toast");
  let espera;
  function aviso(msg) {
    toast.textContent = msg;
    toast.classList.add("show");
    clearTimeout(espera);
    espera = setTimeout(() => toast.classList.remove("show"), 3200);
  }
  function abrirMenu() { side.classList.add("open"); scrim.hidden = false; document.body.classList.add("lock"); }
  function fecharMenu() { side.classList.remove("open"); scrim.hidden = true; document.body.classList.remove("lock"); }
  function visivel() { return Object.values(telas).find((s) => !s.hidden); }
  function mostrar() {
    const [chave, ancora] = decodeURIComponent(location.hash.slice(1)).split("/");
    const tela = telas[chave || "inicio"];
    if (!tela) {  // âncora dentro da tela aberta (ex.: atalho de categoria nas Fotos)
      const alvo = visivel() && visivel().querySelector("#" + CSS.escape(chave));
      if (alvo) alvo.scrollIntoView();
      return;
    }
    Object.values(telas).forEach((s) => { s.hidden = s !== tela; });
    document.title = tela.dataset.title;
    crumb.innerHTML = tela.querySelector("template.trilha").innerHTML;
    document.querySelectorAll(".nav-a, .tabbar a.tab").forEach((a) => {
      if (a.getAttribute("href") === "#" + tela.dataset.nav) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    fecharMenu();
    const alvo = ancora && tela.querySelector("#" + CSS.escape(ancora));
    if (alvo) alvo.scrollIntoView(); else window.scrollTo(0, 0);
  }
  document.addEventListener("click", (e) => {
    const fora = e.target.closest("a[data-fora]");
    if (fora) { e.preventDefault(); aviso("Esta parte só funciona no sistema de verdade."); return; }
    const gaveta = e.target.closest("[data-drawer]");
    if (gaveta) { e.preventDefault(); if (gaveta.dataset.drawer === "open") abrirMenu(); else fecharMenu(); }
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") fecharMenu(); });
  document.addEventListener("submit", (e) => { e.preventDefault(); e.target.classList.remove("dirty"); aviso(AVISO); }, true);
  HTMLFormElement.prototype.submit = function () { aviso(AVISO); };
  const sujo = (e) => { const f = e.target.closest && e.target.closest("form[data-track]"); if (f) f.classList.add("dirty"); };
  document.addEventListener("input", sujo);
  document.addEventListener("change", sujo);
  window.addEventListener("hashchange", mostrar);
  mostrar();
  setTimeout(() => aviso("Cópia do painel para conferir o layout. Os botões não salvam nada."), 400);
})();
"""


def montar_arquivo(paginas, exatos, por_caminho, client):
    def achar(padrao, texto, nome):
        m = re.search(padrao, texto, re.S)
        if not m:
            sys.exit(f"Não achei {nome} na página.")
        return m.group(1)

    def nav_atual(pagina):
        m = re.search(r'<a class="nav-a" href="([^"]*)" aria-current="page"', pagina)
        if not m:
            return ""
        chave, _ = chave_do_link(html.unescape(m.group(1)), exatos, por_caminho)
        return chave or ""

    secoes = []
    for chave, pagina in paginas.items():
        corpo = achar(r'<main class="main" id="main" tabindex="-1">(.*)</main>', pagina, "o conteúdo")
        trilha = achar(r'<p class="crumb">(.*?)</p>', pagina, "a trilha do topo")
        titulo = achar(r"<title>(.*?)</title>", pagina, "o título")
        secoes.append(
            f'<section class="scr" id="tela-{chave}" data-tela="{chave}" data-title="{titulo}" data-nav="{nav_atual(pagina)}"'
            f'{"" if chave == "inicio" else " hidden"}><template class="trilha">{trilha}</template>{corpo}</section>')

    base = paginas["inicio"]
    ini = base.index('<main class="main" id="main" tabindex="-1">') + len('<main class="main" id="main" tabindex="-1">')
    fim = base.rindex("</main>")
    doc = base[:ini] + "\n".join(secoes) + base[fim:]

    css = (ROOT / "app" / "static" / "css" / "admin.css").read_text(encoding="utf-8") + CSS_EXTRA
    doc = re.sub(r'<link rel="stylesheet" href="[^"]*admin\.css[^"]*">', lambda m: "<style>\n" + css + "\n</style>", doc)
    doc = re.sub(r"<script\b.*?</script>", "", doc, flags=re.S)  # o JS do sistema chama o servidor; aqui não há
    doc = re.sub(r'<meta name="csrf-token"[^>]*>', "", doc)
    doc = re.sub(r'<input type="hidden" name="csrf_token" value="[^"]*">', "", doc)
    doc = re.sub(r'\baction="[^"]*"', 'action="#"', doc)
    doc = trocar_links(doc, exatos, por_caminho)
    doc = embutir_imagens(doc, client)
    js = JS.replace("AVISO", '"' + AVISO_SALVAR + '"', 2)
    doc = doc.replace("</body>", '<div class="toast" role="status" aria-live="polite"></div>\n<script>' + js + "</script>\n</body>")
    sobra = re.findall(r'(?:src|href)="/[^"]*"|url\(/[^)]*\)', doc)
    if sobra:
        print("aviso: endereços locais que ficaram sem funcionar:", sobra[:5])
    return doc


def main():
    app = montar_loja()
    client = app.test_client()
    criar_dados(app, client)
    paginas, exatos, por_caminho = capturar(app, client)
    doc = montar_arquivo(paginas, exatos, por_caminho, client)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(doc, encoding="utf-8")
    print(f"{len(paginas)} telas em {OUT.relative_to(ROOT)} ({len(doc.encode('utf-8')) // 1024} KB)")


if __name__ == "__main__":
    main()
