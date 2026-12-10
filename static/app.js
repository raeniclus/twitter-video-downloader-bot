(() => {
const $ = id => document.getElementById(id);
const SPEED = 30; // px/s, igual para las dos columnas

/* reloj: dd/mm/aaaa hh:mm, rojo si la zona detrás es muy clara */
const clock = $("clock"), hero = $("hero");
const p2 = n => String(n).padStart(2, "0");
let last = "";
function tick() {
  const d = new Date();
  const s = `${p2(d.getDate())}/${p2(d.getMonth() + 1)}/${d.getFullYear()}\u00a0\u00a0${p2(d.getHours())}:${p2(d.getMinutes())}`;
  if (s !== last) { clock.textContent = last = s; checkLight(); }
}
function checkLight() {
  try {
    if (!hero.naturalWidth) return;
    const W = hero.clientWidth, H = hero.clientHeight, nw = hero.naturalWidth, nh = hero.naturalHeight;
    const k = Math.max(W / nw, H / nh), sx = (nw - W / k) / 2, sy = (nh - H / k) / 2;
    const r = clock.getBoundingClientRect(), h = hero.getBoundingClientRect();
    const c = document.createElement("canvas"); c.width = 24; c.height = 8;
    const x = (r.left - h.left) / k + sx, y = (r.top - h.top) / k + sy;
    const ctx = c.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(hero, x, y, r.width / k, r.height / k, 0, 0, 24, 8);
    const px = ctx.getImageData(0, 0, 24, 8).data; let sum = 0;
    for (let i = 0; i < px.length; i += 4) sum += (0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2]) * (px[i + 3] / 255);
    clock.classList.toggle("red", sum / (px.length / 4) > 150);
  } catch (e) {}
}
hero.addEventListener("load", checkLight);
if (hero.complete) checkLight();
document.fonts.ready.then(checkLight);
addEventListener("resize", checkLight);
tick(); setInterval(tick, 1000);

/* columnas: un fragmento repetido sin fin, misma velocidad */
function fill(col, text) {
  const t = col.firstElementChild; t.textContent = "";
  const mk = () => { const p = document.createElement("p"); p.textContent = text; return p; };
  if (!text) return;
  const probe = mk(); t.append(probe);
  const h = probe.getBoundingClientRect().height;
  if (!h) return;
  const n = Math.ceil(col.clientHeight / h) + 1;
  t.textContent = "";
  for (let i = 0; i < n * 2; i++) t.append(mk());
  t.style.setProperty("--h", h * n + "px");
  t.style.animationDuration = (h * n) / SPEED + "s";
}
const cl = $("cl"), cr = $("cr");
function cols() { fill(cl, HOME.l); fill(cr, HOME.r); }
document.fonts.ready.then(cols);
let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(cols, 250); });

/* pantalla del securitron */
const scr = $("scr"), v = $("v"), ns = $("ns"), msg = $("msg"), go = $("go"), dl = $("dl"), bot = $("bot");
const HOSTS = /^(www\.|m\.|mobile\.|vm\.|vt\.)?(x|twitter|tiktok)\.com$/i;
let noise = null;
function setState(s, text) {
  scr.className = "scr " + (s || "");
  msg.textContent = text || "";
  clearInterval(noise);
  if (s === "load" || s === "err") {
    const c = ns.getContext("2d"), im = c.createImageData(ns.width, ns.height);
    const draw = () => { for (let i = 0; i < im.data.length; i += 4) { const g = Math.random() * 200 | 0; im.data[i] = im.data[i + 1] = im.data[i + 2] = g; im.data[i + 3] = 255; } c.putImageData(im, 0, 0); };
    draw(); noise = setInterval(draw, 90);
  }
}
$("f").addEventListener("submit", e => {
  e.preventDefault();
  zoom(false); dl.hidden = true; v.pause(); v.removeAttribute("src"); v.controls = false;
  let u; try { u = new URL($("u").value.trim()); } catch (_) {}
  if (!u || !/^https?:$/.test(u.protocol) || !HOSTS.test(u.hostname)) return setState("err", "solo x o tiktok");
  const src = "/v?url=" + encodeURIComponent(u.href);
  go.disabled = true; setState("load");
  v.src = src; v.load();
  dl.href = src + "&dl=1";
});
v.addEventListener("loadeddata", () => { go.disabled = false; setState("play"); dl.hidden = false; v.play().catch(() => {}); });
v.addEventListener("error", () => { if (!v.getAttribute("src")) return; go.disabled = false; setState("err", "no se pudo"); });

/* tocar la pantalla: se acerca con su marco */
function zoom(on) {
  if (on) {
    const r = scr.getBoundingClientRect(), b = bot.getBoundingClientRect();
    const s = Math.min(innerWidth * .94 / r.width, innerHeight * .8 / r.height);
    bot.style.transformOrigin = `${r.left + r.width / 2 - b.left}px ${r.top + r.height / 2 - b.top}px`;
    bot.style.transform = `translate(${innerWidth / 2 - r.left - r.width / 2}px,${innerHeight / 2 - r.top - r.height / 2}px) scale(${s})`;
    v.controls = true;
  } else { bot.style.transform = ""; v.controls = false; }
  bot.classList.toggle("zoom", on); document.body.classList.toggle("zoom", on);
}
scr.addEventListener("click", () => { if (scr.classList.contains("play") && !bot.classList.contains("zoom")) zoom(true); });
$("veil").addEventListener("click", () => zoom(false));
addEventListener("keydown", e => { if (e.key === "Escape") zoom(false); });
})();
