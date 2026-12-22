from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def _blend(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def _load_brand_logo(max_size: int) -> Image.Image | None:
    logo_path = Path(settings.BASE_DIR) / "static" / "images" / "basij-logo.webp"
    if not logo_path.exists():
        return None
    with Image.open(logo_path) as raw:
        logo = raw.convert("RGBA")
        logo.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        return logo.copy()


def build_demo_image(
    filename: str,
    accent_hex: str = "#3B3B85",
    secondary_hex: str = "#236535",
    width: int = 960,
    height: int = 540,
    include_logo: bool = True,
) -> ContentFile:
    """
    Create a compact (< 100 KB) dark-obsidian geometric JPEG using Pillow and
    optionally composite the local project emblem from static/images/basij-logo.webp.
    No external network requests are performed.
    """
    base = _hex_to_rgb("#070911")
    accent = _hex_to_rgb(accent_hex)
    secondary = _hex_to_rgb(secondary_hex)

    img = Image.new("RGB", (width, height), base)
    draw = ImageDraw.Draw(img, "RGBA")

    # Subtle diagonal ambient gradient stripes
    steps = 36
    for i in range(steps):
        t = i / max(1, steps - 1)
        mix = _blend(accent, secondary, t)
        alpha = int(18 + 26 * (1 - abs(t - 0.5) * 1.6))
        x0 = int(-height + (width + height) * t)
        stripe_w = max(24, width // steps + 18)
        draw.polygon(
            [
                (x0, 0),
                (x0 + stripe_w, 0),
                (x0 + stripe_w + height // 2, height),
                (x0 + height // 2, height),
            ],
            fill=(*mix, max(6, alpha)),
        )

    # Architectural concentric rings echoing the project's visual theme
    cx, cy = width // 2, height // 2
    for radius, alpha in (
        (int(min(width, height) * 0.42), 55),
        (int(min(width, height) * 0.34), 75),
        (int(min(width, height) * 0.25), 95),
    ):
        draw.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius),
            outline=(*accent, alpha),
            width=2,
        )

    # Inner frame hairline
    pad = 22
    draw.rounded_rectangle(
        (pad, pad, width - pad, height - pad),
        radius=20,
        outline=(255, 255, 255, 36),
        width=2,
    )

    if include_logo:
        badge_r = int(min(width, height) * 0.16)
        draw.ellipse(
            (cx - badge_r - 12, cy - badge_r - 12, cx + badge_r + 12, cy + badge_r + 12),
            fill=(255, 255, 255, 24),
            outline=(255, 255, 255, 85),
            width=2,
        )
        draw.ellipse(
            (cx - badge_r, cy - badge_r, cx + badge_r, cy + badge_r),
            fill=(248, 250, 252, 242),
        )
        logo = _load_brand_logo(int(badge_r * 1.35))
        if logo is not None:
            lx = cx - logo.width // 2
            ly = cy - logo.height // 2
            img.paste(logo, (lx, ly), logo)
    else:
        # Subtle pointed arch motif for gallery cards
        arch_w = int(width * 0.28)
        arch_h = int(height * 0.62)
        draw.rounded_rectangle(
            (cx - arch_w // 2, cy - arch_h // 2, cx + arch_w // 2, cy + arch_h // 2),
            radius=arch_w // 2,
            outline=(*secondary, 120),
            width=3,
        )
        draw.ellipse(
            (cx - 18, cy - 18, cx + 18, cy + 18),
            fill=(*accent, 140),
        )

    # Ensure JPEG stays well below validate_image_size (100 KB)
    safe_name = filename if filename.lower().endswith((".jpg", ".jpeg", ".png")) else f"{filename}.jpg"
    for quality in (82, 70, 55):
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        payload = buf.getvalue()
        if len(payload) <= 90 * 1024:
            return ContentFile(payload, name=safe_name)

    return ContentFile(payload, name=safe_name)


def build_demo_attachment(filename: str, content: str) -> ContentFile:
    """Create a small UTF-8 text attachment for optional FileField testing."""
    return ContentFile(content.encode("utf-8"), name=filename)
