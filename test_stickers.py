"""Autocomprobación: `python test_stickers.py` (necesita Pillow e imageio-ffmpeg)."""
import hashlib
import hmac
import os
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path

import imageio_ffmpeg
from PIL import Image

import stickers
import whatsapp


def test_image_keeps_aspect():
    src = BytesIO()
    Image.new("RGB", (800, 400), "red").save(src, "PNG")
    out = stickers.make(src.getvalue(), "image")
    img = Image.open(BytesIO(out))
    assert img.size == (512, 512) and img.format == "WEBP"
    assert len(out) <= stickers.MAX_STATIC
    assert img.convert("RGBA").getchannel("A").getbbox() == (0, 128, 512, 384)  # 2:1 -> 512x256 centrado


def test_video_is_animated_and_small():
    with tempfile.TemporaryDirectory() as tmp:
        mp4 = Path(tmp, "in.mp4")
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-f", "lavfi", "-i",
                        "testsrc=d=3:s=640x360:r=25", "-pix_fmt", "yuv420p", str(mp4)], check=True)
        out = stickers.make(mp4.read_bytes(), "video")
    img = Image.open(BytesIO(out))
    assert img.size == (512, 512) and getattr(img, "n_frames", 1) > 1
    assert len(out) <= stickers.MAX_ANIMATED


class FakeHandler:
    def __init__(self, body=b"", sig=""):
        self.headers = {"Content-Length": str(len(body)), "X-Hub-Signature-256": sig}
        self.rfile, self.wfile, self.code = BytesIO(body), BytesIO(), None

    def send_response(self, code):
        self.code = code

    def send_header(self, *args):
        pass

    def end_headers(self):
        pass


def test_webhook_checks_token_and_signature():
    os.environ.update(WA_TOKEN="t", WA_PHONE_ID="1", WA_VERIFY_TOKEN="v", WA_APP_SECRET="s", WA_ALLOWED_NUMBER="51999")
    good = FakeHandler()
    whatsapp.verify(good, {"hub.mode": ["subscribe"], "hub.verify_token": ["v"], "hub.challenge": ["abc"]})
    assert good.code == 200 and good.wfile.getvalue() == b"abc"
    bad = FakeHandler()
    whatsapp.verify(bad, {"hub.mode": ["subscribe"], "hub.verify_token": ["nope"], "hub.challenge": ["abc"]})
    assert bad.code == 403

    body = b'{"entry": []}'
    sig = "sha256=" + hmac.new(b"s", body, hashlib.sha256).hexdigest()
    ok = FakeHandler(body, sig)
    whatsapp.receive(ok)
    assert ok.code == 200
    forged = FakeHandler(body, "sha256=00")
    whatsapp.receive(forged)
    assert forged.code == 403


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
