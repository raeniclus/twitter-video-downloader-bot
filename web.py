import hashlib
import html
import json
import mimetypes
import random
import re
import logging
import os
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, unquote, urlparse

import yt_dlp

HOSTS = {
    "x.com", "www.x.com", "twitter.com", "www.twitter.com", "mobile.twitter.com",
    "tiktok.com", "www.tiktok.com", "m.tiktok.com", "vm.tiktok.com", "vt.tiktok.com",
}
ROOT = Path(__file__).parent
STATIC = ROOT / "static"
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("font/woff", ".woff")
CACHE_TTL = 600  # el navegador pide el video por trozos; así no se re-resuelve cada vez
_cache = {}  # shortcut: sin límite de tamaño, basta para uso personal

def fragmentos():
    """frases.txt: dos lineas en blanco separan fragmentos; una sola linea en blanco queda dentro del fragmento."""
    try:
        raw = (ROOT / "frases.txt").read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
    except OSError:
        return []
    return [p.strip() for p in re.split(r"\n(?:[ \t]*\n){2,}", raw) if p.strip()]


def fotos_hero():
    d = STATIC / "hero"
    ok = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
    return sorted(p.name for p in d.iterdir() if p.suffix.lower() in ok) if d.is_dir() else []


_vers = {}  # ruta -> ((mtime, tamaño), hash)


def _asset(rel):
    """Bytes que se sirven para static/<rel>. En el CSS, las url(/static/...) también llevan versión."""
    data = (STATIC / rel).read_bytes()
    if rel.endswith(".css"):
        data = versionar(data.decode("utf-8")).encode()
    return data


def version(rel):
    """Huella corta del contenido: cambia solo cuando el archivo cambia."""
    try:
        p = (STATIC / rel).resolve()
        if STATIC.resolve() not in p.parents or not p.is_file():
            return ""
        if rel.endswith(".css"):  # depende de sus fuentes/imagenes: se recalcula (es chico)
            return hashlib.sha256(_asset(rel)).hexdigest()[:10]
        st = p.stat()
        key = (st.st_mtime_ns, st.st_size)
        hit = _vers.get(rel)
        if hit and hit[0] == key:
            return hit[1]
        h = hashlib.sha256(p.read_bytes()).hexdigest()[:10]
        _vers[rel] = (key, h)
        return h
    except OSError:
        return ""


def versionar(text):
    """/static/x.css -> /static/x.css?v=<huella>. Asi el navegador nunca mezcla un HTML nuevo con CSS/JS viejos."""
    def sub(m):
        v = version(unquote(m.group(1)))
        return f"/static/{m.group(1)}?v={v}" if v else m.group(0)
    return re.sub(r"/static/([^\"'\s)?]+)(?=[\"'\s)])", sub, text)


def pagina(url):
    """index.html con una foto y dos fragmentos distintos elegidos al azar en cada visita."""
    fotos, frases = fotos_hero(), fragmentos()
    if fotos:
        f = random.choice(fotos)
        foto = f"/static/hero/{quote(f)}?v={version('hero/' + f)}"
    else:
        foto = ""
    izq, der = (random.sample(frases, 2) if len(frases) > 1 else (frases * 2 + ["", ""])[:2])
    home = json.dumps({"l": izq, "r": der}, ensure_ascii=False).replace("</", "<\\/")
    # versionar va antes de insertar nada de afuera (frases, enlace del usuario)
    page = versionar((STATIC / "index.html").read_text(encoding="utf-8"))
    # @URL@ va al final: asi lo pegado por el usuario nunca se vuelve a procesar
    page = page.replace("@HERO@", foto).replace("@HOME@", home)
    return page.replace("@URL@", html.escape(url, quote=True)).encode()



def resolve(url):
    """Devuelve (url_directa, headers) del mp4; no descarga nada al disco."""
    hit = _cache.get(url)
    if hit and hit[0] > time.time():
        return hit[1], hit[2]
    opts = {"quiet": True, "no_warnings": True, "format": "best[ext=mp4]/best"}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
        info = (info.get("entries") or [info])[0]
        direct, headers = info["url"], dict(info.get("http_headers") or {})
        # yt-dlp ya no incluye Cookie en http_headers y el CDN de TikTok la exige
        cookie = "; ".join(f"{c.name}={c.value}" for c in ydl.cookiejar.get_cookies_for_url(direct))
    if cookie:
        headers["Cookie"] = cookie
    _cache[url] = (time.time() + CACHE_TTL, direct, headers)
    return direct, headers


class Handler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        # UptimeRobot puede sondear con HEAD; sin esto el servidor respondería 501 y el monitor marcaría caída.
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        q = parse_qs(parsed.query)
        url = q.get("url", [""])[0].strip()
        if parsed.path == "/v":
            return self.stream(url, "dl" in q)
        if parsed.path in ("/", "/index.html"):
            return self.send_body(pagina(url), "text/html; charset=utf-8", "no-store")
        if parsed.path == "/favicon.ico":
            return self.static("favicon.png")
        if parsed.path.startswith("/static/"):
            return self.static(unquote(parsed.path[8:]), "v" in q)
        self.send_error(404)

    def static(self, rel, versioned=False):
        p = (STATIC / rel).resolve()
        if STATIC.resolve() not in p.parents or not p.is_file():
            return self.send_error(404)
        ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        # con ?v=<huella> la URL cambia si el archivo cambia, asi que puede guardarse un año;
        # sin version (favicon.ico, enlaces viejos) se revalida siempre.
        cache = "public, max-age=31536000, immutable" if versioned else "no-cache"
        self.send_body(_asset(rel), ctype, cache)

    def stream(self, url, download):
        # El navegador no puede pedir video.twimg.com directo (403); lo traemos nosotros.
        try:
            if urlparse(url).hostname not in HOSTS:  # evita usar el server con otros sitios
                raise ValueError("host no permitido")
            direct, headers = resolve(url)
            req = urllib.request.Request(direct, headers=dict(headers))
            if self.headers.get("Range"):  # necesario para poder avanzar/retroceder el video
                req.add_header("Range", self.headers["Range"])
            up = urllib.request.urlopen(req, timeout=30)
        except HTTPError as e:
            logging.warning("El sitio respondió %s para %s", e.code, url)
            self.send_error(502, f"El sitio respondió {e.code}")
            return
        except Exception:
            logging.exception("No se pudo obtener %s", url)  # la causa real queda en los Logs de Render
            self.send_error(502, "No se pudo obtener el video")
            return
        with up:
            self.send_response(up.status)
            for h in ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges"):
                if up.headers.get(h):
                    self.send_header(h, up.headers[h])
            if download:
                self.send_header("Content-Disposition", 'attachment; filename="video.mp4"')
            self.end_headers()
            try:
                while chunk := up.read(64 * 1024):
                    self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass  # el navegador cerró la conexión (normal al saltar en el video)

    def send_body(self, data, content_type, cache=None):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if cache:
            self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args):
        return


def start_web_server():
    port = int(os.environ.get("PORT", 10000))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()