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

/* columnas: un fragmento repetido sin fin; se mueven con JS (no depende de animaciones CSS) */
const lanes = [];
function fill(col, text, dir) {
  const t = col.firstElementChild; t.textContent = "";
  const i = lanes.findIndex(l => l.t === t); if (i > -1) lanes.splice(i, 1);
  if (!text) return;
  const mk = () => { const p = document.createElement("p"); p.textContent = text; return p; };
  const probe = mk(); t.append(probe);
  const h = probe.getBoundingClientRect().height;
  if (!h) return;
  const n = Math.ceil(col.clientHeight / h) + 1;
  t.textContent = "";
  for (let k = 0; k < n * 2; k++) t.append(mk());
  lanes.push({ t, h: h * n, dir });
}
function frame(now) {
  const s = now / 1000 * SPEED;
  for (const l of lanes) { const o = s % l.h; l.t.style.transform = `translate3d(0,${l.dir < 0 ? -o : o - l.h}px,0)`; }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
const cl = $("cl"), cr = $("cr");
function cols() { fill(cl, HOME.l, -1); fill(cr, HOME.r, 1); }
document.fonts.ready.then(cols); cols();
let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(cols, 250); });

/* pantalla del securitron */
const scr = $("scr"), v = $("v"), ns = $("ns"), msg = $("msg"), go = $("go"), dl = $("dl"), ctl = $("ctl");
const HOSTS = /^(www\.|m\.|mobile\.|vm\.|vt\.)?(x|twitter|tiktok)\.com$/i;
let noise = null;
function setState(s, text) {
  scr.className = "scr " + (s || "");
  msg.textContent = text || "";
  clearInterval(noise);
  ctl.hidden = s !== "play";
  if (s === "load" || s === "err") {
    const c = ns.getContext("2d"), im = c.createImageData(ns.width, ns.height);
    const draw = () => { for (let i = 0; i < im.data.length; i += 4) { const g = Math.random() * 200 | 0; im.data[i] = im.data[i + 1] = im.data[i + 2] = g; im.data[i + 3] = 255; } c.putImageData(im, 0, 0); };
    draw(); noise = setInterval(draw, 90);
  }
}
$("f").addEventListener("submit", e => {
  e.preventDefault();
  closePop(); dl.hidden = true; v.pause(); v.removeAttribute("src");
  let u; try { u = new URL($("u").value.trim()); } catch (_) {}
  if (!u || !/^https?:$/.test(u.protocol) || !HOSTS.test(u.hostname)) return setState("err", "solo x o tiktok");
  const src = "/v?url=" + encodeURIComponent(u.href);
  go.disabled = true; setState("load");
  v.src = src; v.load();
  dl.href = src + "&dl=1";
});
v.addEventListener("loadeddata", () => { go.disabled = false; setState("play"); dl.hidden = false; v.muted = true; v.volume = +$("vol").value; v.play().catch(() => {}); });
v.addEventListener("error", () => { if (!v.getAttribute("src")) return; go.disabled = false; setState("err", "no se pudo"); });

/* controles propios: pausa, progreso, volumen, ampliar */
const I = {
  play: '<svg viewBox="0 0 24 24"><path d="M7 4.5v15l12-7.5z"/></svg>',
  pause: '<svg viewBox="0 0 24 24"><path d="M8 5v14M16 5v14"/></svg>',
  vol: '<svg viewBox="0 0 24 24"><path d="M4 9.5v5h4l5 4v-13l-5 4z"/><path d="M16.5 9a4 4 0 0 1 0 6"/></svg>',
  mute: '<svg viewBox="0 0 24 24"><path d="M4 9.5v5h4l5 4v-13l-5 4z"/><path d="M16 9.5l5 5M21 9.5l-5 5"/></svg>',
  big: '<svg viewBox="0 0 24 24"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>'
};
const pp = $("pp"), mu = $("mu"), seek = $("seek"), vol = $("vol");
$("big").innerHTML = I.big;
const icons = () => { pp.innerHTML = v.paused ? I.play : I.pause; pp.setAttribute("aria-label", v.paused ? "reproducir" : "pausa"); mu.innerHTML = v.muted || v.volume === 0 ? I.mute : I.vol; };
icons();
pp.onclick = () => (v.paused ? v.play() : v.pause());
mu.onclick = () => { v.muted = !v.muted; icons(); };
vol.oninput = () => { v.volume = +vol.value; v.muted = v.volume === 0; icons(); };
seek.oninput = () => { if (v.duration) v.currentTime = v.duration * seek.value / 1000; };
v.addEventListener("timeupdate", () => { if (v.duration && document.activeElement !== seek) seek.value = v.currentTime / v.duration * 1000; });
["play", "pause", "volumechange", "ended"].forEach(ev => v.addEventListener(ev, icons));

/* ventana emergente: el video a su tamaño, encima de todo */
const pop = $("pop"), slot = $("slot");
function openPop() {
  if (!pop.hidden) return;
  const was = !v.paused;
  slot.append(v); v.controls = true; pop.hidden = false; document.body.classList.add("lock");
  if (was) v.play().catch(() => {});
}
function closePop() {
  if (pop.hidden) return;
  const was = !v.paused;
  scr.insertBefore(v, ns); v.controls = false; pop.hidden = true; document.body.classList.remove("lock");
  if (was) v.play().catch(() => {});
}
scr.addEventListener("click", () => { if (scr.classList.contains("play")) openPop(); });
$("big").onclick = openPop;
$("cx").onclick = closePop;
pop.addEventListener("click", e => { if (e.target === pop) closePop(); });
addEventListener("keydown", e => { if (e.key === "Escape") closePop(); });
})();
