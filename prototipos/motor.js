/* Motor compartilhado dos protótipos: dados, ilustrações, montagem do item, sacola e checkout.
   Cada layout só cuida da casca (onde as coisas aparecem) e do CSS. As regras seguem o backend:
   meio a meio cobra o sabor mais caro, borda respeita tamanho/categoria/“aceita borda”,
   adicionais só onde a categoria permite, “monte o seu” com até N complementos grátis. */
(function () {
  const D = window.DATA;
  const $ = (s, el = document) => el.querySelector(s);
  const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const money = (n) => "R$ " + Number(n || 0).toFixed(2).replace(".", ",").replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const cats = D.categories;
  const catById = (id) => cats.find((c) => c.id === id);
  const prodById = (id) => { for (const c of cats) { const p = c.products.find((x) => x.id === id); if (p) return [c, p]; } return [null, null]; };
  const isPizza = (c) => c.kind === "pizza" || c.kind === "doce";
  const fromPrice = (p) => Math.min(...p.variants.map((v) => v.price));
  const sizeName = (label) => label.replace(/\s*\(.*\)/, "");

  // ---------- ilustrações (a loja ainda não tem fotos) ----------
  function rng(seed) { let h = 2166136261; for (const ch of seed) h = Math.imul(h ^ ch.charCodeAt(0), 16777619); return () => ((h = Math.imul(h ^ (h >>> 15), 2246822507), h ^= h >>> 13, (h >>> 0) / 4294967296)); }
  const TOPPINGS = [
    [/calabresa/i, ["#B5352B", "#8E2A22"], "disc"], [/frango/i, ["#F2DDB8", "#E6C88F"], "chunk"],
    [/margherita|marguerita/i, ["#3E8E41", "#FFFFFF"], "leaf"], [/portuguesa/i, ["#FFFFFF", "#F2C230", "#3A5A2B"], "egg"],
    [/queijo/i, ["#F6D46B", "#FFF4D1", "#E9B949"], "chunk"], [/mussarela/i, ["#FFF6DA", "#F6E2A6"], "chunk"],
    [/chocolate/i, ["#5B3220", "#7A4A2E", "#E8D5C4"], "chunk"], [/romeu|goiab/i, ["#B8303A", "#FFF2D9"], "chunk"],
    [/bacon/i, ["#A8432F", "#E8A68B"], "chunk"],
  ];
  function pizzaSvg(name, sweet) {
    const r = rng(name); const t = TOPPINGS.find(([re]) => re.test(name)) || [null, ["#B5352B", "#3E8E41"], "disc"];
    const [, colors, shape] = t; let tops = "";
    for (let i = 0; i < 16; i++) {
      const a = r() * Math.PI * 2, d = Math.sqrt(r()) * 30, x = 50 + Math.cos(a) * d, y = 50 + Math.sin(a) * d, c = colors[i % colors.length];
      if (shape === "disc") tops += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(4 + r() * 2).toFixed(1)}" fill="${c}"/>`;
      else if (shape === "leaf") tops += `<ellipse cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" rx="4.5" ry="2.2" transform="rotate(${(r() * 180) | 0} ${x.toFixed(1)} ${y.toFixed(1)})" fill="${c}"/>`;
      else if (shape === "egg") tops += i % 3 === 0 ? `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="5" fill="#fff"/><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.3" fill="#F2C230"/>` : `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.2" fill="${c}"/>`;
      else tops += `<rect x="${(x - 3).toFixed(1)}" y="${(y - 2.5).toFixed(1)}" width="${(5 + r() * 3).toFixed(1)}" height="${(4 + r() * 2).toFixed(1)}" rx="1.6" transform="rotate(${(r() * 90) | 0} ${x.toFixed(1)} ${y.toFixed(1)})" fill="${c}"/>`;
    }
    const sauce = sweet ? "#6B3B24" : "#D2452C", cheese = sweet ? "#8A5232" : "#F4CF73";
    return `<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="46" fill="#E2A458"/><circle cx="50" cy="50" r="40" fill="${sauce}"/><circle cx="50" cy="50" r="37" fill="${cheese}"/>${tops}<path d="M50 50 L50 4" stroke="#C98B40" stroke-width=".8" opacity=".5"/><path d="M50 50 L90 70" stroke="#C98B40" stroke-width=".8" opacity=".5"/><path d="M50 50 L12 72" stroke="#C98B40" stroke-width=".8" opacity=".5"/></svg>`;
  }
  const burgerSvg = (name) => `<svg viewBox="0 0 100 100" aria-hidden="true"><path d="M18 44c0-17 14-26 32-26s32 9 32 26z" fill="#E1A24C"/><g fill="#F7E7C4">${[[34, 30], [50, 26], [64, 31], [42, 37], [58, 38]].map(([x, y]) => `<ellipse cx="${x}" cy="${y}" rx="2.4" ry="1.3"/>`).join("")}</g><rect x="14" y="44" width="72" height="7" rx="3.5" fill="#4FA34A"/><rect x="16" y="50" width="68" height="6" fill="#F4C542"/>${/bacon/i.test(name) ? '<path d="M15 57h70v5H15z" fill="#B8432F"/>' : ""}<rect x="15" y="${/bacon/i.test(name) ? 62 : 56}" width="70" height="11" rx="5.5" fill="#6B3A22"/><path d="M18 ${/bacon/i.test(name) ? 73 : 67}h64c0 9-8 14-32 14S18 ${/bacon/i.test(name) ? 82 : 76} 18 ${/bacon/i.test(name) ? 73 : 67}z" fill="#E1A24C"/></svg>`;
  const comboSvg = (name) => `<svg viewBox="0 0 100 100" aria-hidden="true"><g transform="translate(-8 6) scale(.78)">${burgerSvg(name).replace(/<\/?svg[^>]*>/g, "")}</g><rect x="64" y="34" width="22" height="40" rx="5" fill="#E5162A"/><rect x="64" y="40" width="22" height="7" fill="#fff" opacity=".9"/><rect x="67" y="30" width="16" height="5" rx="2" fill="#C9C9C9"/></svg>`;
  const acaiSvg = () => `<svg viewBox="0 0 100 100" aria-hidden="true"><path d="M14 46h72c0 22-16 38-36 38S14 68 14 46z" fill="#fff" stroke="#E6E6E6"/><ellipse cx="50" cy="46" rx="36" ry="10" fill="#4A1D4F"/><path d="M22 44c8-9 20-12 28-12s20 3 28 12" fill="#5E2763"/><circle cx="38" cy="38" r="5" fill="#F4E1B6"/><circle cx="46" cy="36" r="4" fill="#F4E1B6"/><path d="M56 34c4-3 10-2 12 2-4 3-9 3-12-2z" fill="#F5D547"/><circle cx="64" cy="41" r="4.5" fill="#D8283A"/><path d="M62 37l2 -3 2 3z" fill="#3E8E41"/><circle cx="30" cy="44" r="3" fill="#F5D547"/></svg>`;
  const drinkSvg = (name, label) => /água|agua/i.test(name)
    ? `<svg viewBox="0 0 100 100" aria-hidden="true"><path d="M42 12h16v8l6 10v56a6 6 0 0 1-6 6H42a6 6 0 0 1-6-6V30l6-10z" fill="#D9EEF9" stroke="#9CCDEB"/><rect x="40" y="8" width="20" height="6" rx="2" fill="#2A7FC1"/><rect x="36" y="46" width="28" height="18" fill="#2A7FC1"/></svg>`
    : /2\s*l/i.test(label || "") ? `<svg viewBox="0 0 100 100" aria-hidden="true"><path d="M43 10h14v10l8 12v52a7 7 0 0 1-7 7H42a7 7 0 0 1-7-7V32l8-12z" fill="#7A1414"/><rect x="41" y="6" width="18" height="6" rx="2" fill="#E5162A"/><rect x="35" y="46" width="30" height="16" fill="#E5162A"/></svg>`
      : `<svg viewBox="0 0 100 100" aria-hidden="true"><rect x="32" y="18" width="36" height="66" rx="8" fill="#E5162A"/><rect x="32" y="18" width="36" height="8" rx="4" fill="#BDBDBD"/><rect x="32" y="40" width="36" height="20" fill="#fff" opacity=".92"/><path d="M38 50q12-8 24 0" stroke="#E5162A" stroke-width="3" fill="none"/></svg>`;
  function art(c, p) {
    if (c.kind === "pizza") return pizzaSvg(p.name, false);
    if (c.kind === "doce") return pizzaSvg(p.name, true);
    if (c.kind === "bebida") return drinkSvg(p.name, p.variants[0]?.label);
    if (c.kind === "montar") return acaiSvg();
    if (p.daily) return comboSvg(p.name);
    return burgerSvg(p.name);
  }
  const catIcon = (c) => ({ pizza: pizzaSvg("Calabresa", false), doce: pizzaSvg("Chocolate", true), bebida: drinkSvg("Refri", "lata"), montar: acaiSvg(), lanche: burgerSvg("X"), metro: pizzaSvg("Gigante", false) }[c.kind] || burgerSvg("X"));

  // ---------- montagem do item ----------
  function flavorPool(c) {
    const extra = (c.mix || []).map((slug) => cats.find((x) => x.slug === slug)).filter(Boolean);
    return [c, ...extra].flatMap((cc) => cc.products.filter((p) => !p.daily).map((p) => ({ c: cc, p })));
  }
  function newBuild(catId, prodId, sizeLabel) {
    const c = catById(catId), p = c.products.find((x) => x.id === prodId);
    const v = p.variants.find((x) => x.label === sizeLabel) || p.variants[0];
    return { c, p, size: v.label, flavors: [p.id], border: null, addons: {}, picks: [], qty: 1, notes: "" };
  }
  function maxFlavors(b) { return (b.p.variants.find((v) => v.label === b.size) || {}).max_flavors || 1; }
  function flavorPrice(id, size) { const [, p] = prodById(id); const v = p && p.variants.find((x) => x.label === size); return v ? v.price : null; }
  function bordersFor(b) {
    if (!isPizza(b.c)) return [];
    if (b.flavors.some((id) => prodById(id)[1].no_border)) return [];
    return D.borders.filter((x) => !(x.no_sizes || []).includes(b.size) && !(x.no_categories || []).includes(b.c.slug));
  }
  function unitPrice(b) {
    let base;
    if (isPizza(b.c)) base = Math.max(...b.flavors.map((id) => flavorPrice(id, b.size) ?? 0));
    else base = (b.p.variants.find((v) => v.label === b.size) || b.p.variants[0]).price;
    const border = b.border ? (D.borders.find((x) => x.id === b.border)?.price || 0) : 0;
    const half = isPizza(b.c) && b.flavors.length > 1;
    const add = Object.entries(b.addons).reduce((s, [id, q]) => { const a = D.addons.find((x) => x.id === +id); return s + (a ? (half ? a.price_half : a.price_whole) * q : 0); }, 0);
    return base + border + add;
  }
  function buildTitle(b) {
    if (isPizza(b.c) && b.flavors.length > 1) return b.flavors.map((id) => `1/${b.flavors.length} ${prodById(id)[1].name}`).join(" + ");
    return b.p.name;
  }
  function buildDetail(b) {
    const out = [];
    if (b.p.variants.length > 1 || isPizza(b.c)) out.push(sizeName(b.size));
    if (b.border) { const x = D.borders.find((y) => y.id === b.border); out.push(`${x.group.replace(/^Borda /, "Borda ")}: ${x.name}`); }
    const adds = Object.entries(b.addons).filter(([, q]) => q).map(([id, q]) => `${q > 1 ? q + "× " : ""}${D.addons.find((a) => a.id === +id).name}`);
    if (adds.length) out.push("+ " + adds.join(", "));
    if (b.picks.length) out.push(b.picks.join(", "));
    if (b.notes) out.push(`Obs.: ${b.notes}`);
    return out.join(" · ");
  }
  function missing(b) {
    if (isPizza(b.c) && !b.flavors.length) return "Escolha pelo menos 1 sabor";
    return "";
  }

  /* Formulário do item, no padrão das grandes plataformas: uma rolagem só, com grupos
     “Obrigatório”/“Opcional”, contador de escolhas e botão “Adicionar · R$” no rodapé. */
  function renderBuilder(el, b, onAdd, onClose) {
    const pool = isPizza(b.c) ? flavorPool(b.c) : [];
    const mf = maxFlavors(b);
    const borders = bordersFor(b);
    const addons = b.c.allows_addons ? D.addons : [];
    const picks = b.c.kind === "montar" ? b.c.picks : null;
    const v0 = b.p.variants.find((v) => v.label === b.size);
    const group = (title, hint, req, body, count) => `<section class="b-grp"><header class="b-grp-h"><div><h3>${title}</h3>${hint ? `<p>${hint}</p>` : ""}</div><span class="b-tag ${req ? "req" : ""}">${count || (req ? "Obrigatório" : "Opcional")}</span></header>${body}</section>`;
    let html = `<div class="b-head"><button type="button" class="b-x" data-act="close" aria-label="Fechar">×</button><div class="b-art">${art(b.c, b.p)}</div><h2>${esc(b.p.name)}</h2>${b.p.description ? `<p class="b-desc">${esc(b.p.description)}</p>` : ""}<p class="b-from">${v0 && v0.regular ? `<s>${money(v0.regular)}</s> ` : ""}${b.p.variants.length > 1 ? "a partir de " : ""}<b>${money(fromPrice(b.p))}</b></p></div><div class="b-body">`;
    if (b.p.variants.length > 1) {
      html += group("Tamanho", "Escolha 1 opção", true, b.p.variants.map((v) => `<label class="b-opt"><span class="b-opt-t"><b>${esc(sizeName(v.label))}</b>${v.slices ? `<small>${v.slices} pedaços</small>` : /\((.*)\)/.test(v.label) ? `<small>${esc(v.label.match(/\((.*)\)/)[1])}</small>` : ""}${v.max_flavors > 1 && isPizza(b.c) ? `<small>até ${v.max_flavors} sabores</small>` : ""}</span><span class="b-opt-p">${v.regular ? `<s>${money(v.regular)}</s> ` : ""}${money(v.price)}</span><input type="radio" name="size" value="${esc(v.label)}" ${v.label === b.size ? "checked" : ""}></label>`).join(""), "Obrigatório");
    }
    if (isPizza(b.c) && mf > 1) {
      const chosen = b.flavors.length;
      html += group("Sabores", `Escolha até ${mf}. O preço é o do sabor mais caro.`, true, `<div class="b-search"><input type="search" placeholder="Buscar sabor" data-act="fsearch" aria-label="Buscar sabor"></div>` + pool.map(({ c, p }) => { const pr = flavorPrice(p.id, b.size); if (pr == null) return ""; const on = b.flavors.includes(p.id); return `<label class="b-opt flav" data-name="${esc(p.name.toLowerCase())}"><span class="b-mini">${art(c, p)}</span><span class="b-opt-t"><b>${esc(p.name)}</b><small>${esc(p.description)}</small></span><span class="b-opt-p">${money(pr)}</span><input type="checkbox" name="flavor" value="${p.id}" ${on ? "checked" : ""} ${!on && chosen >= mf ? "disabled" : ""}></label>`; }).join(""), `${chosen} de ${mf}`);
    }
    if (borders.length) {
      html += group("Borda", "Escolha 1 opção", false, `<label class="b-opt"><span class="b-opt-t"><b>Sem borda</b></span><span class="b-opt-p"></span><input type="radio" name="border" value="" ${!b.border ? "checked" : ""}></label>` + borders.map((x) => `<label class="b-opt"><span class="b-opt-t"><b>${esc(x.name)}</b><small>${esc(x.group)}</small></span><span class="b-opt-p">+ ${money(x.price)}</span><input type="radio" name="border" value="${x.id}" ${b.border === x.id ? "checked" : ""}></label>`).join(""));
    }
    if (picks) {
      html += group(esc(picks.label), `Escolha até ${mf}, sem custo`, false, picks.options.map((o) => { const on = b.picks.includes(o); return `<label class="b-opt"><span class="b-opt-t"><b>${esc(o)}</b></span><span class="b-opt-p">grátis</span><input type="checkbox" name="pick" value="${esc(o)}" ${on ? "checked" : ""} ${!on && b.picks.length >= mf ? "disabled" : ""}></label>`; }).join(""), `${b.picks.length} de ${mf}`);
    }
    if (addons.length) {
      const half = isPizza(b.c) && b.flavors.length > 1;
      html += group("Adicionais", half ? "Preço de meia pizza" : "", false, addons.map((a) => { const q = b.addons[a.id] || 0; return `<div class="b-opt step"><span class="b-opt-t"><b>${esc(a.name)}</b><small>+ ${money(half ? a.price_half : a.price_whole)}</small></span><span class="b-step"><button type="button" data-act="addon-" data-id="${a.id}" aria-label="Tirar ${esc(a.name)}" ${q ? "" : "disabled"}>−</button><output>${q}</output><button type="button" data-act="addon+" data-id="${a.id}" aria-label="Mais ${esc(a.name)}">+</button></span></div>`; }).join(""));
    }
    html += `<section class="b-grp"><header class="b-grp-h"><div><h3>Alguma observação?</h3></div></header><textarea class="b-notes" maxlength="140" rows="2" placeholder="Ex.: sem cebola, bem assada">${esc(b.notes)}</textarea></section></div>`;
    const miss = missing(b);
    html += `<footer class="b-foot"><span class="b-step big"><button type="button" data-act="qty-" aria-label="Menos" ${b.qty > 1 ? "" : "disabled"}>−</button><output>${b.qty}</output><button type="button" data-act="qty+" aria-label="Mais">+</button></span><button type="button" class="b-add" data-act="add" ${miss ? "disabled" : ""}><span>${miss || "Adicionar"}</span><b>${money(unitPrice(b) * b.qty)}</b></button></footer>`;
    const scroll = el.querySelector(".b-body")?.scrollTop || 0;
    el.innerHTML = html;
    const body = el.querySelector(".b-body"); if (body) body.scrollTop = scroll;
    const rerender = () => renderBuilder(el, b, onAdd, onClose);
    el.onchange = (e) => {
      const t = e.target;
      if (t.name === "size") { b.size = t.value; b.flavors = b.flavors.filter((id) => flavorPrice(id, b.size) != null).slice(0, maxFlavors(b)); if (!b.flavors.length) b.flavors = [b.p.id]; if (b.border && !bordersFor(b).some((x) => x.id === b.border)) b.border = null; b.picks = b.picks.slice(0, maxFlavors(b)); }
      if (t.name === "flavor") { const id = +t.value; b.flavors = t.checked ? [...b.flavors, id] : b.flavors.filter((x) => x !== id); if (b.border && !bordersFor(b).some((x) => x.id === b.border)) b.border = null; }
      if (t.name === "border") b.border = t.value ? +t.value : null;
      if (t.name === "pick") b.picks = t.checked ? [...b.picks, t.value] : b.picks.filter((x) => x !== t.value);
      if (t.classList.contains("b-notes")) { b.notes = t.value; return; }
      rerender();
    };
    el.oninput = (e) => {
      if (e.target.dataset.act === "fsearch") { const q = e.target.value.toLowerCase(); el.querySelectorAll(".flav").forEach((o) => { o.hidden = q && !o.dataset.name.includes(q); }); }
      if (e.target.classList.contains("b-notes")) b.notes = e.target.value;
    };
    el.onclick = (e) => {
      const a = e.target.closest("[data-act]"); if (!a) return;
      const act = a.dataset.act;
      if (act === "close") return onClose();
      if (act === "qty+") b.qty++; else if (act === "qty-") b.qty = Math.max(1, b.qty - 1);
      else if (act === "addon+") b.addons[a.dataset.id] = Math.min(5, (b.addons[a.dataset.id] || 0) + 1);
      else if (act === "addon-") b.addons[a.dataset.id] = Math.max(0, (b.addons[a.dataset.id] || 0) - 1);
      else if (act === "add") { Cart.add(b); return onAdd(b); }
      else return;
      rerender();
    };
  }

  // ---------- sacola ----------
  const Cart = {
    lines: [], mode: "entrega", hood: "", coupon: null, listeners: [],
    on(fn) { this.listeners.push(fn); },
    emit() { this.listeners.forEach((fn) => fn(this)); },
    add(b) {
      this.lines.push({ title: buildTitle(b), detail: buildDetail(b), unit: unitPrice(b), qty: b.qty, art: art(b.c, b.p) });
      this.emit();
    },
    quick(catId, prodId) { const b = newBuild(catId, prodId); this.add(b); },
    qty(i, d) { this.lines[i].qty += d; if (this.lines[i].qty <= 0) this.lines.splice(i, 1); this.emit(); },
    count() { return this.lines.reduce((s, l) => s + l.qty, 0); },
    subtotal() { return this.lines.reduce((s, l) => s + l.unit * l.qty, 0); },
    fee() { if (this.mode === "retirada") return 0; const n = D.neighborhoods.find((x) => x.name === this.hood); return n ? n.fee : null; },
    discount() { const c = this.coupon; if (!c || this.subtotal() < (c.min_order || 0)) return 0; return c.type === "amount" ? Math.min(c.value, this.subtotal()) : this.subtotal() * c.value / 100; },
    total() { return this.subtotal() - this.discount() + (this.fee() || 0); },
    applyCoupon(code) { const c = D.coupons.find((x) => x.code === String(code || "").trim().toUpperCase()); this.coupon = c || null; this.emit(); return c; },
  };

  function renderLines(el) {
    if (!Cart.lines.length) { el.innerHTML = `<div class="c-empty"><div class="c-empty-ico">${catIcon(cats[0])}</div><b>${(window.CART_EMPTY || [])[0] || "Sua sacola está vazia"}</b><p>${(window.CART_EMPTY || [])[1] || "Escolha um item do cardápio para começar."}</p></div>`; return; }
    el.innerHTML = Cart.lines.map((l, i) => `<div class="c-line"><span class="c-art">${l.art}</span><div class="c-txt"><b>${esc(l.title)}</b>${l.detail ? `<small>${esc(l.detail)}</small>` : ""}<span class="c-price">${money(l.unit * l.qty)}</span></div><span class="b-step"><button type="button" data-line="${i}" data-d="-1" aria-label="Diminuir">${l.qty > 1 ? "−" : "🗑"}</button><output>${l.qty}</output><button type="button" data-line="${i}" data-d="1" aria-label="Aumentar">+</button></span></div>`).join("");
    el.onclick = (e) => { const bt = e.target.closest("[data-line]"); if (bt) Cart.qty(+bt.dataset.line, +bt.dataset.d); };
  }
  function renderTotals(el) {
    const fee = Cart.fee(), disc = Cart.discount(), short = D.min_order && Cart.subtotal() < D.min_order;
    el.innerHTML = `<div class="t-row"><span>Subtotal</span><span>${money(Cart.subtotal())}</span></div>${disc ? `<div class="t-row ok"><span>Cupom ${esc(Cart.coupon.code)}</span><span>− ${money(disc)}</span></div>` : ""}<div class="t-row"><span>Taxa de entrega</span><span>${Cart.mode === "retirada" ? "Grátis" : fee == null ? "Escolha o bairro" : money(fee)}</span></div><div class="t-row tot"><span>Total</span><span>${money(Cart.total())}</span></div>${short && Cart.lines.length ? `<p class="t-warn">Faltam ${money(D.min_order - Cart.subtotal())} para o pedido mínimo de ${money(D.min_order)}.</p>` : ""}`;
  }

  /* Checkout: dados, entrega/retirada, pagamento e a mensagem que vai para o WhatsApp da loja. */
  function renderCheckout(el, onBack) {
    const hoods = D.neighborhoods.map((n) => `<option value="${esc(n.name)}" ${Cart.hood === n.name ? "selected" : ""}>${esc(n.name)} · ${money(n.fee)}</option>`).join("");
    el.innerHTML = `<div class="k-head"><button type="button" class="b-x back" data-act="back" aria-label="Voltar">‹</button><h2>Finalizar pedido</h2></div><form class="k-body" novalidate>
      <div class="k-seg" role="radiogroup" aria-label="Como receber"><label><input type="radio" name="mode" value="entrega" ${Cart.mode === "entrega" ? "checked" : ""}><span>Entrega<small>${esc(D.tenant.eta)}</small></span></label><label><input type="radio" name="mode" value="retirada" ${Cart.mode === "retirada" ? "checked" : ""}><span>Retirar na loja<small>${esc(D.tenant.pickup_eta)}</small></span></label></div>
      <fieldset class="k-f"><legend>Seus dados</legend><label>Nome<input name="nome" autocomplete="name" required></label><label>Celular com DDD<input name="tel" inputmode="tel" autocomplete="tel" placeholder="(11) 90000-0000" required></label></fieldset>
      <fieldset class="k-f" ${Cart.mode === "retirada" ? "hidden" : ""}><legend>Endereço</legend><label>Bairro<select name="bairro" required><option value="">Escolha o bairro</option>${hoods}</select></label><div class="k-2"><label>Rua<input name="rua" autocomplete="address-line1" required></label><label class="k-n">Número<input name="num" inputmode="numeric" required></label></div><label>Complemento<input name="comp" placeholder="Apto, bloco, referência"></label></fieldset>
      <fieldset class="k-f" ${Cart.mode === "entrega" ? "hidden" : ""}><legend>Retirada</legend><p class="k-hint">${esc(D.tenant.address)}</p></fieldset>
      <fieldset class="k-f"><legend>Pagamento na ${Cart.mode === "entrega" ? "entrega" : "retirada"}</legend><div class="k-pay">${D.payments.map((p, i) => `<label><input type="radio" name="pag" value="${esc(p)}" ${i === 1 ? "checked" : ""}><span>${esc(p)}</span></label>`).join("")}</div><label class="k-troco" hidden>Troco para quanto?<input name="troco" inputmode="decimal" placeholder="Deixe em branco se não precisar"></label>${D.pix ? `<p class="k-hint">No Pix, o QR Code com o valor aparece depois de enviar.</p>` : ""}</fieldset>
      <fieldset class="k-f"><legend>Cupom</legend><div class="k-2"><label>Código<input name="cupom" value="${esc(Cart.coupon ? Cart.coupon.code : "")}" placeholder="Ex.: ${esc(D.coupons[0] ? D.coupons[0].code : "CUPOM")}" autocapitalize="characters"></label><button type="button" class="k-apply" data-act="cupom">Aplicar</button></div><p class="k-msg" aria-live="polite"></p></fieldset>
      <div class="k-totals"></div>
      <button type="submit" class="k-send">Enviar pedido pelo WhatsApp</button><p class="k-hint center">A loja recebe o pedido no WhatsApp e confirma por lá.</p></form>`;
    const f = el.querySelector("form"), tot = el.querySelector(".k-totals");
    const refresh = () => renderTotals(tot); refresh();
    const troco = () => { el.querySelector(".k-troco").hidden = f.pag.value !== "Dinheiro"; };
    f.onchange = (e) => { if (e.target.name === "mode") { Cart.mode = e.target.value; renderCheckout(el, onBack); Cart.emit(); return; } if (e.target.name === "bairro") { Cart.hood = e.target.value; Cart.emit(); refresh(); } troco(); };
    el.querySelector("[data-act=back]").onclick = onBack;
    el.querySelector("[data-act=cupom]").onclick = () => { const c = Cart.applyCoupon(f.cupom.value); el.querySelector(".k-msg").textContent = c ? (Cart.discount() ? `Cupom aplicado: ${c.text}` : `Esse cupom vale a partir de ${money(c.min_order)}.`) : "Cupom não encontrado. Confira o código."; refresh(); };
    f.onsubmit = (e) => {
      e.preventDefault();
      const need = [...f.querySelectorAll("[required]")].filter((x) => !x.closest("[hidden]") && !x.value.trim());
      f.querySelectorAll(".bad").forEach((x) => x.classList.remove("bad")); need.forEach((x) => x.classList.add("bad"));
      if (need.length) { need[0].focus(); return; }
      if (D.min_order && Cart.subtotal() < D.min_order) return;
      const msg = [`*Pedido – ${D.tenant.name}*`, ...Cart.lines.map((l) => `${l.qty}x ${l.title}${l.detail ? ` (${l.detail})` : ""} – ${money(l.unit * l.qty)}`), "", `Subtotal: ${money(Cart.subtotal())}`, Cart.discount() ? `Cupom ${Cart.coupon.code}: − ${money(Cart.discount())}` : "", `Entrega: ${Cart.mode === "retirada" ? "retirada na loja" : money(Cart.fee())}`, `*Total: ${money(Cart.total())}*`, `Pagamento: ${f.pag.value}`, "", `${f.nome.value} · ${f.tel.value}`, Cart.mode === "entrega" ? `${f.rua.value}, ${f.num.value}${f.comp.value ? " – " + f.comp.value : ""} – ${f.bairro.value}` : "Vou retirar na loja"].filter((x) => x !== "").join("\n");
      el.innerHTML = `<div class="k-head"><button type="button" class="b-x back" data-act="back" aria-label="Voltar">‹</button><h2>Pedido pronto para enviar</h2></div><div class="k-body"><p class="k-hint">No site de verdade, este botão abre o WhatsApp da loja com a mensagem abaixo. No protótipo ele só mostra a mensagem.</p><pre class="k-wa">${esc(msg)}</pre><a class="k-send" href="https://wa.me/${D.tenant.whatsapp}?text=${encodeURIComponent(msg)}" target="_blank" rel="noopener">Abrir o WhatsApp</a></div>`;
      el.querySelector("[data-act=back]").onclick = () => renderCheckout(el, onBack);
    };
  }

  // ---------- status e utilidades ----------
  const status = () => ({ open: D.open, text: D.open ? "Aberto agora" : "Fechado", hours: D.hours_rows });
  const initials = (name) => name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();
  const promoOf = (p) => p.variants.find((v) => v.promo);
  const dailies = () => cats.flatMap((c) => c.products.filter((p) => p.daily).map((p) => ({ c, p })));
  const highlights = () => { const out = []; for (const c of cats) for (const p of c.products) if (promoOf(p) || p.daily) out.push({ c, p }); return out; };

  // folha/gaveta acessível: foco, Esc e trava da rolagem
  function sheet(panel, open) {
    const wrap = panel.closest(".sheet");
    wrap.classList.toggle("on", open); document.body.classList.toggle("lock", open);
    if (open) { wrap._last = document.activeElement; setTimeout(() => (panel.querySelector("input, button") || panel).focus(), 30); }
    else if (wrap._last) wrap._last.focus();
  }
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { const w = document.querySelector(".sheet.on"); if (w) w.dispatchEvent(new CustomEvent("close")); } });

  window.M = { D, $, esc, money, cats, catById, prodById, isPizza, fromPrice, sizeName, art, catIcon, newBuild, renderBuilder, Cart, renderLines, renderTotals, renderCheckout, status, initials, promoOf, dailies, highlights, sheet };
})();
