#!/usr/bin/env python3
"""Generate crisp PNG textures for LUNACADE top 3.5" game screen, bottom 3.2" OS launcher screen, and lid logo.
Uses current clean 3-game LunaOS HD simulator captures.
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(BASE_DIR)
SHOTS_DIR = os.path.join(REPO_DIR, "os", "screenshots")
OUT = os.path.join(BASE_DIR, "textures")
os.makedirs(OUT, exist_ok=True)


def get_font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf" if bold else "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def get_mono(size):
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# =============================================================================
# 1. TOP SCREEN (3.5" 480x320 -> upscaled 2x NEAREST to 960x640 for crisp pixels)
#    Clean HD capture of Luna Obby (os/screenshots/15_luna_obby_hd.png)
# =============================================================================
def make_top_game():
    src = os.path.join(SHOTS_DIR, "15_luna_obby_hd.png")
    im = Image.open(src).convert("RGB")
    # Exact 480x320 top display region inside the 960x820 simulator capture
    crop = im.crop((240, 58, 720, 378))
    assert crop.size == (480, 320), f"Unexpected top crop size: {crop.size}"
    up = crop.resize((960, 640), Image.Resampling.NEAREST)
    out_path = os.path.join(OUT, "screen_top_game.png")
    up.save(out_path)
    print(f"Saved {out_path} ({up.size[0]}x{up.size[1]}) from 15_luna_obby_hd.png")


# =============================================================================
# 2. BOTTOM SCREEN (3.2" 320x240 -> upscaled 2x NEAREST to 640x480)
#    Clean 3-game LunaOS Home Screen (os/screenshots/13_home_screen_3games.png)
# =============================================================================
def make_bottom_os():
    src = os.path.join(SHOTS_DIR, "13_home_screen_3games.png")
    im = Image.open(src).convert("RGB")
    # Exact 320x240 bottom display region inside the 960x820 simulator capture
    crop = im.crop((320, 468, 640, 708))
    assert crop.size == (320, 240), f"Unexpected bottom crop size: {crop.size}"
    up = crop.resize((640, 480), Image.Resampling.NEAREST)
    out_path = os.path.join(OUT, "screen_bottom_os.png")
    up.save(out_path)
    print(f"Saved {out_path} ({up.size[0]}x{up.size[1]}) from 13_home_screen_3games.png")


# =============================================================================
# 3. OUTER LID LOGO TEXTURE (high-res crisp LUNACADE crescent + wordmark)
# =============================================================================
def make_lid_decal():
    W, H = 1200, 750
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Crescent moon emblem centered upper-mid
    cx, cy, r = W // 2, 280, 128
    for y in range(cy - r - 4, cy + r + 4):
        for x in range(cx - r - 4, cx + r + 4):
            d1 = math.hypot(x - cx, y - cy)
            d2 = math.hypot(x - (cx + 46), y - (cy - 22))
            if d1 <= r and d2 >= r * 0.86:
                t = max(0.0, min(1.0, (x - (cx - r)) / (2 * r) * 0.6 + (y - (cy - r)) / (2 * r) * 0.4))
                if t < 0.5:
                    u = t * 2
                    cr = int(61 + (139 - 61) * u)
                    cg = int(245 + (92 - 245) * u)
                    cb = int(255 + (246 - 255) * u)
                else:
                    u = (t - 0.5) * 2
                    cr = int(139 + (236 - 139) * u)
                    cg = int(92 + (72 - 92) * u)
                    cb = int(246 + (153 - 246) * u)
                img.putpixel((x, y), (cr, cg, cb, 255))

    # Pixel stars around crescent
    for sx, sy, sz, col in [
        (cx + 88, cy - 88, 14, (255, 228, 92, 255)),
        (cx + 124, cy - 42, 10, (61, 245, 255, 255)),
        (cx + 66, cy - 122, 8, (236, 72, 153, 255)),
        (cx + 108, cy + 16, 8, (139, 92, 246, 255)),
    ]:
        d.rectangle([sx, sy, sx + sz, sy + sz], fill=col)

    # Wordmark LUNACADE
    f_big = get_font(88, bold=True)
    text = "LUNACADE"
    bbox = d.textbbox((0, 0), text, font=f_big)
    tw = bbox[2] - bbox[0]
    d.text(((W - tw) // 2, 456), text, fill=(235, 244, 255, 255), font=f_big)

    # Subtitle bar
    d.rounded_rectangle([W // 2 - 190, 568, W // 2 + 190, 576], radius=4, fill=(61, 245, 255, 255))
    f_sub = get_mono(24)
    sub = "OPEN SOURCE DUAL-SCREEN HANDHELD"
    sb = d.textbbox((0, 0), sub, font=f_sub)
    d.text(((W - (sb[2] - sb[0])) // 2, 594), sub, fill=(140, 165, 215, 255), font=f_sub)

    out_path = os.path.join(OUT, "lid_logo_decal.png")
    img.save(out_path)
    print(f"Saved {out_path} ({W}x{H})")


if __name__ == "__main__":
    make_top_game()
    make_bottom_os()
    make_lid_decal()
    print("Generated all 3 textures successfully!")
