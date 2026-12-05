"""Génération de l'image « certificat officiel d'excuse » (PNG) avec Pillow."""

from __future__ import annotations

import io
import textwrap
from datetime import datetime, timezone

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1200, 850
PAPER = (250, 246, 236)
INK = (35, 38, 48)
RED = (179, 38, 30)

FONT_PATHS = {
    False: "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    True: "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
}


def _font(size: int, bold: bool = False):
    try:
        return ImageFont.truetype(FONT_PATHS[bold], size)
    except OSError:
        return ImageFont.load_default(size=size)


def _centered(draw: ImageDraw.ImageDraw, y: int, text: str, font, fill=INK) -> None:
    width = draw.textlength(text, font=font)
    draw.text(((WIDTH - width) / 2, y), text, font=font, fill=fill)


def render_certificate(excuse_id: str, text: str, situation: str, level: str,
                       issued_at: datetime | None = None) -> bytes:
    """Retourne les octets PNG du certificat."""
    issued_at = issued_at or datetime.now(timezone.utc)
    img = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(img)

    # Cadre double
    draw.rectangle([25, 25, WIDTH - 25, HEIGHT - 25], outline=INK, width=4)
    draw.rectangle([40, 40, WIDTH - 40, HEIGHT - 40], outline=INK, width=1)

    _centered(draw, 80, "RÉPUBLIQUE DES EXCUSES", _font(22, bold=True), RED)
    _centered(draw, 120, "Certificat officiel d'excuse", _font(52, bold=True))
    dossier = f"Dossier n° EXC-{issued_at:%Y}-{excuse_id[:8].upper()}"
    _centered(draw, 195, dossier, _font(22))

    _centered(draw, 260, "Le Bureau des Excuses certifie que le motif suivant", _font(24))
    _centered(draw, 292, f"a été dûment enregistré ({situation} — niveau : {level}) :", _font(24))

    body_font = _font(28)
    y = 360
    for line in textwrap.wrap(f"« {text} »", width=62)[:8]:
        _centered(draw, y, line, body_font)
        y += 40

    draw.text((90, HEIGHT - 150), f"Fait le {issued_at:%d/%m/%Y}", font=_font(22), fill=INK)
    draw.text((90, HEIGHT - 115), "Le Directeur des Excuses", font=_font(22, bold=True), fill=INK)

    # Tampon
    cx, cy, r = WIDTH - 210, HEIGHT - 170, 95
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=RED, width=6)
    draw.ellipse([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], outline=RED, width=2)
    stamp = _font(26, bold=True)
    for i, word in enumerate(("CERTIFIÉ", "EXCUSÉ")):
        width = draw.textlength(word, font=stamp)
        draw.text((cx - width / 2, cy - 30 + i * 34), word, font=stamp, fill=RED)

    buffer = io.BytesIO()
    img.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()
