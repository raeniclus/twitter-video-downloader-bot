"""Webhook de la WhatsApp Cloud API: recibe una imagen/video y responde con un sticker.

Solo atiende al número de WA_ALLOWED_NUMBER. Si falta alguna variable WA_*, las rutas
devuelven 404 y el resto del servidor (bot de Telegram, página web) sigue igual.
"""
import hashlib
import hmac
import json
import logging
import os
import threading

import httpx

import stickers

log = logging.getLogger("whatsapp")
GRAPH = "https://graph.facebook.com/" + os.getenv("WA_GRAPH_VERSION", "v23.0")
REQUIRED = ("WA_TOKEN", "WA_PHONE_ID", "WA_VERIFY_TOKEN", "WA_APP_SECRET", "WA_ALLOWED_NUMBER")


def _env(name):
    return os.getenv(name, "")


def enabled():
    return all(_env(k) for k in REQUIRED)


def _eq(a, b):
    return hmac.compare_digest(a.encode(), b.encode())


def _reply(h, code, body=b""):
    h.send_response(code)
    h.send_header("Content-Type", "text/plain")
    h.send_header("Content-Length", str(len(body)))
    h.end_headers()
    h.wfile.write(body)


def verify(h, query):
    """GET: Meta llama aquí una vez al registrar el webhook."""
    if not enabled():
        return _reply(h, 404)
    q = {k: v[0] for k, v in query.items()}
    if q.get("hub.mode") == "subscribe" and _eq(q.get("hub.verify_token", ""), _env("WA_VERIFY_TOKEN")):
        return _reply(h, 200, q.get("hub.challenge", "").encode())
    _reply(h, 403)


def receive(h):
    """POST: mensajes entrantes. Responde 200 al instante (Meta reintenta si tarda) y trabaja en hilos."""
    if not enabled():
        return _reply(h, 404)
    try:
        size = int(h.headers.get("Content-Length", 0))
    except ValueError:
        return _reply(h, 400)
    if size > 1_000_000:
        return _reply(h, 413)
    raw = h.rfile.read(size)
    expected = "sha256=" + hmac.new(_env("WA_APP_SECRET").encode(), raw, hashlib.sha256).hexdigest()
    if not _eq(expected, h.headers.get("X-Hub-Signature-256", "")):
        return _reply(h, 403)
    _reply(h, 200)
    try:
        data = json.loads(raw)
    except ValueError:
        return
    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            for msg in change.get("value", {}).get("messages", []):
                threading.Thread(target=_handle, args=(msg,), daemon=True).start()


def _handle(msg):
    sender = msg.get("from", "")
    if sender != "".join(c for c in _env("WA_ALLOWED_NUMBER") if c.isdigit()):
        return
    kind = msg.get("type")
    try:
        if kind in ("image", "video"):  # los GIF de WhatsApp llegan como video
            webp = stickers.make(_download(msg[kind]["id"]), kind)
            _post(sender, {"type": "sticker", "sticker": {"id": _upload(webp)}})
        else:
            _post(sender, {"type": "text", "text": {"body": "Mándame una imagen, video corto o GIF y te devuelvo el sticker."}})
    except Exception:
        log.exception("error procesando mensaje de WhatsApp")
        try:
            _post(sender, {"type": "text", "text": {"body": "No pude crear el sticker. Prueba con un video más corto o una imagen más liviana."}})
        except Exception:
            log.exception("error avisando del fallo")


def _auth():
    return {"Authorization": "Bearer " + _env("WA_TOKEN")}


def _download(media_id):
    meta = httpx.get(f"{GRAPH}/{media_id}", headers=_auth(), timeout=30)
    meta.raise_for_status()
    media = httpx.get(meta.json()["url"], headers=_auth(), timeout=60, follow_redirects=True)
    media.raise_for_status()
    return media.content


def _upload(webp):
    r = httpx.post(
        f"{GRAPH}/{_env('WA_PHONE_ID')}/media", headers=_auth(),
        data={"messaging_product": "whatsapp", "type": "image/webp"},
        files={"file": ("sticker.webp", webp, "image/webp")}, timeout=60,
    )
    r.raise_for_status()
    return r.json()["id"]


def _post(to, payload):
    r = httpx.post(
        f"{GRAPH}/{_env('WA_PHONE_ID')}/messages", headers=_auth(),
        json={"messaging_product": "whatsapp", "to": to, **payload}, timeout=30,
    )
    r.raise_for_status()
