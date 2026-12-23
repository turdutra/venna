"""Build the app icons from assets/venna-logo.png and write them into icons.blood as base64.

Run: python tools/make_icons.py   (needs Pillow). Regenerate after changing the logo.
"""
import base64, io
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
LOGO = Image.open(ROOT / "assets" / "venna-logo.png").convert("RGBA")
BG = (20, 22, 27, 255)  # matches the dark theme background

WHITE = (255, 255, 255, 255)

def framed(size, scale=1.1, rounded=True, square_bg=True, bg=None):
    """The logo full-bleed on a dark (rounded) square: larger than the square, the trunk running
    off the bottom edge and the branches off the top and sides (the veins always leave the frame)."""
    s = size * 4
    img = Image.new("RGBA", (s, s), (bg or BG) if square_bg else (0, 0, 0, 0))
    inner = int(s * scale)
    logo = LOGO.resize((inner, inner), Image.LANCZOS)
    # Centered horizontally, bottom-aligned so the trunk leaves through the bottom edge.
    img.alpha_composite(logo, ((s - inner) // 2, s - inner), (0, 0))
    if rounded:
        mask = Image.new("L", (s, s), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=s // 5, fill=255)
        img.putalpha(Image.composite(img.getchannel("A"), Image.new("L", (s, s), 0), mask))
    return img.resize((size, size), Image.LANCZOS)

def monochrome(size, scale=1.1):
    """White silhouette on transparent, for Android themed icons (purpose "monochrome")."""
    img = framed(size, scale, rounded=False, square_bg=False)
    white = Image.new("RGBA", img.size, WHITE)
    white.putalpha(img.getchannel("A"))
    return white

def png(img):
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return base64.b64encode(b.getvalue()).decode()

icons = {
    "ICON_192": framed(192),
    "ICON_512": framed(512),
    "ICON_MASKABLE_512": framed(512, rounded=False, bg=WHITE),  # Android: white, cropped to its own shape
    "ICON_MONOCHROME_512": monochrome(512),                  # Android 13+ themed icons
    "ICON_APPLE_180": framed(180, rounded=False),           # iOS rounds the corners itself
    "ICON_FAVICON_32": framed(32, scale=1.2),               # bigger trunk so it reads at 32 px
    "ICON_LOGO_128": framed(128, scale=1.0, rounded=False, square_bg=False),  # transparent header logo
}
out = ["/// App icons as base64 PNG, made from assets/venna-logo.png by tools/make_icons.py: do not edit.", "namespace venna", ""]
for name, img in icons.items():
    out.append(f'pub const {name}: str = "{png(img)}"')
    out.append("")
(ROOT / "icons.blood").write_text("\n".join(out))
print("wrote icons.blood", {k: v.size for k, v in icons.items()})
