import io
import os
import sys
from datetime import datetime, timezone

from PIL import Image

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from certificate import HEIGHT, WIDTH, render_certificate  # noqa: E402


def test_render_certificate_returns_valid_png():
    data = render_certificate(
        excuse_id="abcdef1234567890",
        text="Un pigeon a volé ma carte étudiante.",
        situation="Retard en cours",
        level="Totalement absurde",
        issued_at=datetime(2026, 12, 5, tzinfo=timezone.utc),
    )
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    img = Image.open(io.BytesIO(data))
    assert img.size == (WIDTH, HEIGHT)


def test_render_certificate_handles_long_text():
    long_text = "Une excuse très longue " * 40
    data = render_certificate("id", long_text, "Rendu oublié", "Douteux")
    assert len(data) > 1000
