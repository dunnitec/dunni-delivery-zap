/* Site do cliente — layout “Cardápio rápido”.
   Preços em tabela (uma coluna por tamanho); tocar no preço monta o item naquele tamanho;
   o pedido vai sendo escrito numa comanda ao lado (no celular, numa barra que abre a comanda).
   O navegador só diz O QUE foi escolhido (ids); o preço de verdade é recalculado no servidor
   (app/services/pricing.py). As contas daqui são só a prévia do que o cliente vê. */
const DATA=window.DELIVERY_DATA;
const money=v=>"R$ "+Number(v||0).toFixed(2).replace(".",",").replace(/\B(?=(\d{3})+(?!\d))/g,".");
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const $=(s,el=document)=>el.querySelector(s);
let cart=[];
let WD=false;      // retirar na loja
let PRE_HOOD="";   // bairro escolhido na comanda (frete por bairro): já vem marcado no fechamento
// código do envio: a mesma cesta reenviada (internet caiu depois do servidor gravar) não vira pedido repetido
let CHECKOUT_REF="", REF_CART="";
function checkoutRef(){
  const sig=JSON.stringify(cart.map(i=>[i.sel,i.qty,i.notes]));
  if(sig!==REF_CART){REF_CART=sig;CHECKOUT_REF=(crypto.randomUUID?crypto.randomUUID():Date.now()+"-"+Math.random().toString(36).slice(2));}
  return CHECKOUT_REF;
}
// adicional: preço de pizza pequena só nos tamanhos pequenos; os outros pagam o de inteira (igual ao servidor)
const SMALL_PIZZA=/broto|pequen|mini|individual|meia/i;
const PIZZA_KINDS=["pizza","doce"];
const isPizzaKind=k=>PIZZA_KINDS.includes(k);
const sizeName=l=>String(l||"").replace(/\s*\(.*\)\s*$/,"");
const SITE=Object.assign({show_filter:true,borders_grouped:true,flavor_photos:true,offer_drink:true,allow_pickup:true},DATA.site||{});
// taxas de entrega (painel → Taxas de entrega): entrega grátis a partir de um valor; bairro fora da lista pode pedir?
const DLV=Object.assign({free_from:null,outside:true},DATA.delivery||{});
const freeDel=s=>!!DLV.free_from&&s>=DLV.free_from;
const hoodOf=name=>DATA.neighborhoods.find(x=>x.name===name);
const hoodKey=s=>String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
const PICKUP=SITE.allow_pickup!==false; // loja que só entrega: some a escolha “Retirada” (o servidor também recusa)
const BIZ=DATA.business||{plural:"Pizzas"};

/* ---------- ilustrações: aparecem quando o item ainda não tem foto ---------- */
function rng(seed){let h=2166136261;for(const ch of seed)h=Math.imul(h^ch.charCodeAt(0),16777619);return()=>((h=Math.imul(h^(h>>>15),2246822507),h^=h>>>13,(h>>>0)/4294967296));}
const TOPS=[[/calabresa/i,["#B5352B","#8E2A22"],"disc"],[/frango/i,["#F2DDB8","#E6C88F"],"chunk"],[/margherita|marguerita|manjeric/i,["#3E8E41","#FFFFFF"],"leaf"],
  [/portuguesa/i,["#FFFFFF","#F2C230","#3A5A2B"],"egg"],[/queijo/i,["#F6D46B","#FFF4D1","#E9B949"],"chunk"],[/mussarela/i,["#FFF6DA","#F6E2A6"],"chunk"],
  [/chocolate|brigadeiro|nutella|oreo/i,["#5B3220","#7A4A2E","#E8D5C4"],"chunk"],[/romeu|goiab|morango/i,["#B8303A","#FFF2D9"],"chunk"],[/bacon/i,["#A8432F","#E8A68B"],"chunk"]];
function pizzaSvg(name,sweet){
  const r=rng(name),t=TOPS.find(([re])=>re.test(name))||[null,["#B5352B","#3E8E41"],"disc"],[,cs,shape]=t;let tops="";
  for(let i=0;i<16;i++){const a=r()*Math.PI*2,d=Math.sqrt(r())*30,x=(50+Math.cos(a)*d).toFixed(1),y=(50+Math.sin(a)*d).toFixed(1),c=cs[i%cs.length];
    if(shape==="disc")tops+=`<circle cx="${x}" cy="${y}" r="${(4+r()*2).toFixed(1)}" fill="${c}"/>`;
    else if(shape==="leaf")tops+=`<ellipse cx="${x}" cy="${y}" rx="4.5" ry="2.2" transform="rotate(${(r()*180)|0} ${x} ${y})" fill="${c}"/>`;
    else if(shape==="egg")tops+=i%3===0?`<circle cx="${x}" cy="${y}" r="5" fill="#fff"/><circle cx="${x}" cy="${y}" r="2.3" fill="#F2C230"/>`:`<circle cx="${x}" cy="${y}" r="2.2" fill="${c}"/>`;
    else tops+=`<rect x="${(x-3).toFixed(1)}" y="${(y-2.5).toFixed(1)}" width="${(5+r()*3).toFixed(1)}" height="${(4+r()*2).toFixed(1)}" rx="1.6" transform="rotate(${(r()*90)|0} ${x} ${y})" fill="${c}"/>`;}
  return `<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="46" fill="#E2A458"/><circle cx="50" cy="50" r="40" fill="${sweet?"#6B3B24":"#D2452C"}"/><circle cx="50" cy="50" r="37" fill="${sweet?"#8A5232":"#F4CF73"}"/>${tops}</svg>`;
}
const burgerSvg=n=>{const b=/bacon/i.test(n);return `<svg viewBox="0 0 100 100" aria-hidden="true"><path d="M18 44c0-17 14-26 32-26s32 9 32 26z" fill="#E1A24C"/><g fill="#F7E7C4"><ellipse cx="34" cy="30" rx="2.4" ry="1.3"/><ellipse cx="50" cy="26" rx="2.4" ry="1.3"/><ellipse cx="64" cy="31" rx="2.4" ry="1.3"/><ellipse cx="42" cy="37" rx="2.4" ry="1.3"/><ellipse cx="58" cy="38" rx="2.4" ry="1.3"/></g><rect x="14" y="44" width="72" height="7" rx="3.5" fill="#4FA34A"/><rect x="16" y="50" width="68" height="6" fill="#F4C542"/>${b?'<path d="M15 57h70v5H15z" fill="#B8432F"/>':""}<rect x="15" y="${b?62:56}" width="70" height="11" rx="5.5" fill="#6B3A22"/><path d="M18 ${b?73:67}h64c0 9-8 14-32 14S18 ${b?82:76} 18 ${b?73:67}z" fill="#E1A24C"/></svg>`;};
const comboSvg=n=>`<svg viewBox="0 0 100 100" aria-hidden="true"><g transform="translate(-8 6) scale(.78)">${burgerSvg(n).replace(/<\/?svg[^>]*>/g,"")}</g><rect x="64" y="34" width="22" height="40" rx="5" fill="#E5162A"/><rect x="64" y="40" width="22" height="7" fill="#fff" opacity=".9"/><rect x="67" y="30" width="16" height="5" rx="2" fill="#C9C9C9"/></svg>`;
const bowlSvg=()=>`<svg viewBox="0 0 100 100" aria-hidden="true"><path d="M14 46h72c0 22-16 38-36 38S14 68 14 46z" fill="#fff" stroke="#E6E6E6"/><ellipse cx="50" cy="46" rx="36" ry="10" fill="#4A1D4F"/><path d="M22 44c8-9 20-12 28-12s20 3 28 12" fill="#5E2763"/><circle cx="38" cy="38" r="5" fill="#F4E1B6"/><circle cx="46" cy="36" r="4" fill="#F4E1B6"/><path d="M56 34c4-3 10-2 12 2-4 3-9 3-12-2z" fill="#F5D547"/><circle cx="64" cy="41" r="4.5" fill="#D8283A"/><circle cx="30" cy="44" r="3" fill="#F5D547"/></svg>`;
const drinkSvg=(n,l)=>/água|agua/i.test(n)?`<svg viewBox="0 0 100 100" aria-hidden="true"><path d="M42 12h16v8l6 10v56a6 6 0 0 1-6 6H42a6 6 0 0 1-6-6V30l6-10z" fill="#D9EEF9" stroke="#9CCDEB"/><rect x="40" y="8" width="20" height="6" rx="2" fill="#2A7FC1"/><rect x="36" y="46" width="28" height="18" fill="#2A7FC1"/></svg>`
  :/\b2\s*l\b|litro/i.test(l||"")?`<svg viewBox="0 0 100 100" aria-hidden="true"><path d="M43 10h14v10l8 12v52a7 7 0 0 1-7 7H42a7 7 0 0 1-7-7V32l8-12z" fill="#7A1414"/><rect x="41" y="6" width="18" height="6" rx="2" fill="#E5162A"/><rect x="35" y="46" width="30" height="16" fill="#E5162A"/></svg>`
  :`<svg viewBox="0 0 100 100" aria-hidden="true"><rect x="32" y="18" width="36" height="66" rx="8" fill="#E5162A"/><rect x="32" y="18" width="36" height="8" rx="4" fill="#BDBDBD"/><rect x="32" y="40" width="36" height="20" fill="#fff" opacity=".92"/><path d="M38 50q12-8 24 0" stroke="#E5162A" stroke-width="3" fill="none"/></svg>`;
function art(c,p,label){
  if(c.kind==="pizza"||c.kind==="metro")return pizzaSvg(p.name,false);
  if(c.kind==="doce")return pizzaSvg(p.name,true);
  if(c.kind==="bebida")return drinkSvg(p.name,label||(p.variants[0]||{}).label);
  if(c.kind==="montar")return bowlSvg();
  return p.daily?comboSvg(p.name):burgerSvg(p.name);
}
const thumb=(c,p,label,cls="fl-art")=>p.image?`<img class="${cls}" src="${esc(p.image)}" alt="" loading="lazy">`:`<span class="${cls}">${art(c,p,label)}</span>`;

/* ---------- status aberto/fechado (vem do servidor, horário de Brasília) ---------- */
// a prévia estática não tem servidor e usa o relógio local
let CLOSED=DATA.open===false;
const CLOSED_MSG="Estamos fechados no momento. Confira nossos horários de atendimento.";
function showStatus(open){
  CLOSED=!open;
  const b=$("#st"); if(b){b.classList.toggle("open",open);$("#st-txt").textContent=open?"Aberto agora":"Fechado";}
  const f=$("#ft-st"); if(f){f.textContent=open?"Aberto agora":"Fechado agora";f.classList.toggle("open",open);}
}
(function status(){
  let open=DATA.open;
  if(open===undefined){
    const now=new Date(),d=now.getDay(),m=now.getHours()*60+now.getMinutes(),h=DATA.hours[d],y=DATA.hours[(d+6)%7];open=false;
    if(h){const [a,b]=h;open=m>=a&&m<b;}
    if(y&&y[1]>1440&&m<y[1]-1440)open=true; // expediente de ontem que vai até a madrugada
    showStatus(open);return;
  }
  showStatus(open);
  // o dono pode abrir/fechar pelo painel (ou o horário virar) com o site já aberto: confere de tempos em tempos
  const url=DATA.order_url.replace(/api\/.*$/,"api/status");
  const check=()=>fetch(url,{cache:"no-store"}).then(r=>r.json()).then(r=>{
    if(r.open===!CLOSED)return;
    showStatus(r.open);renderCart();
    toast(r.open?"A loja abriu! Já dá para fazer o pedido.":CLOSED_MSG);
  }).catch(()=>{});
  setInterval(check,30000);
  document.addEventListener("visibilitychange",()=>{if(!document.hidden)check();});
})();
function toggleHours(btn){
  const pop=$("#pop-h"),on=pop.hidden;pop.hidden=!on;btn.setAttribute("aria-expanded",String(on));
}
document.addEventListener("click",e=>{const p=$("#pop-h");if(p&&!p.hidden&&!e.target.closest("#st"))p.hidden=true;});

/* ---------- banners (Aparência → Banners) ---------- */
(function banners(){
  const box=$("#banner");if(!box)return;const sl=[...box.querySelectorAll(".sl")];if(sl.length<2){sl.forEach(s=>s.classList.add("on"));return;}
  let i=0;const go=n=>{i=(n+sl.length)%sl.length;sl.forEach((s,k)=>s.classList.toggle("on",k===i));box.querySelectorAll(".dots i").forEach((d,k)=>d.classList.toggle("on",k===i));};
  box.querySelector(".dots").innerHTML=sl.map((_,k)=>`<i data-k="${k}"></i>`).join("");
  box.querySelector(".dots").onclick=e=>{const d=e.target.closest("[data-k]");if(d)go(+d.dataset.k);};
  go(0);if(!window.matchMedia("(prefers-reduced-motion: reduce)").matches)setInterval(()=>go(i+1),6000);
})();

/* ---------- cardápio em tabela ---------- */
const PROMOS=DATA.promotions||[];
const promoOf=p=>p.variants.find(v=>v.promo);
// busca sem acento e sem maiúscula: “acai” acha “Açaí”, “calabresa” acha “Calabresa”
const norm=t=>String(t||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const findText=(c,p,extra)=>esc(norm([p.name,p.description,extra,c.name].filter(Boolean).join(" ")));
const DAILY=DATA.categories.flatMap(c=>c.products.filter(p=>p.daily&&p.variants.length).map(p=>({c,p,v:p.variants[0]})));
function comboOf(c){const x=c.combo||{};return {sources:x.sources||[],extras:x.extras||[],choice_label:x.choice_label||"",choice_options:x.choice_options||[]};}
function lineName(slug){const c=DATA.categories.find(c=>c.slug===slug);return c?c.name.replace(/^Pizzas? /i,""):slug;}
function comboNote(c){
  const src=comboOf(c).sources.map(lineName),max=c.products[0].variants[0].max_flavors;
  const lines=src.length>1?`das linhas ${src.slice(0,-1).join(", ")} e ${src[src.length-1]}`:`da linha ${src[0]||""}`;
  return `Preço fixo, até ${max} sabor${max>1?"es":""} ${lines}.`;
}
function priceBtn(c,p,label,extra=""){
  const v=p.variants.find(x=>x.label===label);
  if(!v)return `<td class="na"><span class="sr">Não tem neste tamanho</span><span aria-hidden="true">—</span></td>`;
  return `<td><button type="button" class="pb${v.promo?" promo":""}" data-c="${c.id}" data-p="${p.id}" data-s="${esc(v.label)}"${extra} aria-label="${esc(p.name)}${label!=="Único"?" "+esc(sizeName(v.label)):""}, ${money(v.price)}">${v.regular?`<s>${money(v.regular)}</s>`:""}${money(v.price)}</button></td>`;
}
function colHead(l){const m=l.match(/^(.*?)\s*\((.*)\)$/);return `<th scope="col">${esc(m?m[1]:l==="Único"?"Preço":l)}${m?`<small>${esc(m[2])}</small>`:""}</th>`;}
const itemCell=(c,p,label,desc)=>`<td><div class="fl">${thumb(c,p,label)}<div><b>${esc(p.name)}${p.featured?`<span class="tag best">Mais vendida</span>`:""}${promoOf(p)?`<span class="tag">${esc(promoOf(p).promo)}</span>`:""}</b>${desc?`<p>${esc(desc)}</p>`:""}</div></div></td>`;
const CATS=[]; // seções visíveis: {slug, name, count}
(function build(){
  const box=$("#cats");let html="";
  if(DAILY.length){
    CATS.push({slug:"hoje",name:"Só hoje",count:DAILY.length});
    html+=`<section class="cat" id="cat-hoje" data-slug="hoje" aria-labelledby="h-hoje"><div class="cat-h"><div><h2 id="h-hoje">Só hoje</h2><p>Itens que valem só neste dia da semana. Um toque põe no pedido.</p></div></div><div class="tw"><table><thead><tr><th scope="col">Item</th><th scope="col">Preço</th></tr></thead><tbody>${DAILY.map(({c,p,v})=>`<tr data-name="${findText(c,p,"so hoje")}">${itemCell(c,p,v.label,p.description)}${priceBtn(c,p,v.label,' data-daily="1"')}</tr>`).join("")}</tbody></table></div></section>`;
  }
  DATA.categories.forEach(c=>{
    const items=c.products.filter(p=>!p.daily&&p.variants.length);if(!items.length)return;
    CATS.push({slug:c.slug,name:c.name,count:items.length});
    let sub="",head="",rows="";
    if(c.kind==="metro"){
      const p=items[0],v=p.variants[0],ex=comboOf(c).extras;
      sub=comboNote(c);head=`<th scope="col">Combo</th><th scope="col">Preço</th>`;
      rows=`<tr data-name="${findText(c,p,ex.join(" "))}">${itemCell(c,p,v.label,(p.description||"")+(ex.length?` Acompanha: ${ex.join(", ")}.`:""))}${priceBtn(c,p,v.label)}</tr>`;
    } else if(c.kind==="bebida"){
      sub="Toque no preço para pôr no pedido.";head=`<th scope="col">Bebida</th><th scope="col">Preço</th>`;
      rows=items.flatMap(p=>p.variants.map(v=>`<tr data-name="${findText(c,p,v.label)}">${itemCell(c,{...p,variants:[v]},v.label,v.label!=="Único"?v.label:p.description)}${priceBtn(c,p,v.label)}</tr>`)).join("");
    } else {
      const labels=[...new Set(items.flatMap(p=>p.variants.map(v=>v.label)))];
      sub=c.subtitle||(isPizzaKind(c.kind)?"Toque no preço do tamanho. Dá para fazer meio a meio e escolher a borda.":c.kind==="montar"?"Toque no tamanho para escolher os complementos.":"Toque no preço para montar o item.");
      head=`<th scope="col">${isPizzaKind(c.kind)?"Sabor":"Item"}</th>${labels.map(colHead).join("")}`;
      const ordered=[...items.filter(p=>p.featured),...items.filter(p=>!p.featured)];
      rows=ordered.map(p=>`<tr data-name="${findText(c,p)}">${itemCell(c,p,labels[0],p.description)}${labels.map(l=>priceBtn(c,p,l)).join("")}</tr>`).join("");
    }
    html+=`<section class="cat${c.banner?" has-photo":""}" id="cat-${c.slug}" data-slug="${c.slug}" aria-labelledby="h-${c.slug}"><div class="cat-h"><div><h2 id="h-${c.slug}">${esc(c.name)}</h2><p>${esc(sub)}</p></div>${c.banner?`<img class="cat-photo" src="${esc(c.banner)}" alt="" loading="lazy">`:""}</div><div class="tw"><table><thead><tr>${head}</tr></thead><tbody>${rows}</tbody></table></div></section>`;
  });
  box.insertAdjacentHTML("beforeend",html);
  box.querySelectorAll("tbody tr").forEach(tr=>{if(tr.querySelectorAll(".pb").length===1)tr.classList.add("one");});
  $("#cat-sel").insertAdjacentHTML("beforeend",CATS.map(x=>`<option value="${x.slug}">${esc(x.name)} (${x.count})</option>`).join(""));
  // ao rolar, o seletor mostra a categoria que está na tela (como no iFood)
  if("IntersectionObserver" in window){
    const sel=$("#cat-sel");
    const spy=new IntersectionObserver(es=>es.forEach(en=>{if(en.isIntersecting&&!$("#q").value.trim()&&!PICKING)sel.value=en.target.dataset.slug;}),{rootMargin:"-25% 0px -70% 0px"});
    document.querySelectorAll(".cat").forEach(s=>spy.observe(s));
  }
})();
let PICKING=false; // rolagem disparada pelo seletor: o espião não troca a categoria no meio do caminho
function pickCat(slug){
  if(!slug)return;
  if($("#q").value.trim())clearSearch(true);
  const el=document.getElementById("cat-"+slug);if(!el)return;
  PICKING=true;el.scrollIntoView({behavior:window.matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth",block:"start"});
  $("#cat-sel").value=slug;setTimeout(()=>{PICKING=false;},900);
  const h=el.querySelector("h2");if(h){h.setAttribute("tabindex","-1");h.focus({preventScroll:true});}
}
function goCat(slug){const el=document.getElementById("cat-"+slug);if(el)el.scrollIntoView({behavior:"smooth"});}
function filterMenu(){
  const qi=$("#q");if(!qi)return;
  const words=norm(qi.value).trim().split(/\s+/).filter(Boolean),q=words.length>0;
  let hits=0;
  document.querySelectorAll("#cats tbody tr").forEach(tr=>{const ok=!q||words.every(w=>tr.dataset.name.includes(w));tr.hidden=!ok;if(ok)hits++;});
  document.querySelectorAll("#cats .cat").forEach(s=>{s.hidden=q&&![...s.querySelectorAll("tbody tr")].some(r=>!r.hidden);});
  const info=$("#search-info"),none=$("#no-hit");
  info.hidden=!q||!hits;info.textContent=q&&hits?`${hits} ${hits===1?"item encontrado":"itens encontrados"} para “${qi.value.trim()}”`:"";
  none.hidden=!q||hits>0;
  if(q){$("#cat-sel").value="";const bar=$("#menu-bar");if(bar.getBoundingClientRect().top<0||window.scrollY>bar.offsetTop)window.scrollTo({top:Math.max(0,$(".main").offsetTop-8)});}
}
function clearSearch(keepFocus){const qi=$("#q");qi.value="";filterMenu();if(!keepFocus)qi.focus();}
$("#cats").addEventListener("click",e=>{
  // linha com um preço só: tocar em qualquer lugar dela vale como tocar no preço
  let b=e.target.closest(".pb");
  if(!b&&!e.target.closest("a,button,input,select,label")){const tr=e.target.closest("tr.one");b=tr&&tr.querySelector(".pb");}
  if(!b)return;
  const c=DATA.categories.find(x=>x.id===+b.dataset.c),p=c.products.find(x=>x.id===+b.dataset.p),v=p.variants.find(x=>x.label===b.dataset.s);
  if(b.dataset.daily){addDaily(c,p,v);return;}
  if(c.kind==="bebida"){if(CLOSED){toast(CLOSED_MSG);return;}pushDrink(c,p,v,1);renderCart();toast(`${p.name}${v.label!=="Único"?" "+v.label:""} no pedido.`);return;}
  startItem(c,p,v.label);
});
function addDaily(c,p,v){
  if(CLOSED){toast(CLOSED_MSG);return;}
  pushDrink(c,p,v,1);renderCart();toast(`${p.name} no pedido.`);
}
function pushDrink(cat,p,v,qty){
  const same=cart.find(i=>i.sel.category_id===cat.id&&i.sel.flavors[0]===p.id&&i.variant===v.label&&!i.sel.border_id&&!i.sel.addons.length&&!i.notes);
  if(same)same.qty+=qty;
  else cart.push({sel:{category_id:cat.id,variant:v.label,flavors:[p.id],border_id:null,addons:[],combo_choice:null},
    base:v.price,title:p.name,variant:v.label,border:"",addons:"",extras:"",notes:"",price:v.price,qty});
}

/* ---------- montagem do item: uma tela só, com grupos Obrigatório / Opcional ---------- */
let F=null; // {c, label, flavors:[produto+preço], border, addons, picks, choice, qty, notes, drinks}
function variantOf(p,label){return p.variants.find(v=>v.label===label);}
function flavorFrom(c,p,label,tag){const v=variantOf(p,label);return v?{...p,price:v.price,regular:v.regular,promo:v.promo,cat_id:c.id,...(tag?{mix:tag}:{})}:null;}
function startItem(c,p,label){
  if(c.kind==="metro"){const v=p.variants[0];F={c,p,label:v.label,fixed:v.price,flavors:[],border:null,addons:{},picks:[],choice:null,qty:1,notes:"",drinks:{}};}
  else F={c,p,label,flavors:[flavorFrom(c,p,label)],border:null,addons:{},picks:[],choice:null,qty:1,notes:"",drinks:{}};
  renderItem(true);openSheet();
}
const isCombo=()=>F.c.kind==="metro";
const isPizza=()=>isPizzaKind(F.c.kind);
function maxFlavors(){
  if(isCombo())return F.p.variants[0].max_flavors||1;
  if(!isPizza())return 1;
  return Math.max(1,...F.c.products.map(p=>(variantOf(p,F.label)||{}).max_flavors||1));
}
function flavorPool(){
  if(isCombo()){const src=comboOf(F.c).sources;return DATA.categories.filter(c=>c.kind!=="metro"&&c.kind!=="bebida"&&src.includes(c.slug)).flatMap(c=>c.products.filter(p=>!p.daily).map(p=>({...p,price:F.fixed,fixed:true,cat_id:c.id})));}
  const own=F.c.products.filter(p=>!p.daily).map(p=>flavorFrom(F.c,p,F.label)).filter(Boolean);
  if(maxFlavors()<2||!(F.c.mix||[]).length)return own;
  // meio a meio também com sabores de outra linha (o dono liga na categoria), ex.: 1/2 Frango 1/2 Chocolate
  return own.concat(DATA.categories.filter(c=>(F.c.mix||[]).includes(c.slug)).flatMap(c=>c.products.map(p=>flavorFrom(c,p,F.label,c.name.replace(/^Pizzas? /i,""))).filter(Boolean)));
}
const mixOk=()=>!F.flavors.length||F.flavors.some(f=>!f.mix);
function borderOptions(){
  if(!isPizza()||F.flavors.some(f=>f.no_border))return []; // calzone etc.
  return DATA.borders.map((b,i)=>({b,i})).filter(({b})=>!(b.no_sizes||[]).includes(F.label)&&!(b.no_categories||[]).includes(F.c.slug));
}
const borderLabel=b=>b.group.replace(/^Borda /,"")+" - "+b.name;
const picksOf=()=>F.c.picks||{label:"Complementos",options:[]};
const picksMax=()=>F.c.kind==="montar"?((variantOf(F.p,F.label)||{}).max_flavors||0):0;
const addonWhole=()=>!isPizza()||!SMALL_PIZZA.test(F.label);
function drinkList(){return DATA.categories.filter(c=>c.kind==="bebida").flatMap(c=>c.products.filter(p=>!p.daily).flatMap(p=>p.variants.map(v=>({c,p,v}))));}
function drinkPicked(){const l=drinkList();return Object.entries(F.drinks).filter(([i,q])=>q>0&&l[i]).map(([i,q])=>({...l[i],q}));}
const drinksTotal=()=>drinkPicked().reduce((s,d)=>s+d.q*d.v.price,0);
function basePrice(){return isCombo()?F.fixed:Math.max(...F.flavors.map(f=>f.price));}
function unitPrice(){
  let p=basePrice();
  if(F.border!=null)p+=DATA.borders[F.border].price;
  const whole=addonWhole();
  Object.entries(F.addons).forEach(([i,q])=>{const a=DATA.addons[i];p+=q*(whole?a.price_whole:a.price_half);});
  return p;
}
function missing(){
  if(!F.flavors.length)return isCombo()?"Escolha os sabores do combo":"Escolha pelo menos 1 sabor";
  if(!mixOk())return `Escolha pelo menos 1 sabor ${F.c.name.replace(/^Pizzas? /i,"")}`;
  const co=comboOf(F.c);if(isCombo()&&co.choice_options.length&&!F.choice)return `Escolha: ${co.choice_label||"opção do combo"}`;
  return "";
}
// prêmio da fidelidade: pizza da categoria/tamanho do cartão, só com sabores liberados pelo dono
function rewardFits(l,catId,label,ids){return catId===l.category_id&&(!l.size||label===l.size)&&ids.every(id=>l.product_ids.includes(id));}
function rewardTag(pid){return !!(ACC&&(ACC.loyalty||[]).some(l=>l.rewards>0&&rewardFits(l,F.c.id,F.label,[pid])));}
function grp(title,hint,req,body,count){return `<section class="b-grp"><header class="b-grp-h"><div><h3>${title}</h3>${hint?`<p>${hint}</p>`:""}</div><span class="b-tag${req?" req":""}">${count||(req?"Obrigatório":"Opcional")}</span></header>${body}</section>`;}
function renderItem(fresh){
  const md=$("#md"),keep=fresh?0:(md.querySelector(".body")||{}).scrollTop||0,c=F.c,p=F.p,mf=maxFlavors();
  const vs=c.kind==="metro"?[]:p.variants;
  let body="";
  if(vs.length>1){
    body+=grp(isPizza()?"Tamanho":"Tamanho","Escolha 1 opção",true,vs.map(v=>`<label class="b-opt"><span class="b-opt-t"><b>${esc(sizeName(v.label))}</b>${v.slices?`<small>${v.slices} pedaços</small>`:/\((.*)\)/.test(v.label)?`<small>${esc(v.label.match(/\((.*)\)/)[1])}</small>`:""}${isPizza()&&(v.max_flavors||1)>1?`<small>até ${v.max_flavors} sabores</small>`:""}${c.kind==="montar"&&v.max_flavors?`<small>até ${v.max_flavors} ${esc(picksOf().label.toLowerCase())}</small>`:""}</span><span class="b-opt-p">${v.regular?`<s>${money(v.regular)}</s> `:""}${money(v.price)}</span><input type="radio" name="size" value="${esc(v.label)}"${v.label===F.label?" checked":""}></label>`).join(""));
  }
  if(isCombo()||(isPizza()&&mf>1)){
    const pool=flavorPool(),got=F.flavors.length;
    let lastMix=null;
    body+=grp(isCombo()?"Sabores do combo":"Sabores",isCombo()?`Escolha até ${mf}. O preço do combo é fixo.`:`Escolha até ${mf}. O preço é o do sabor mais caro.`,true,
      `<div class="b-search"><input type="search" placeholder="Buscar sabor" data-act="fsearch" aria-label="Buscar sabor"></div>`+
      pool.map(f=>{const on=F.flavors.some(x=>x.id===f.id),head=f.mix&&f.mix!==lastMix?`<p class="b-sep">Sabores ${esc(f.mix)} (meio a meio)</p>`:"";lastMix=f.mix||null;const fc=DATA.categories.find(x=>x.id===f.cat_id)||c;
        return `${head}<label class="b-opt flav" data-name="${esc(f.name.toLowerCase())}">${SITE.flavor_photos?thumb(fc,f,F.label,"b-mini"):""}<span class="b-opt-t"><b>${esc(f.name)}${f.promo?` <i class="tag">${esc(f.promo)}</i>`:""}${!f.fixed&&rewardTag(f.id)?` <i class="gift">vale no seu prêmio</i>`:""}</b>${f.description?`<small>${esc(f.description)}</small>`:""}</span><span class="b-opt-p">${f.fixed?"":`${f.regular?`<s>${money(f.regular)}</s> `:""}${money(f.price)}`}</span><input type="checkbox" name="flavor" value="${f.id}"${on?" checked":""}${!on&&got>=mf?" disabled":""}></label>`;}).join(""),`${got} de ${mf}`);
  }
  const co=comboOf(c);
  if(isCombo()&&co.choice_options.length)body+=grp(esc(co.choice_label||"Escolha uma opção"),"Vem junto com o combo",true,co.choice_options.map(o=>`<label class="b-opt"><span class="b-opt-t"><b>${esc(o)}</b></span><span class="b-opt-p"></span><input type="radio" name="choice" value="${esc(o)}"${F.choice===o?" checked":""}></label>`).join(""));
  const bo=borderOptions();
  if(bo.length){
    const groups=[...new Set(bo.map(o=>o.b.group))],grouped=SITE.borders_grouped&&groups.length>1;
    const row=({b,i},lbl)=>`<label class="b-opt"><span class="b-opt-t"><b>${esc(lbl)}</b>${grouped?"":`<small>${esc(b.group)}</small>`}</span><span class="b-opt-p">+ ${money(b.price)}</span><input type="radio" name="border" value="${i}"${F.border===i?" checked":""}></label>`;
    body+=grp("Borda","Escolha 1 opção",false,`<label class="b-opt"><span class="b-opt-t"><b>Sem borda</b></span><span class="b-opt-p"></span><input type="radio" name="border" value=""${F.border==null?" checked":""}></label>`+
      (grouped?groups.map(g=>`<p class="b-sep">${esc(g)}</p>`+bo.filter(o=>o.b.group===g).map(o=>row(o,o.b.name)).join("")).join(""):bo.map(o=>row(o,o.b.name)).join("")));
  }
  const pm=picksMax();
  if(pm>0&&picksOf().options.length)body+=grp(esc(picksOf().label),`Escolha até ${pm}, sem custo`,false,picksOf().options.map(o=>{const on=F.picks.includes(o);return `<label class="b-opt"><span class="b-opt-t"><b>${esc(o)}</b></span><span class="b-opt-p">grátis</span><input type="checkbox" name="pick" value="${esc(o)}"${on?" checked":""}${!on&&F.picks.length>=pm?" disabled":""}></label>`;}).join(""),`${F.picks.length} de ${pm}`);
  if(c.allows_addons&&DATA.addons.length){
    const whole=addonWhole(),tot=Object.values(F.addons).reduce((s,q)=>s+q,0);
    body+=grp("Adicionais","Até 5 no total",false,DATA.addons.map((a,i)=>{const q=F.addons[i]||0;return `<div class="b-opt step"><span class="b-opt-t"><b>${esc(a.name)}</b><small>+ ${money(whole?a.price_whole:a.price_half)}</small></span><span class="b-step"><button type="button" data-act="addon-" data-i="${i}" aria-label="Tirar ${esc(a.name)}"${q?"":" disabled"}>−</button><output>${q}</output><button type="button" data-act="addon+" data-i="${i}" aria-label="Pôr ${esc(a.name)}"${tot>=5?" disabled":""}>+</button></span></div>`;}).join(""),`${tot} de 5`);
  }
  if(isPizza()&&SITE.offer_drink&&drinkList().length){
    body+=grp("Quer uma bebida?","Vai junto para o pedido",false,drinkList().map(({c:dc,p:dp,v},i)=>{const q=F.drinks[i]||0;return `<div class="b-opt step">${thumb(dc,dp,v.label,"b-mini")}<span class="b-opt-t"><b>${esc(dp.name)}</b><small>${v.label!=="Único"?esc(v.label)+" · ":""}${money(v.price)}</small></span><span class="b-step"><button type="button" data-act="drink-" data-i="${i}" aria-label="Tirar ${esc(dp.name)}"${q?"":" disabled"}>−</button><output>${q}</output><button type="button" data-act="drink+" data-i="${i}" aria-label="Pôr ${esc(dp.name)}">+</button></span></div>`;}).join(""));
  }
  body+=`<section class="b-grp"><header class="b-grp-h"><div><h3>Alguma observação?</h3></div></header><textarea class="b-notes" maxlength="200" rows="2" placeholder="Ex.: sem cebola, bem passada">${esc(F.notes)}</textarea>${isPizza()&&F.flavors.length>1?`<p class="b-note">O valor da pizza é o do sabor mais caro.</p>`:""}${isCombo()?`<p class="b-note">${esc(c.name)}: preço fixo, independente dos sabores.</p>`:""}</section>`;
  const miss=missing(),v0=variantOf(p,F.label)||p.variants[0];
  md.innerHTML=`<button type="button" class="x" data-act="close" aria-label="Fechar">×</button><div class="b-head">${thumb(c,p,F.label,"b-art")}<div><h2>${esc(p.name)}</h2>${p.description?`<p class="b-desc">${esc(p.description)}</p>`:""}<p class="b-from">${vs.length>1?esc(sizeName(F.label))+" · ":""}${v0&&v0.regular&&!isCombo()?`<s>${money(v0.regular)}</s> `:""}<b>${money(isCombo()?F.fixed:(variantOf(p,F.label)||{}).price)}</b></p></div></div>
    <div class="body">${body}</div>
    <div class="ft"><span class="b-step big"><button type="button" data-act="qty-" aria-label="Menos uma"${F.qty>1?"":" disabled"}>−</button><output>${F.qty}</output><button type="button" data-act="qty+" aria-label="Mais uma">+</button></span><button type="button" class="nx b-add" data-act="add"${miss?" disabled":""}><span>${esc(miss||"Adicionar")}</span><b>${money(unitPrice()*F.qty+drinksTotal())}</b></button></div>`;
  const b=md.querySelector(".body");if(b)b.scrollTop=keep;
}
function itemChange(e){
  if(!F||!e.target.closest("#md"))return;const t=e.target;
  if(t.name==="size"){F.label=t.value;
    if(!isCombo()){F.flavors=F.flavors.map(f=>{const src=DATA.categories.find(c=>c.id===f.cat_id)||F.c,pp=src.products.find(x=>x.id===f.id);return pp?flavorFrom(src,pp,F.label,f.mix):null;}).filter(Boolean).slice(0,maxFlavors());
      if(!F.flavors.length)F.flavors=[flavorFrom(F.c,F.p,F.label)].filter(Boolean);}
    F.picks=F.picks.slice(0,picksMax());
  }
  else if(t.name==="flavor"){const id=+t.value;if(t.checked){const f=flavorPool().find(x=>x.id===id);if(f&&F.flavors.length<maxFlavors())F.flavors.push(f);}else F.flavors=F.flavors.filter(x=>x.id!==id);}
  else if(t.name==="border")F.border=t.value===""?null:+t.value;
  else if(t.name==="choice")F.choice=t.value;
  else if(t.name==="pick"){F.picks=t.checked?[...F.picks,t.value]:F.picks.filter(x=>x!==t.value);}
  else return;
  if(F.border!=null&&!borderOptions().some(o=>o.i===F.border))F.border=null;
  renderItem();
}
function itemClick(e){
  const a=e.target.closest("[data-act]");if(!a||!F||!a.closest("#md"))return;const act=a.dataset.act,i=a.dataset.i;
  if(act==="close"){closeModal();return;}
  if(act==="qty+")F.qty=Math.min(50,F.qty+1);else if(act==="qty-")F.qty=Math.max(1,F.qty-1);
  else if(act==="addon+"){if(Object.values(F.addons).reduce((s,q)=>s+q,0)<5)F.addons[i]=(F.addons[i]||0)+1;}
  else if(act==="addon-"){F.addons[i]=Math.max(0,(F.addons[i]||0)-1);if(!F.addons[i])delete F.addons[i];}
  else if(act==="drink+")F.drinks[i]=(F.drinks[i]||0)+1;
  else if(act==="drink-"){F.drinks[i]=Math.max(0,(F.drinks[i]||0)-1);if(!F.drinks[i])delete F.drinks[i];}
  else if(act==="add"){addItem();return;}
  else return;
  renderItem();
}
document.addEventListener("change",itemChange);
document.addEventListener("click",itemClick);
document.addEventListener("input",e=>{
  if(!F||!e.target.closest("#md"))return;
  if(e.target.dataset.act==="fsearch"){const q=e.target.value.toLowerCase();document.querySelectorAll("#md .flav").forEach(o=>{o.hidden=!!q&&!o.dataset.name.includes(q);});}
  if(e.target.classList.contains("b-notes"))F.notes=e.target.value;
});
function addItem(){
  if(missing())return;
  const c=F.c,n=F.flavors.length,single=!isPizza()&&!isCombo();
  const title=single?F.p.name:isCombo()?`${c.name}: ${F.flavors.map(f=>f.name).join(" + ")}`:(n>1?F.flavors.map(f=>`1/${n} ${f.name}`).join(" + "):F.flavors[0].name);
  const co=comboOf(c),extras=isCombo()?[...co.extras,...(co.choice_options.length&&F.choice?[`${co.choice_label||"Escolha"}: ${F.choice}`]:[])].join(", "):c.kind==="montar"?(F.picks.length?`${picksOf().label}: ${F.picks.join(", ")}`:""):"";
  // sel = o que foi escolhido (ids); é isso que o servidor usa para calcular o preço. O resto é só exibição.
  const sel={category_id:c.id,variant:F.label,flavors:F.flavors.map(f=>f.id),border_id:F.border!=null?DATA.borders[F.border].id:null,
    addons:Object.entries(F.addons).map(([i,q])=>({id:DATA.addons[i].id,qty:q})),combo_choice:F.choice||null,...(c.kind==="montar"?{picks:[...F.picks]}:{})};
  cart.push({sel,base:basePrice(),title,variant:F.label,border:F.border!=null?borderLabel(DATA.borders[F.border]):"",
    addons:Object.entries(F.addons).map(([i,q])=>`${q}x ${DATA.addons[i].name}`).join(", "),extras,notes:F.notes.trim(),price:unitPrice(),qty:F.qty});
  const drinks=drinkPicked();drinks.forEach(d=>pushDrink(d.c,d.p,d.v,d.q));
  closeModal();renderCart();
  toast(drinks.length?"Item e bebida no pedido.":"Item adicionado ao pedido.");
}

/* ---------- comanda (pedido) ---------- */
// promoção com bebida: 1 bebida do pedido (ou 1 a cada item da promoção) sai pelo preço combinado (as mais caras
// primeiro). É só a prévia: o servidor faz a mesma conta (services/promotions.py → apply_drinks).
const DRINK_CATS=DATA.categories.filter(c=>c.kind==="bebida"),DRINK_CAT_IDS=new Set(DRINK_CATS.map(c=>c.id));
const FLAVOR_CAT={};DATA.categories.forEach(c=>c.products.forEach(p=>{FLAVOR_CAT[p.id]=c.id;}));
function promoHits(p,i){
  const t=p.target,c=DATA.categories.find(x=>x.id===i.sel.category_id);
  if(!t||!c||c.kind==="bebida")return false;
  if(c.kind==="metro")return t.category_id===c.id&&!t.ids.length&&!t.size;
  return (!t.size||t.size===i.sel.variant)&&i.sel.flavors.every(f=>FLAVOR_CAT[f]===t.category_id&&(!t.ids.length||t.ids.includes(f)));
}
function drinkGifts(){
  const given={},out={off:0,lines:[],open:[]};
  PROMOS.filter(p=>p.drink).forEach(p=>{
    let left=cart.reduce((s,i)=>s+(promoHits(p,i)?i.qty:0),0);if(!left)return;
    const need=p.drink.min||1;left=p.drink.each?Math.floor(left/need):(left>=need?1:0);if(!left)return;
    const ids=p.drink.ids,pr=p.drink.price;
    cart.map((i,idx)=>({i,idx})).filter(({i})=>DRINK_CAT_IDS.has(i.sel.category_id)&&i.price>pr&&(!ids||ids.includes(i.sel.flavors[0])))
      .sort((a,b)=>b.i.price-a.i.price).forEach(({i,idx})=>{
        const take=Math.min(i.qty-(given[idx]||0),left);if(take<=0)return;
        given[idx]=(given[idx]||0)+take;left-=take;out.off+=take*(i.price-pr);
        out.lines.push({promo:p,title:i.title,qty:take,price:pr});
      });
    if(left>0)out.open.push({promo:p,n:left});
  });
  out.off=Math.round(out.off*100)/100;return out;
}
const cartSum=()=>cart.reduce((s,i)=>s+i.price*i.qty,0);
function subtotal(){return Math.round((cartSum()-drinkGifts().off)*100)/100;}
// dentro de “Seu pedido”: a bebida que já entrou na promoção e a que o cliente ainda pode escolher
function drinkHtml(){
  if(!cart.length)return "";
  const g=drinkGifts(),how=p=>p.drink.price?`por ${money(p.drink.price)}`:"grátis";
  return g.lines.map(l=>`<p class="t-perk ok"><b>${esc(l.promo.name)}</b><span>${l.qty}x ${esc(l.title)} ${l.price?`por ${money(l.price)}${l.qty>1?" cada":""}`:"grátis"}</span></p>`).join("")
    +g.open.map(o=>`<button type="button" class="t-perk" onclick="closeModal();goCat('${esc((DRINK_CATS[0]||{}).slug||"")}')"><b>${esc(o.promo.name)}</b><span>Você pode levar ${o.n} ${o.n>1?"bebidas":"bebida"} ${how(o.promo)}. Escolher ›</span></button>`).join("");
}
const drinkRow=cls=>{const off=drinkGifts().off;return off?`<div class="${cls}"><span>Bebida da promoção</span><span>-${money(off)}</span></div>`:"";};
const count=()=>cart.reduce((s,i)=>s+i.qty,0);
function previewFee(){
  if(WD)return 0;
  if(DATA.km)return null;
  const n=hoodOf(PRE_HOOD);return n?(freeDel(subtotal())?0:n.fee):null;
}
function lineDetail(i){return [i.variant&&i.variant!=="Único"?sizeName(i.variant):"",i.border?"Borda "+i.border:"",i.addons?"+ "+i.addons:"",i.extras?(i.sel.picks?i.extras:"Acompanha: "+i.extras):"",i.notes?"Obs.: "+i.notes:""].filter(Boolean).join(" · ");}
function linesHtml(){
  if(!cart.length)return `<div class="empty"><b>Seu pedido está vazio</b><span>Toque num preço do cardápio para começar.</span></div>`;
  return cart.map((i,idx)=>`<div class="ci"><div class="ci-t"><b>${esc(i.title)}</b>${lineDetail(i)?`<small>${esc(lineDetail(i))}</small>`:""}<span class="lt">${money(i.price*i.qty)}</span></div><span class="b-step"><button type="button" data-q="${idx}" data-d="-1" aria-label="${i.qty>1?"Tirar um":"Remover"} ${esc(i.title)}">${i.qty>1?"−":'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 7h14M10 11v6M14 11v6M7 7l1 12h8l1-12M9 7V4h6v3" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'}</button><output>${i.qty}</output><button type="button" data-q="${idx}" data-d="1" aria-label="Mais um ${esc(i.title)}">+</button></span></div>`).join("");
}
// desconto de 1º pedido lembrado dentro do pedido: quem começa a montar sem ver o aviso do topo não perde
function perkHtml(){
  if(!DATA.first_order||!cart.length)return "";
  if(ACC)return ACC.first_order?`<p class="t-perk ok"><b>${esc(ACC.first_order)}</b><span>Já entra no fechamento do pedido.</span></p>`:"";
  if(!DATA.account_url)return "";
  return `<button type="button" class="t-perk" onclick="openAccount('cadastro')"><b>${esc(DATA.first_order.text)}</b><span>Crie seu cadastro para ganhar ›</span></button>`;
}
function freeHtml(){
  if(!DLV.free_from||!cart.length||WD)return "";
  const s=subtotal();
  return s>=DLV.free_from?`<p class="t-perk ok"><b>Entrega grátis</b><span>Seu pedido passou de ${money(DLV.free_from)}.</span></p>`
    :`<p class="t-free">Faltam <b>${money(DLV.free_from-s)}</b> para a entrega grátis.</p>`;
}
function ticketHtml(){
  const f=previewFee(),s=subtotal(),short=DATA.min_order&&s<DATA.min_order;
  return `<h2>Seu pedido</h2><p class="sub">${cart.length?`${count()} ${count()===1?"item":"itens"}`:(PICKUP?"Entrega ou retirada na loja":`Entrega${DATA.tenant.eta?" · "+esc(DATA.tenant.eta):""}`)}</p>
  <div class="seg" role="radiogroup" aria-label="Como receber"${PICKUP?"":" hidden"}><label><input type="radio" name="tmode" value="entrega"${WD?"":" checked"}><span>Entrega<small>${esc(DATA.tenant.eta||"")}</small></span></label><label><input type="radio" name="tmode" value="retirada"${WD?" checked":""}><span>Retirada<small>${esc(DATA.tenant.pickup_eta||"")}</small></span></label></div>
  ${!WD&&!DATA.km&&DATA.neighborhoods.length?`<label class="sr" for="t-hood">Bairro</label><select class="hood" id="t-hood"><option value="">Escolha o bairro para ver a taxa</option>${DATA.neighborhoods.map(n=>`<option value="${esc(n.name)}"${PRE_HOOD===n.name?" selected":""}>${esc(n.name)} · ${money(n.fee)}</option>`).join("")}</select>`:""}
  <div class="t-lines">${linesHtml()}</div>
  ${drinkHtml()}${perkHtml()}${freeHtml()}
  <div class="t-tot"><div class="tr"><span>Subtotal</span><span>${money(cartSum())}</span></div>${drinkRow("tr disc")}<div class="tr"><span>Entrega</span><span>${WD?"Retirada na loja":DATA.km?"Calculada pelo CEP":f==null?"Escolha o bairro":f===0?"Grátis":money(f)}</span></div><div class="tr tot"><span>Total${f==null&&!WD?" (sem entrega)":""}</span><span>${money(s+(f||0))}</span></div>
  ${short&&cart.length?`<p class="warn">Faltam ${money(DATA.min_order-s)} para o pedido mínimo de ${money(DATA.min_order)} (sem a entrega).</p>`:""}
  ${!WD&&cart.length&&hoodOf(PRE_HOOD)&&hoodOf(PRE_HOOD).min&&s<hoodOf(PRE_HOOD).min?`<p class="warn">Para ${esc(PRE_HOOD)} o pedido mínimo é de ${money(hoodOf(PRE_HOOD).min)} (sem a entrega).</p>`:""}
  ${CLOSED?`<p class="warn">${CLOSED_MSG}</p>`:""}</div>
  <button type="button" class="go" data-go-checkout${!cart.length||CLOSED?" disabled":""}>Fechar pedido</button>`;
}
function renderCart(){
  const t=$("#ticket");if(t)t.innerHTML=ticketHtml();
  const n=count();$("#mbar-count").textContent=n;$("#mbar-total").textContent=money(subtotal()+(previewFee()||0));$("#mbar").hidden=!n;
  const sheetTicket=$("#md .ticket-in");if(sheetTicket)sheetTicket.innerHTML=ticketHtml();
}
function cartClick(e){
  const q=e.target.closest("[data-q]");
  if(q){const i=+q.dataset.q;cart[i].qty+=+q.dataset.d;if(cart[i].qty<=0)cart.splice(i,1);renderCart();return;}
  if(e.target.closest("[data-go-checkout]"))openCheckout();
}
function cartChange(e){
  if(e.target.name==="tmode"){WD=e.target.value==="retirada";renderCart();}
  if(e.target.id==="t-hood"){PRE_HOOD=e.target.value;renderCart();}
}
["click","change"].forEach(ev=>document.addEventListener(ev,e=>{if(e.target.closest("#ticket, #md .ticket-in"))(ev==="click"?cartClick:cartChange)(e);}));
function openCart(){
  $("#md").innerHTML=`<button type="button" class="x" onclick="closeModal()" aria-label="Fechar">×</button><div class="body ticket-in">${ticketHtml()}</div>`;
  openSheet();
}
function toast(m){const t=$("#toast");t.textContent=m;t.classList.add("on");clearTimeout(toast._t);toast._t=setTimeout(()=>t.classList.remove("on"),2400);}

/* ---------- janela (painel lateral no computador, de baixo no celular) ---------- */
let LAST_FOCUS=null;
function openSheet(){
  const o=$("#ovl");if(!o.classList.contains("on")){LAST_FOCUS=document.activeElement;}
  o.classList.add("on");document.body.classList.add("lock");
  setTimeout(()=>{const f=$("#md .body input:not([type=radio]):not([type=checkbox]), #md .body select, #md .x");if(f)f.focus({preventScroll:true});},40);
}
function closeModal(){$("#ovl").classList.remove("on");document.body.classList.remove("lock");F=null;if(LAST_FOCUS&&LAST_FOCUS.focus)LAST_FOCUS.focus();}
// toque fora da janela: fecha, menos em formulário (cadastro, entrar, finalizar pedido), que só fecha no X
function backdropClose(){
  if($("#md #accf, #md #ckf")){const x=$("#md .x");if(x){x.classList.remove("nudge");void x.offsetWidth;x.classList.add("nudge");}toast("Para fechar, toque no X.");return;}
  closeModal();
}
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&$("#ovl").classList.contains("on"))backdropClose();});

/* ---------- fechar pedido → WhatsApp ---------- */
function openCheckout(){
  if(!cart.length)return;
  if(CLOSED){toast(CLOSED_MSG);return;}
  if(DATA.min_order&&subtotal()<DATA.min_order){toast(`O pedido mínimo é de ${money(DATA.min_order)} (sem a entrega).`);return;}
  const wd=WD;
  $("#md").innerHTML=`<button type="button" class="x" onclick="closeModal()" aria-label="Fechar">×</button><div class="t"><h2>Fechar pedido</h2><p>${DATA.pix?"Pague pelo Pix aqui no site ou na entrega.":"Pagamento na entrega."} O pedido é enviado pelo WhatsApp.</p></div>
  <form class="body ck" id="ckf" onsubmit="return finish(event)">
    ${ckAccount()}
    <div class="seg" role="radiogroup" aria-label="Como receber"${PICKUP?"":" hidden"}><label><input type="radio" name="modo" value="entrega"${wd?"":" checked"} onchange="ckMode(false)"><span>Entrega<small>${esc(DATA.tenant.eta||"")}</small></span></label><label><input type="radio" name="modo" value="retirada"${wd?" checked":""} onchange="ckMode(true)"><span>Retirar na loja<small>${esc(DATA.tenant.pickup_eta||"")}</small></span></label></div>
    <input type="checkbox" id="ck-wd" hidden${wd?" checked":""}>
    <fieldset class="fs"><legend>Seus dados</legend>
    <label>Nome<input name="nome" required autocomplete="name"></label>
    <label>Telefone / WhatsApp<input name="tel" type="tel" required autocomplete="tel" placeholder="(11) 90000-0000"${ACC?" readonly":""}></label></fieldset>
    <fieldset class="fs" id="addr"${wd?" hidden":""}><legend>Endereço de entrega</legend>
      <div class="res-pick" role="radiogroup" aria-label="Tipo de endereço">${RESIDENCES.map(([v,l])=>`<label><input type="radio" name="tipo" value="${v}"${v==="casa"?" checked":""} onchange="resChange()"><span>${l}${resFee(v)?`<small>+${money(resFee(v))}</small>`:""}</span></label>`).join("")}</div>
      <label id="predio-box" hidden><span id="predio-lbl">Nome do prédio</span><input name="predio" maxlength="120"></label>
      ${DATA.km?`<label>CEP<input name="cep" id="cep" inputmode="numeric" maxlength="9" placeholder="00000-000" autocomplete="postal-code" oninput="cepInput(this)"></label>
      <p class="km-info" id="km-info" aria-live="polite">${KM_ASK_CEP}</p>`:`<label>CEP (opcional: preenche a rua e o bairro)<input name="cep" id="cep" inputmode="numeric" maxlength="9" placeholder="00000-000" autocomplete="postal-code" oninput="cepFill(this)"></label>
      <p class="km-info" id="cep-info" role="status" aria-live="polite" hidden></p>`}
      <label>Rua<input name="rua" autocomplete="address-line1"${DATA.km?` onchange="kmQuote()"`:""}></label>
      <div class="r2"><label class="num">Número<input name="num" inputmode="numeric"${DATA.km?` oninput="kmNumberInput()" onchange="kmQuote()"`:""}></label><label>Complemento<input name="comp"></label></div>
      ${DATA.km?`<label>Bairro<input name="bairro" id="bairro" onchange="kmQuote()"></label>`:`<label>Bairro${DATA.neighborhoods.length>8?`<input type="search" id="bairro-q" placeholder="Digite para buscar o bairro" autocomplete="off" aria-label="Buscar bairro" oninput="hoodFilter(this.value)">`:""}<select name="bairro" id="bairro" onchange="totals()">${hoodOptions("")}</select></label><p class="hood-note" id="hood-note" role="status" aria-live="polite"></p>`}
      <label>Ponto de referência<input name="ref"></label>
    </fieldset>
    <fieldset class="fs" id="pickup"${wd?"":" hidden"}><legend>Retirada</legend><p class="hint">${esc(DATA.tenant.address||"")}</p></fieldset>
    <fieldset class="fs"><legend>Pagamento</legend>
    <div class="pay" role="radiogroup" aria-label="Forma de pagamento">${(DATA.payments||[]).map(p=>`<label><input type="radio" name="pag" value="${esc(p)}" required onchange="payChange()"><span>${esc(p)}</span></label>`).join("")}</div>
    ${DATA.pix?`<p class="pix-note" id="pix-note" hidden>Pix: ao finalizar, aparece o QR Code e o “Pix copia e cola” com o valor do pedido para você pagar no app do banco.</p>`:""}
    <label id="troco" hidden>Troco para quanto? (opcional; maior que o total)<input name="troco" type="number" step="0.01" min="0" inputmode="decimal"></label>
    <label>Dividir a conta?<select name="dividir" onchange="totals()"><option value="">Não, uma pessoa paga tudo</option>${[2,3,4,5,6,7,8,9,10].map(n=>`<option value="${n}">Dividir entre ${n} pessoas</option>`).join("")}</select></label></fieldset>
    <div class="cpn-box" id="cpn-box"></div>
    <div class="sum" id="sum"></div>
    <p class="privacy">Usamos seu nome, telefone e endereço só para entregar e falar sobre o seu pedido.</p>
  </form>
  <div class="ft"><button class="bk" type="button" onclick="openCart()">‹ Voltar</button><button class="nx wa" type="submit" form="ckf">Enviar pelo WhatsApp</button></div>`;
  openSheet();fillRemembered();fillAccount();if(!DATA.km&&PRE_HOOD)setBairro(PRE_HOOD);renderCouponBox();totals();if(DATA.km)kmQuote();
}
function ckMode(wd){WD=wd;$("#ck-wd").checked=wd;$("#addr").hidden=wd;$("#pickup").hidden=!wd;totals();renderCart();}
function payChange(){const v=($("#ckf [name=pag]:checked")||{}).value;$("#troco").hidden=v!=="Dinheiro";const pn=$("#pix-note");if(pn)pn.hidden=v!=="Pix";}
// nome, telefone e endereço ficam salvos só neste aparelho, para o próximo pedido ser mais rápido
const REMEMBER_KEY="cliente_"+DATA.tenant.slug;
/* ---------- Pix com QR Code (painel → Loja → Pix pelo site) ---------- */
function pixBox(r){
  if(r.total<=0)return `<div class="pix-box"><p>Nada a pagar: o desconto cobriu o pedido inteiro.</p></div>`;
  if(r.pix_pending)return `<div class="pix-box"><p>Pix: como a taxa de entrega do seu bairro ainda vai ser confirmada, a loja te manda o valor final pelo WhatsApp.</p></div>`;
  if(!r.pix)return "";
  if(r.pix.auto)setTimeout(()=>pixWatch(r.pix.status_url),3000);
  return `<div class="pix-box" id="pix-box"><h4>Pague com Pix</h4><p class="pix-amount">${money(r.pix.amount)}</p>${r.pix.auto?`<p class="pix-auto" id="pix-auto" role="status" aria-live="polite">Aguardando o pagamento… Assim que você pagar, o pedido é confirmado sozinho.</p>`:""}
    <img class="pix-qr" src="${r.pix.qr}" alt="QR Code do Pix">
    <p class="pix-help">No app do banco: <b>Pix → Ler QR Code</b>. Ou copie o código e use <b>Pix copia e cola</b>:</p>
    <textarea class="pix-code" id="pix-code" readonly rows="3" onclick="this.select()">${esc(r.pix.code)}</textarea>
    <button type="button" class="btn-red pix-copy" onclick="copyPix(this)">Copiar código Pix</button></div>`;
}
// Pix automático: pergunta ao servidor se o pagamento caiu, enquanto a tela de pedido feito estiver aberta
let PIX_TIMER=null;
function pixWatch(url){
  clearInterval(PIX_TIMER);let tries=0;
  PIX_TIMER=setInterval(async()=>{
    const box=$("#pix-box");if(!box||++tries>450){clearInterval(PIX_TIMER);return;} // some com a janela; para depois de ~30 min
    try{
      const j=await (await fetch(url,{cache:"no-store"})).json();
      if(j.paid){clearInterval(PIX_TIMER);box.classList.add("paid");box.innerHTML=`<h4>Pix recebido ✓</h4><p>Pagamento confirmado. Seu pedido já está confirmado na loja.</p>`;toast("Pix recebido. Pedido confirmado!");navigator.vibrate?.([200,100,200]);}
      else if(j.expired||j.cancelled){clearInterval(PIX_TIMER);box.innerHTML=`<h4>${j.cancelled?"Pedido cancelado":"O prazo deste Pix acabou"}</h4><p>Não pague este código. Fale com a loja pelo WhatsApp.</p>`;}
    }catch(e){/* sem conexão: tenta de novo */}
  },4000);
}
function copyPix(btn){
  const ta=$("#pix-code"),ok=()=>{btn.textContent="Código copiado";toast("Código Pix copiado. Cole no app do banco.");};
  if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(ta.value).then(ok,()=>{ta.select();document.execCommand("copy");ok();});
  else{ta.select();document.execCommand("copy");ok();}
}
function remember(p){try{
  // retirada: guarda só nome e telefone, sem apagar o endereço do pedido anterior
  const old=p.withdraw?JSON.parse(localStorage.getItem(REMEMBER_KEY)||"{}")||{}:{};
  localStorage.setItem(REMEMBER_KEY,JSON.stringify(p.withdraw?{...old,nome:p.customer_name,tel:p.customer_phone}:
    {nome:p.customer_name,tel:p.customer_phone,cep:p.cep,rua:p.street,num:p.number,comp:p.complement,bairro:p.neighborhood,ref:p.reference,tipo:p.residence,predio:p.building}));}catch(e){}}
function setResidence(tipo,predio){
  const r=$(`#ckf [name=tipo][value="${tipo}"]`);if(!r||resType()!=="casa")return;
  r.checked=true;const f=$("#ckf");if(predio&&!f.predio.value)f.predio.value=predio;resChange();
}
// bairro: lista (frete por bairro) ou campo de texto (frete por distância)
// lista de bairros do fechamento, filtrada pelo que o cliente digitou (sem diferenciar acento nem maiúscula)
function hoodMatches(q){const k=hoodKey(q);return DATA.neighborhoods.filter(n=>!k||hoodKey(n.name).includes(k));}
function hoodOptions(q,sel=""){
  const k=hoodKey(q),list=hoodMatches(q);
  return `<option value="">${k?(list.length?`${list.length} ${list.length===1?"bairro encontrado":"bairros encontrados"}: selecione`:"Nenhum bairro com esse nome"):"Selecione…"}</option>`
    +list.map(n=>`<option value="${esc(n.name)}"${n.name===sel?" selected":""}>${esc(n.name)} — ${money(n.fee)}</option>`).join("")
    +(DLV.outside?`<option value="__outro__"${sel==="__outro__"?" selected":""}>Outro bairro (taxa a confirmar)</option>`:"");
}
function hoodFilter(q){
  const b=$("#bairro"),list=hoodMatches(q);
  b.innerHTML=hoodOptions(q,b.value);
  if(hoodKey(q)&&list.length===1)b.value=list[0].name; // sobrou um só: já fica escolhido
  totals();
}
function hoodNote(){
  const note=$("#hood-note"),b=$("#bairro");if(!note||!b||DATA.km)return;
  const n=hoodOf(b.value),q=$("#bairro-q"),none=q&&hoodKey(q.value)&&!hoodMatches(q.value).length;
  note.textContent=n&&n.min?`Pedido mínimo para ${n.name}: ${money(n.min)} (sem a entrega).`
    :!DLV.outside&&(none||!b.value)?"Não achou seu bairro na lista? Ainda não entregamos nele.":"";
}
// CEP no fechamento por bairro: busca a rua e o bairro; o cliente só digita o número
let CEP_RUN="";
function cepFill(el){
  const d=el.value.replace(/\D/g,"").slice(0,8);el.value=d.length>5?d.slice(0,5)+"-"+d.slice(5):d;
  const info=$("#cep-info"),say=(t,c)=>{info.hidden=!t;info.className="km-info"+(c?" "+c:"");info.textContent=t;};
  if(d.length!==8){CEP_RUN="";say("");return;}
  if(CEP_RUN===d)return;
  CEP_RUN=d;say("Buscando o endereço…");
  fetch(`/${DATA.tenant.slug}/api/cep/${d}`).then(r=>r.json()).then(r=>{
    if(CEP_RUN!==d)return;const f=$("#ckf");if(!f)return;
    if(!r.ok){CEP_RUN="";say(r.error||"Não deu para buscar o CEP agora. Preencha a rua e o bairro.","bad");return;}
    if(!r.found){say("CEP não encontrado. Confira os números ou preencha a rua e o bairro.","bad");return;}
    if(r.other_city){say(`Este CEP é de ${r.city}/${r.uf}. Confira os números.`,"bad");return;}
    if(r.street)f.rua.value=r.street;
    const n=r.neighborhood&&DATA.neighborhoods.find(x=>hoodKey(x.name)===hoodKey(r.neighborhood)),b=$("#bairro"),q=$("#bairro-q");
    if(n){if(q)q.value="";b.innerHTML=hoodOptions("",n.name);totals();}
    const where=[r.street,r.neighborhood].filter(Boolean).join(", ")+(r.city?` — ${r.city}/${r.uf}`:"");
    if(n)say(`${where}. ${r.street?"Agora digite o número.":"Este CEP não tem rua: preencha a rua e o número."}`,"ok");
    else if(r.neighborhood&&DATA.neighborhoods.length&&!DLV.outside)say(`${where}. Ainda não entregamos neste bairro.`,"bad");
    else say(`${where}. ${r.street?"Agora escolha o bairro e digite o número.":"Preencha a rua, o bairro e o número."}`);
    if(r.street&&!f.num.value)f.num.focus();
  }).catch(()=>{if(CEP_RUN===d){CEP_RUN="";say("Não deu para buscar o CEP agora. Preencha a rua e o bairro.","bad");}});
}
function setBairro(v){const b=$("#bairro");if(!v||!b||b.value)return;if(b.tagName!=="SELECT"||[...b.options].some(o=>o.value===v))b.value=v;}
function fillRemembered(){
  let d=null;try{d=JSON.parse(localStorage.getItem(REMEMBER_KEY)||"null");}catch(e){}
  if(!d)return;const f=$("#ckf");
  ["nome","tel","cep","rua","num","comp","ref"].forEach(k=>{const el=f.querySelector(`[name=${k}]`);if(el&&!el.value&&d[k])el.value=d[k];});
  setBairro(d.bairro);setResidence(d.tipo,d.predio);
}
/* ---------- frete por distância (painel → Entrega → Por distância) ---------- */
let KMQ=null,KMQ_KEY="",KMQ_RUN=null,KMQ_TIMER=null; // última consulta: {status: ok|far|unknown|store|number, km, fee, approx}
const KM_ASK_CEP="Digite o CEP e o número da casa para calcular a entrega.",KM_ASK_NUMBER="Agora digite o número da casa para calcular a entrega.";
const kmKey=()=>{const f=$("#ckf");return [f.cep.value.replace(/\D/g,""),f.rua.value.trim(),f.num.value.trim(),f.bairro.value.trim()].join("|");};
const kmText=v=>Number(v).toFixed(1).replace(".",",");
function cepInput(el){
  const d=el.value.replace(/\D/g,"").slice(0,8);el.value=d.length>5?d.slice(0,5)+"-"+d.slice(5):d;
  if(d.length===8){const f=$("#ckf");f.rua.value="";f.bairro.value="";kmQuote();}
}
// número mudou: o valor antigo já não vale; calcula quando a pessoa para de digitar
function kmNumberInput(){
  clearTimeout(KMQ_TIMER);KMQ=null;KMQ_KEY="";KMQ_RUN=null;
  const f=$("#ckf"),info=$("#km-info");
  info.className="km-info";info.textContent=f.num.value.trim()?"Calculando a entrega…":KM_ASK_NUMBER;totals();
  KMQ_TIMER=setTimeout(kmQuote,700);
}
function kmQuote(){
  const f=$("#ckf");if(!f||!DATA.km)return Promise.resolve();
  clearTimeout(KMQ_TIMER);
  const key=kmKey(),info=$("#km-info");
  if(key===KMQ_KEY&&KMQ_RUN)return KMQ_RUN;
  const cep=f.cep.value.replace(/\D/g,""),rua=f.rua.value.trim(),num=f.num.value.trim(),hood=f.bairro.value.trim();
  if((cep.length!==8&&!rua)||(!num&&rua)){KMQ=null;KMQ_KEY="";KMQ_RUN=null;info.className="km-info";info.textContent=rua?KM_ASK_NUMBER:KM_ASK_CEP;totals();return Promise.resolve();}
  info.textContent="Calculando a entrega…";info.className="km-info";KMQ_KEY=key;
  const qs=new URLSearchParams({cep,street:rua,number:num,neighborhood:hood});
  KMQ_RUN=fetch(DATA.km.quote_url+"?"+qs).then(r=>r.json()).then(r=>{
    if(KMQ_KEY!==key)return;
    if(!r.ok){KMQ=null;info.textContent=r.error||"Não deu para calcular agora. A loja confirma a taxa.";totals();return;}
    const filled=r.street&&!f.rua.value;
    if(filled)f.rua.value=r.street;
    if(r.neighborhood&&!f.bairro.value)f.bairro.value=r.neighborhood;
    // o endereço mudou enquanto calculava: este valor é do endereço antigo, calcula de novo
    if(f.num.value.trim()!==num||(rua&&f.rua.value.trim()!==rua)||(hood&&f.bairro.value.trim()!==hood)||f.cep.value.replace(/\D/g,"")!==cep){KMQ=null;KMQ_KEY="";KMQ_RUN=null;return kmQuote();}
    KMQ=r;KMQ_KEY=kmKey();
    info.className="km-info"+(r.status==="far"?" bad":r.status==="ok"?" ok":"");
    info.textContent=r.status==="number"?KM_ASK_NUMBER:r.status==="ok"?`Entrega: ${kmText(r.km)} km · ${money(r.fee)}${r.approx?" (aproximado: não achamos este número exato no mapa)":""}`:
      r.status==="far"?`Este endereço fica a cerca de ${kmText(r.km)} km. Entregamos até ${kmText(DATA.km.max)} km.${PICKUP?" Você pode retirar na loja.":""}`:
      cep.length===8&&!r.cep_found?"CEP não encontrado. Confira o número ou preencha rua e bairro.":
      "Não achamos este endereço no mapa. A loja confirma a taxa pelo WhatsApp.";
    if(r.status==="number"&&filled)f.num.focus();
    totals();
  }).catch(()=>{if(KMQ_KEY===key){KMQ=null;info.textContent="Sem conexão para calcular. A loja confirma a taxa.";totals();}});
  return KMQ_RUN;
}
// casa, apartamento ou condomínio: o dono pode cobrar a mais na entrega (painel → Entrega)
const RESIDENCES=[["casa","Casa"],["apartamento","Apartamento"],["condominio","Condomínio"]];
const resFee=v=>(DATA.residence_fees||{})[v]||0;
function resType(){const r=$("#ckf [name=tipo]:checked");return r?r.value:"casa";}
function resChange(){
  const v=resType(),box=$("#predio-box"),comp=$("#ckf [name=comp]");
  box.hidden=v==="casa";
  $("#predio-lbl").textContent=v==="condominio"?"Nome do condomínio":"Nome do prédio";
  if(comp)comp.placeholder=v==="apartamento"?"Bloco e apartamento (ex.: bloco B, apto 12)":v==="condominio"?"Quadra, rua interna e nº da casa":"";
  totals();
}
function baseFee(){
  if(DATA.km)return KMQ&&KMQ.status==="ok"?KMQ.fee:null;
  const b=$("#bairro").value;if(!b||b==="__outro__")return null;
  const n=DATA.neighborhoods.find(x=>x.name===b);return n?n.fee:null;
}
function fee(){
  if($("#ck-wd").checked)return 0;
  const f=baseFee();if(f!==null&&freeDel(subtotal()))return 0; // entrega grátis: o servidor faz a mesma conta
  return f===null?null:Math.round((f+resFee(resType()))*100)/100;
}
// mesma conta do servidor (services/split.py): partes iguais, os centavos que sobram nas primeiras
function splitParts(total,n){const c=Math.round(total*100),b=Math.floor(c/n),x=c-b*n;return Array.from({length:n},(_,i)=>(b+(i<x?1:0))/100);}
function splitText(total,n){const p=splitParts(total,n),x=p.filter(v=>v!==p[n-1]).length;return x?`${x} de ${money(p[0])} e ${n-x} de ${money(p[n-1])}`:`${money(p[0])} cada`;}
function totals(){
  const box=$("#sum");if(!box)return;
  hoodNote();
  const f=fee(),s=subtotal(),d=accDiscount(),dv=$("#md [name=dividir]"),n=dv?Number(dv.value):0;
  box.innerHTML=`<div><span>Subtotal</span><span>${money(cartSum())}</span></div>${drinkRow("disc")}${d.value?`<div class="disc"><span>Desconto (${esc(d.note)})</span><span>-${money(d.value)}</span></div>`:""}<div><span>Entrega${f&&DATA.km&&KMQ?` (${kmText(KMQ.km)} km)`:""}</span><span>${f===null?(DATA.km&&KMQ&&KMQ.status==="far"?"fora da área":DATA.km&&!$("#ckf [name=num]").value.trim()?"falta o número":"a confirmar"):$("#ck-wd").checked?"retirada":f===0?"grátis":money(f)}</span></div><div class="tt"><span>Total${f===null?" (sem entrega)":""}</span><span>${money(s-d.value+(f||0))}</span></div>${n>1?`<div class="split"><span>Por pessoa (${n})</span><span>${splitText(s-d.value+(f||0),n)}</span></div>`:""}`;
}
function finish(ev){ev.preventDefault();sendOrder(ev.target);return false;}
async function sendOrder(f){
  const wd=$("#ck-wd").checked;
  if(!f.nome.value.trim()||!f.tel.value.trim()){toast("Informe nome e telefone.");(f.nome.value.trim()?f.tel:f.nome).focus();return false;}
  if(!wd&&(!f.rua.value||!f.num.value||(!DATA.km&&!f.bairro.value))){toast("Preencha o endereço de entrega.");return false;}
  const hn=!wd&&!DATA.km?hoodOf(f.bairro.value):null;
  if(hn&&hn.min&&subtotal()<hn.min){toast(`Para ${hn.name} o pedido mínimo é de ${money(hn.min)} (sem a entrega).`);return false;}
  const pag=($("#ckf [name=pag]:checked")||{}).value||"";
  if(!pag){toast("Escolha a forma de pagamento.");return false;}
  if(!wd&&DATA.km){
    if(kmKey()!==KMQ_KEY||!KMQ_RUN)await kmQuote();else await KMQ_RUN;
    if(KMQ&&KMQ.status==="far"){toast("Este endereço fica fora da nossa área de entrega."+(PICKUP?" Você pode retirar na loja.":""));return false;}
  }
  const cash=pag==="Dinheiro",troco=cash&&f.troco.value?Number(f.troco.value):null;
  const total=subtotal()-accDiscount().value+(fee()||0);
  if(troco!==null&&troco<total-0.004){toast(`O troco tem que ser para um valor maior que o total (${money(total)}).`);f.troco.focus();return false;}
  const payload={withdraw:wd,customer_name:f.nome.value,customer_phone:f.tel.value,street:wd?"":f.rua.value,cep:wd?"":f.cep.value,number:wd?"":f.num.value,complement:wd?"":f.comp.value,residence:wd?"":resType(),building:wd||resType()==="casa"?"":f.predio.value,
    neighborhood:wd?"":(f.bairro.value==="__outro__"?"":f.bairro.value),reference:wd?"":f.ref.value,payment_method:pag,change_for:troco,split_people:f.dividir.value?Number(f.dividir.value):null,coupon:COUPON?COUPON.code:"",use_rewards:usedRewards(),push_endpoint:PUSH_ENDPOINT,client_ref:checkoutRef(),
    items:cart.map(i=>({...i.sel,notes:i.notes,quantity:i.qty,title:i.title,border:i.border,addons_text:i.addons,extras_text:i.extras,unit_price:i.price}))};
  const btn=$("#md .ft .nx");btn.disabled=true;btn.textContent="Enviando…";
  fetch(DATA.order_url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)})
    .then(r=>r.json()).then(r=>{
      if(!r.ok){toast(r.error||"Erro ao enviar pedido.");btn.disabled=false;btn.textContent="Enviar pelo WhatsApp";return;}
      $("#md").innerHTML=`<button type="button" class="x" onclick="closeModal()" aria-label="Fechar">×</button><div class="body succ"><h3>Pedido pronto</h3>${r.order_id?`<p class="succ-num">Pedido <b>#${r.ticket}</b> · Total ${money(r.total)}${r.delivery_fee===null?" + entrega a confirmar":""}</p>`:""}${r.discount?`<p class="disc-ok">Desconto de ${money(r.discount)} (${esc(r.discount_note)})</p>`:""}${r.eta?`<p class="eta-box">${esc(r.eta_label)}: <b>${esc(r.eta)}</b></p>`:""}${r.track_url?`<a class="btn-line" href="${r.track_url}">Acompanhar pedido</a>`:""}${pushAskHtml((r.track_url||"").split("/").pop())}${pixBox(r)}<p>${r.pix&&r.pix.auto?"Pague o Pix acima: o pedido é confirmado sozinho. Se quiser, mande também o pedido pelo WhatsApp.":r.pix?"Depois de pagar, abra o WhatsApp para enviar o pedido e o comprovante para a loja.":"Toque abaixo para abrir o WhatsApp com o pedido preenchido e enviar para a loja."}</p><a class="btn-red btn-wa" href="${r.wa_link}" target="_blank" rel="noopener">Abrir o WhatsApp</a></div><div class="ft"><button class="bk wide" type="button" onclick="closeModal()">Fechar</button></div>`;
      remember(payload);cart=[];REF_CART="";renderCart();accApi("").then(setAcc);if(COUPON)setCoupon(null);
    }).catch(()=>{toast("Falha de conexão. Tente novamente.");btn.disabled=false;btn.textContent="Enviar pelo WhatsApp";});
  return false;
}

/* ---------- conta do cliente: cadastro pelo telefone, histórico, cartões fidelidade e 1º pedido ---------- */
let ACC=null,AFTER_LOGIN=null; // ACC = dados da conta logada (GET /api/conta)
async function accApi(path,body){
  if(!DATA.account_url)return {ok:false,logged:false}; // loja sem cadastro de cliente
  try{
    const r=await fetch(DATA.account_url+path,{method:body?"POST":"GET",headers:body?{"Content-Type":"application/json"}:{},body:body?JSON.stringify(body):undefined,credentials:"same-origin"});
    return await r.json();
  }catch(e){return {ok:false,error:"Falha de conexão. Tente de novo."};}
}
function setAcc(j){
  ACC=j&&j.logged?j:null;renderAccCard();if(ACC&&typeof pushSync==="function")pushSync();
  const l=$("#acc-label");if(l)l.textContent=ACC?ACC.name.split(" ")[0]:"Entrar";
}
function perks(){const p=[];if(DATA.first_order)p.push(DATA.first_order.text);(DATA.loyalty||[]).forEach(x=>p.push(`Cartão ${x.name}: a cada ${x.goal} ${BIZ.plural.toLowerCase()}, ${x.reward}`));return p;}
function stampsHtml(l){let h='<div class="stamps" aria-hidden="true">';for(let i=0;i<l.goal;i++)h+=`<span class="${i<l.filled?"on":""}">${i+1}</span>`;return h+`<span class="gift${l.rewards?" on":""}">★</span></div>`;}
function cardHtml(l,click){
  const head=l.full?`<b class="done">Cartão completo: ${l.rewards>1?l.rewards+" grátis":"1 grátis"} para usar</b>`
    :`${l.filled} de ${l.goal} selos${l.rewards?` · ${l.rewards} grátis para usar`:` · a cada ${l.goal}, ${esc(l.reward_text)}`}`;
  return `<div class="acc-card${l.full?" full":""}"${click?` onclick="openAccount()" role="button" tabindex="0"`:""}><div class="acc-txt"><b>Cartão ${esc(l.name)}</b>
    <small>${head}<br>Você já comprou ${l.total_stamps} ${esc(l.name)}${l.full?(l.saved?` · ${l.saved} selo${l.saved>1?"s":""} guardado${l.saved>1?"s":""} para o próximo cartão`:" · o próximo cartão começa no seu próximo pedido"):""}</small>
    ${l.pending?`<small class="pending">+${l.pending} selo${l.pending>1?"s":""} chegando: assim que a loja confirmar seu pedido</small>`:""}</div>${stampsHtml(l)}</div>`;
}
// o cliente volta para o site (ex.: depois da loja confirmar): atualiza o cartão
document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="visible"&&ACC)accApi("").then(setAcc);});
function sliderHtml(cs,click){return `<div class="acc-slider">${cs.map(l=>cardHtml(l,click)).join("")}</div>`;}
function renderAccCard(){
  const box=$("#acc-card");if(!box)return;
  if(ACC&&ACC.loyalty&&ACC.loyalty.length)box.innerHTML=sliderHtml(ACC.loyalty,true);
  else if(!ACC&&perks().length)box.innerHTML=`<div class="acc-card invite"><div class="acc-txt"><b>Crie seu cadastro e ganhe</b><small>${perks().map(esc).join("<br>")}</small></div><button type="button" class="btn-red" onclick="openAccount('cadastro')">Criar cadastro</button></div>`;
  else box.innerHTML="";
}
function openAccount(tab){$("#md").innerHTML=ACC?accountView():authView(tab||"entrar");openSheet();}
function authView(tab){
  const reg=tab==="cadastro";
  return `<button type="button" class="x" onclick="closeModal()" aria-label="Fechar">×</button><div class="t"><h2>${reg?"Criar cadastro":"Entrar"}</h2><p>Só com seu telefone e uma senha de números.</p></div>
  <form class="body ck" id="accf" onsubmit="return accSubmit(event,'${reg?"cadastro":"entrar"}')">
    ${reg&&perks().length?`<div class="perks">${perks().map(esc).join("<br>")}</div>`:""}
    ${reg?`<label>Nome<input name="name" required autocomplete="name"></label>`:""}
    <label>Telefone / WhatsApp<input name="phone" type="tel" required autocomplete="tel"></label>
    <label>${reg?"Crie uma senha (6 números)":"Senha"}<input name="pin" type="password" inputmode="numeric" pattern="${reg?"[0-9]{6}":"[0-9]{4,6}"}" maxlength="6" required autocomplete="${reg?"new-password":"current-password"}"></label>
    ${reg?`<label>Repita a senha<input name="pin2" type="password" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required autocomplete="new-password"></label>`:""}
    <p class="acc-err" id="acc-err" role="alert"></p>
    <p class="acc-switch">${reg?`Já tem cadastro? <a href="#" onclick="openAccount('entrar');return false">Entrar</a>`:`Ainda não tem? <a href="#" onclick="openAccount('cadastro');return false">Criar cadastro</a>`}</p>
    ${reg?`<p class="privacy">Usamos seu nome e telefone só para os seus pedidos e a fidelidade.</p>`:`<p class="privacy">Esqueceu a senha? Peça uma nova para a loja pelo WhatsApp.</p>`}
  </form><div class="ft"><button class="bk" type="button" onclick="backFromLogin()">‹ Voltar</button><button class="nx" type="submit" form="accf">${reg?"Criar cadastro":"Entrar"}</button></div>`;
}
function backFromLogin(){const fn=AFTER_LOGIN;AFTER_LOGIN=null;if(fn)fn();else closeModal();}
async function accSubmit(ev,mode){
  ev.preventDefault();const f=ev.target,err=$("#acc-err");err.textContent="";
  if(mode==="cadastro"&&f.pin.value!==f.pin2.value){err.textContent="As duas senhas não são iguais.";return false;}
  const btn=$("#md .ft .nx");btn.disabled=true;
  const j=await accApi("/"+mode,mode==="cadastro"?{name:f.name.value,phone:f.phone.value,pin:f.pin.value}:{phone:f.phone.value,pin:f.pin.value});
  btn.disabled=false;
  if(!j.ok){err.textContent=j.error||"Não deu certo. Tente de novo.";return false;}
  setAcc(j);toast(mode==="cadastro"?"Cadastro criado.":`Olá, ${ACC.name.split(" ")[0]}!`);
  if(AFTER_LOGIN){const fn=AFTER_LOGIN;AFTER_LOGIN=null;fn();}else openAccount();
  return false;
}
function accountView(){
  const a=ACC,cs=a.loyalty||[];
  return `<button type="button" class="x" onclick="closeModal()" aria-label="Fechar">×</button><div class="t"><h2>Olá, ${esc(a.name.split(" ")[0])}!</h2><p>${esc(a.phone)}</p></div><div class="body acc">
    ${a.first_order?`<div class="perks">Você tem <b>${esc(a.first_order)}</b>. Já sai no seu próximo pedido.</div>`:""}
    ${cs.length?`<h3>Cartões fidelidade</h3>${sliderHtml(cs,false)}${cs.filter(l=>l.rewards).map(l=>`<p class="gift-note">Você ganhou <b>${l.rewards>1?l.rewards+" × ":""}${esc(l.reward_text)}</b>. Sabores: ${l.flavors.map(esc).join(", ")}. Ponha no pedido e marque “usar” ao fechar.</p>`).join("")}`:""}
    <h3>Meus pedidos</h3>
    ${a.orders.length?a.orders.map(o=>`<div class="hist"><div class="hl"><b>#${o.ticket}</b> · ${esc(o.date)}<small>${o.items.map(esc).join(", ")}</small></div><div class="hr"><span class="st st-${esc(o.status_code)}">${esc(o.status)}</span><b>${money(o.total)}</b>${o.track_url?`<a href="${o.track_url}">Acompanhar</a>`:""}</div></div>`).join(""):`<p class="empty-h">Seus pedidos vão aparecer aqui.</p>`}
    ${pushAccountHtml()}
    <details class="pinchg"><summary>Trocar senha</summary><form onsubmit="return pinChange(event)"><label>Senha atual<input name="pin" type="password" inputmode="numeric" maxlength="6" required></label><label>Senha nova (6 números)<input name="new_pin" type="password" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required></label><button class="btn-red">Trocar senha</button></form></details>
  </div><div class="ft"><button class="bk" type="button" onclick="accLogout()">Sair</button><button class="nx" type="button" onclick="closeModal()">Ver cardápio</button></div>`;
}
async function pinChange(ev){ev.preventDefault();const f=ev.target;const j=await accApi("/senha",{pin:f.pin.value,new_pin:f.new_pin.value});if(!j.ok){toast(j.error);return false;}setAcc(j);toast("Senha trocada.");openAccount();return false;}
async function accLogout(){await accApi("/sair",{});setAcc(null);closeModal();toast("Você saiu da sua conta.");}
function rewardItems(l){return cart.map((i,idx)=>({i,idx})).filter(({i})=>rewardFits(l,i.sel.category_id,i.variant,i.sel.flavors));}
function ckAccount(){
  if(ACC){
    const cs=(ACC.loyalty||[]).filter(l=>l.rewards>0);
    return `<div class="acc-line"><b>Pedido no cadastro de ${esc(ACC.name.split(" ")[0])}</b>${ACC.first_order?`<span>${esc(ACC.first_order)}</span>`:""}
      ${cs.map(l=>rewardItems(l).length?`<label class="use-reward"><input type="checkbox" class="use-reward-cb" data-id="${l.id}" onchange="totals()" checked> Usar ${esc(l.reward_text)}</label>`
        :`<span class="hint">Você tem ${esc(l.reward_text)}: ponha no pedido 1 ${esc(l.name)}${l.size?" "+esc(sizeName(l.size)):""} de um destes sabores: ${l.flavors.map(esc).join(", ")}.</span>`).join("")}</div>`;
  }
  return perks().length?`<div class="acc-line invite"><span>Com cadastro você ganha: ${perks().map(esc).join(" · ")}</span><span class="acc-links"><a href="#" onclick="AFTER_LOGIN=openCheckout;openAccount('cadastro');return false">Criar cadastro</a> · <a href="#" onclick="AFTER_LOGIN=openCheckout;openAccount('entrar');return false">Entrar</a></span></div>`:"";
}
function usedRewards(){return [...document.querySelectorAll(".use-reward-cb:checked")].map(c=>Number(c.dataset.id));}
function fillAccount(){
  if(!ACC)return;const f=$("#ckf");
  // os dados guardados no aparelho são de outra pessoa (outro telefone): limpa antes de usar os da conta
  const digits=x=>String(x||"").replace(/\D/g,"").slice(-11);
  if(digits(f.tel.value)!==digits(ACC.phone)){["nome","rua","num","comp","ref"].forEach(k=>{const el=f.querySelector(`[name=${k}]`);if(el)el.value="";});const b=$("#bairro");if(b)b.value="";}
  f.nome.value=f.nome.value||ACC.name;f.tel.value=ACC.phone;
  const a=ACC.address||{};["rua","num","comp","ref"].forEach(k=>{const el=f.querySelector(`[name=${k}]`);if(el&&!el.value&&a[k])el.value=a[k];});
  setBairro(a.bairro);setResidence(a.tipo,a.predio);
}
// mesma conta do servidor (services/loyalty.py), só para o cliente ver o total antes de enviar
let COUPON=null; // cupom guardado: {code,title,text,type,value,min_order}
function couponOff(rest){ // prévia na tela; quem calcula de verdade é o servidor
  if(!COUPON||subtotal()<(COUPON.min_order||0))return 0;
  return COUPON.type==="percent"?Math.round(rest*COUPON.value+1e-9)/100:Math.min(rest,COUPON.value);
}
function accDiscount(){
  let v=0;const notes=[],s=subtotal(),free={};
  if(ACC)usedRewards().forEach(id=>{
    const l=(ACC.loyalty||[]).find(x=>x.id===id);if(!l)return;
    const opts=rewardItems(l).filter(({i,idx})=>(free[idx]||0)<i.qty);if(!opts.length)return;
    const best=opts.reduce((a,b)=>(b.i.base||0)>(a.i.base||0)?b:a);free[best.idx]=(free[best.idx]||0)+1;v+=best.i.base||0;notes.push(`${l.name} grátis`);
  });
  let first=0;
  if(ACC&&ACC.first_order&&DATA.first_order){const rest=s-v,cents=Math.round(rest*100);first=DATA.first_order.type==="percent"?Math.round(cents*DATA.first_order.value/100+1e-9)/100:Math.min(rest,DATA.first_order.value);}
  const co=couponOff(s-v); // cupom não junta com o 1º pedido: vale o maior
  if(co>first){v+=co;notes.push(`Cupom ${COUPON.code}`);}
  else if(first>0){v+=first;notes.push("1º pedido");}
  return {value:Math.min(v,s),note:notes.join(" + ")};
}

/* ---------- ofertas do topo: promoções, cupons, cadastro e recados ---------- */
function setCoupon(c){
  COUPON=c;
  try{if(c)localStorage.setItem("cupom_"+DATA.tenant.slug,JSON.stringify(c));else localStorage.removeItem("cupom_"+DATA.tenant.slug);}catch(e){}
  renderOffers();
  if($("#cpn-box")){renderCouponBox();totals();}
}
function renderOffers(){
  const box=$("#offers");if(!box)return;
  const items=[];
  PROMOS.forEach(p=>items.push(`<div class="offer promo"><div><b>${esc(p.name)} <span class="off">${esc(p.badge)}</span></b><span>${esc(p.message||p.text)}</span></div><button type="button" onclick="goCat('${esc(p.category)}')">Ver no cardápio</button></div>`));
  (DATA.coupons||[]).forEach((c,i)=>{const got=COUPON&&COUPON.code===c.code;items.push(`<div class="offer cpn${got?" got":""}"><div><b>${esc(c.title||"Cupom "+c.code)}</b><span>Código ${esc(c.code)} · ${esc(c.text)}</span></div><button type="button" onclick="grabCoupon(${i})"${got?" disabled":""}>${got?"Cupom guardado":"Usar cupom"}</button></div>`);});
  box.innerHTML=items.join("");box.hidden=!items.length;
}
function grabCoupon(i){setCoupon(DATA.coupons[i]);toast("Cupom guardado. O desconto entra no fechamento do pedido.");}
function renderCouponBox(){
  const box=$("#cpn-box");if(!box)return;
  if(COUPON){
    const short=subtotal()<(COUPON.min_order||0);
    box.innerHTML=`<div class="cpn-on"><span><b>Cupom ${esc(COUPON.code)}</b><small>${short?`Falta pedido mínimo de ${money(COUPON.min_order)} para valer.`:esc(COUPON.text)}</small></span><button type="button" onclick="setCoupon(null)">Remover</button></div>`;
    return;
  }
  box.innerHTML=`<label>Cupom de desconto<span class="cpn-in"><input id="cpn-code" maxlength="20" placeholder="Digite o código" autocapitalize="characters" onkeydown="if(event.key==='Enter'){event.preventDefault();applyCoupon()}"><button type="button" onclick="applyCoupon()">Aplicar</button></span></label>`;
}
async function applyCoupon(){
  const el=$("#cpn-code"),code=el?el.value.trim():"";
  if(!code){toast("Digite o código do cupom.");return;}
  const tel=$("#ckf [name=tel]");
  try{
    const r=await fetch(`/${DATA.tenant.slug}/api/cupom`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({code,subtotal:subtotal(),phone:tel?tel.value:""})});
    const j=await r.json();
    if(!j.ok){toast(j.error||"Cupom inválido.");return;}
    setCoupon(j.coupon);toast("Cupom aplicado.");
  }catch(e){toast("Falha de conexão. Tente novamente.");}
}
function openPromos(){
  $("#md").innerHTML=`<button type="button" class="x" onclick="closeModal()" aria-label="Fechar">×</button><div class="t"><h2>${PROMOS.length===1?"Promoção de hoje":"Promoções de hoje"}</h2></div><div class="body promos">`+
    PROMOS.map(p=>`<div class="promo-card">${p.image?`<img src="${esc(p.image)}" alt="">`:""}<div class="promo-body"><span class="tag">${esc(p.badge)}</span><h3>${esc(p.name)}</h3><p${p.message?"":' class="promo-rule"'}>${esc(p.message||p.text)}</p>
      <button type="button" class="btn-red" onclick="closeModal();goCat('${esc(p.category)}')">Ver no cardápio</button></div></div>`).join("")+
    `</div><div class="ft"><button class="bk wide" type="button" onclick="closeModal()">Fechar</button></div>`;
  openSheet();
}
(function promoInit(){
  if(!PROMOS.length)return;
  const key="promos_vistas_"+DATA.tenant.slug,ids=PROMOS.filter(p=>p.popup).map(p=>p.id).join(",");
  let seen="";try{seen=sessionStorage.getItem(key)||"";}catch(e){}
  if(ids&&seen!==ids){setTimeout(()=>{if(!$("#ovl").classList.contains("on"))openPromos();},900);try{sessionStorage.setItem(key,ids);}catch(e){}}
})();

/* ---------- app no celular (PWA) e avisos (Web Push) ---------- */
const SLUG=DATA.tenant.slug;
const STANDALONE=window.matchMedia("(display-mode: standalone)").matches||navigator.standalone===true;
const IOS=/iphone|ipad|ipod/i.test(navigator.userAgent);
let SWREG=null,INSTALL_EVT=null,PUSH_ENDPOINT="";
function lsGet(k){try{return localStorage.getItem(k+"_"+SLUG);}catch(e){return null;}}
function lsSet(k,v){try{localStorage.setItem(k+"_"+SLUG,v);}catch(e){}}
if("serviceWorker" in navigator&&DATA.order_url!=="__static__"){
  navigator.serviceWorker.register(`/${SLUG}/sw.js`,{scope:`/${SLUG}/`}).then(r=>{SWREG=r;pushSync();}).catch(()=>{});
}
window.addEventListener("beforeinstallprompt",e=>{e.preventDefault();INSTALL_EVT=e;renderAppBar();});
window.addEventListener("appinstalled",()=>{INSTALL_EVT=null;renderAppBar();toast("App instalado! Procure o ícone na tela do celular.");});
function iosNeedsInstall(){return IOS&&!STANDALONE;}
// convite para instalar o app: só um link discreto no rodapé (não ocupa o topo do cardápio)
function renderAppBar(){
  const box=$("#app-bar");if(!box)return;
  if(!DATA.app||STANDALONE||!(INSTALL_EVT||iosNeedsInstall())){box.innerHTML="";return;}
  box.innerHTML=`<button type="button" class="foot-install" onclick="installApp()">Instalar o app no celular</button>`;
}
function installApp(){
  if(INSTALL_EVT){INSTALL_EVT.prompt();INSTALL_EVT.userChoice.finally(()=>{INSTALL_EVT=null;renderAppBar();});}
  else showIosHelp();
}
function showIosHelp(forPush){
  $("#md").innerHTML=`<button type="button" class="x" onclick="closeModal()" aria-label="Fechar">×</button><div class="t"><h2>Instalar no iPhone</h2><p>${forPush?"No iPhone, os avisos só funcionam com o app instalado.":"Leva 10 segundos."}</p></div>
  <div class="body ios-help"><ol>
    <li>Abra este site no <b>Safari</b>.</li>
    <li>Toque em <b>Compartilhar</b> <span class="ios-share" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 3v12M8 7l4-4 4 4M5 11v9h14v-9" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span> (o quadrado com a seta, na barra de baixo).</li>
    <li>Role e toque em <b>Adicionar à Tela de Início</b>.</li>
    <li>Toque em <b>Adicionar</b>. Pronto: o ícone da ${esc(DATA.tenant.name)} aparece na tela do celular.</li>
    ${forPush?`<li>Abra o app pelo ícone e toque em <b>Ativar avisos</b>.</li>`:""}
  </ol></div><div class="ft"><button class="nx wide" type="button" onclick="closeModal()">Entendi</button></div>`;
  openSheet();
}
function canPush(){return !!(DATA.push_key&&SWREG&&"PushManager" in window&&"Notification" in window);}
function pushOn(){return !!PUSH_ENDPOINT&&"Notification" in window&&Notification.permission==="granted";}
function urlB64(s){const p="=".repeat((4-s.length%4)%4);const r=atob((s+p).replace(/-/g,"+").replace(/_/g,"/"));return Uint8Array.from([...r].map(c=>c.charCodeAt(0)));}
async function pushPost(sub,track){
  try{await fetch(`/${SLUG}/api/push`,{method:"POST",headers:{"Content-Type":"application/json"},credentials:"same-origin",body:JSON.stringify({subscription:sub.toJSON(),track:track||""})});}catch(e){}
}
async function pushSubscribe(track){
  if(!canPush()){if(iosNeedsInstall())showIosHelp(true);else toast("Este navegador não aceita avisos.");return false;}
  const perm=await Notification.requestPermission();
  if(perm!=="granted"){toast("Avisos bloqueados. Dá para liberar nas configurações do navegador.");return false;}
  try{
    let sub=await SWREG.pushManager.getSubscription();
    if(!sub)sub=await SWREG.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:urlB64(DATA.push_key)});
    PUSH_ENDPOINT=sub.endpoint;await pushPost(sub,track);
  }catch(e){toast("Não deu para ativar os avisos agora.");return false;}
  toast("Avisos ativados.");document.querySelectorAll(".push-ask").forEach(el=>el.remove());return true;
}
// já tinha ativado: guarda o endereço (vai junto no pedido) e liga à conta, se entrou
async function pushSync(){
  if(!canPush())return;
  const sub=await SWREG.pushManager.getSubscription();
  PUSH_ENDPOINT=sub&&Notification.permission==="granted"?sub.endpoint:"";
  if(PUSH_ENDPOINT&&ACC)pushPost(sub);
}
function pushAskHtml(track){
  if(pushOn())return "";
  if(canPush())return `<div class="push-ask"><div><b>Quer ser avisado quando o pedido sair?</b><small>A gente avisa no celular quando o pedido for confirmado e quando sair para entrega.</small></div><button type="button" class="btn-red" onclick="pushSubscribe('${esc(track||"")}')">Ativar avisos</button></div>`;
  if(iosNeedsInstall()&&DATA.push_key)return `<div class="push-ask"><div><b>Receba avisos do seu pedido</b><small>No iPhone, instale o app para receber os avisos.</small></div><button type="button" class="btn-red" onclick="showIosHelp(true)">Como instalar</button></div>`;
  return "";
}
async function pushPrefs(body){
  const j=await fetch(`/${SLUG}/api/push/preferencias`,{method:"POST",headers:{"Content-Type":"application/json"},credentials:"same-origin",body:JSON.stringify({endpoint:PUSH_ENDPOINT,...body})}).then(r=>r.json()).catch(()=>({}));
  if(body.off){try{const s=await SWREG.pushManager.getSubscription();if(s)await s.unsubscribe();}catch(e){}PUSH_ENDPOINT="";toast("Avisos desligados.");openAccount();}
  else toast(j.promos?"Você vai receber as promoções.":"Promoções desligadas. Os avisos do pedido continuam.");
}
function pushAccountHtml(){
  if(!DATA.push_key)return "";
  if(pushOn())return `<h3>Avisos no celular</h3><div class="push-prefs"><p>Avisos do pedido ligados.</p><label class="use-reward"><input type="checkbox" checked onchange="pushPrefs({promos:this.checked})"> Receber promoções</label><button type="button" class="link-btn" onclick="pushPrefs({off:true})">Desligar todos os avisos</button></div>`;
  return `<h3>Avisos no celular</h3>${pushAskHtml("")||`<p class="hint">Este navegador não aceita avisos.</p>`}`;
}

/* ---------- início ---------- */
try{COUPON=JSON.parse(localStorage.getItem("cupom_"+DATA.tenant.slug)||"null");}catch(e){COUPON=null;}
renderOffers();renderCart();renderAppBar();
accApi("").then(setAcc);

/* ---------- atendente virtual: botão “Dúvidas?” e conversa com a IA (services/assistant.py) ---------- */
const AI=DATA.assistant,AI_KEY="duvidas_"+DATA.tenant.slug;
let AI_LOG=[],AI_BUSY=false;
try{AI_LOG=JSON.parse(sessionStorage.getItem(AI_KEY)||"[]");}catch(e){}
function aiBubbles(){
  const hello=`Oi! Sou o atendente virtual da ${DATA.tenant.name}. Posso tirar dúvidas sobre sabores, preços, entrega e promoções.`;
  return [{role:"assistant",text:hello},...AI_LOG].map(m=>`<div class="ai-msg ${m.role==="user"?"me":"bot"}${m.error?" err":""}">${esc(m.text).replace(/\n/g,"<br>")}</div>`).join("")
    +(AI_BUSY?`<div class="ai-msg bot wait" aria-label="Respondendo">Digitando…</div>`:"");
}
function aiRender(){const b=$("#ai-log");if(!b)return;b.innerHTML=aiBubbles();b.scrollTop=b.scrollHeight;}
function openChat(){
  $("#md").innerHTML=`<button type="button" class="x" onclick="closeModal()" aria-label="Fechar">×</button><div class="t"><h2>Dúvidas?</h2><p class="sub">Atendente virtual. O pedido é feito no cardápio.</p></div>
    <div class="body ai-log" id="ai-log" aria-live="polite"></div>
    <form class="ft ai-form" onsubmit="aiSend(event)"><input id="ai-in" maxlength="600" autocomplete="off" placeholder="Escreva sua dúvida" aria-label="Sua dúvida"><button class="btn-red" id="ai-go">Enviar</button></form>`;
  openSheet();aiRender();
}
async function aiSend(ev){
  ev.preventDefault();
  const inp=$("#ai-in"),text=inp.value.trim();if(!text||AI_BUSY)return;
  AI_LOG=AI_LOG.filter(m=>!m.error);AI_LOG.push({role:"user",text});inp.value="";AI_BUSY=true;aiRender();
  let answer={role:"assistant",text:"Falha de conexão. Tente de novo.",error:true};
  try{
    const r=await fetch(AI.url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({messages:AI_LOG.map(({role,text})=>({role,text}))})});
    const j=await r.json();
    answer=j.ok?{role:"assistant",text:j.reply}:{role:"assistant",text:j.error||answer.text,error:true};
  }catch(e){}
  AI_BUSY=false;AI_LOG.push(answer);
  try{sessionStorage.setItem(AI_KEY,JSON.stringify(AI_LOG.filter(m=>!m.error).slice(-12)));}catch(e){}
  aiRender();const again=$("#ai-in");if(again)again.focus();
}
(function aiInit(){
  if(!AI)return;
  const b=document.createElement("button");b.type="button";b.className="ai-fab";b.id="ai-fab";b.onclick=openChat;
  b.innerHTML=`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg><span>Dúvidas?</span>`;
  document.body.appendChild(b);
})();
