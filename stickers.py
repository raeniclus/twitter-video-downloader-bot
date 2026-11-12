"""Convierte imágenes y videos/GIF a stickers WebP para WhatsApp (lienzo 512x512 transparente)."""
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageOps

SIZE = 512
MAX_STATIC = 100 * 1024    # límite de WhatsApp para stickers estáticos
MAX_ANIMATED = 500 * 1024  # límite de WhatsApp para stickers animados

# (calidad WebP, fps, segundos máximos): se prueba de mejor a peor hasta que quepa en el límite
ATTEMPTS = [(60, 15, 8), (45, 12, 8), (35, 10, 6), (25, 8, 5), (15, 8, 4)]


def image_to_sticker(data: bytes) -> bytes:
    img = ImageOps.exif_transpose(Image.open(BytesIO(data))).convert("RGBA")
    img = ImageOps.contain(img, (SIZE, SIZE))  # conserva la proporción: el lado largo mide 512
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    canvas.paste(img, ((SIZE - img.width) // 2, (SIZE - img.height) // 2))
    for quality in (90, 75, 60, 45, 30):
        buf = BytesIO()
        canvas.save(buf, "WEBP", quality=quality)
        if buf.tell() <= MAX_STATIC:
            return buf.getvalue()
    raise ValueError("la imagen no baja de 100 KB")


def video_to_sticker(data: bytes) -> bytes:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp, "in"), Path(tmp, "out.webp")
        src.write_bytes(data)
        for quality, fps, seconds in ATTEMPTS:
            vf = (
                f"fps={fps},scale={SIZE}:{SIZE}:force_original_aspect_ratio=decrease,"
                f"format=rgba,pad={SIZE}:{SIZE}:(ow-iw)/2:(oh-ih)/2:color=black@0"
            )
            subprocess.run(
                [ffmpeg, "-y", "-v", "error", "-t", str(seconds), "-i", str(src), "-vf", vf,
                 "-an", "-c:v", "libwebp", "-loop", "0", "-q:v", str(quality), str(out)],
                check=True, timeout=180,
            )
            if out.stat().st_size <= MAX_ANIMATED:
                return out.read_bytes()
    raise ValueError("el video no baja de 500 KB")


def make(data: bytes, kind: str) -> bytes:
    return image_to_sticker(data) if kind == "image" else video_to_sticker(data)
