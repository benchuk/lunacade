#!/usr/bin/env python3
"""Generate vibrant PNG textures for LUNACADE top 3.5" game screen, bottom 3.2" OS launcher screen, and lid logo."""
import os, math
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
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
# 1. TOP SCREEN (3.5" 480x320 -> rendered at 960x640 for crisp pixels):
#    Vibrant retro cyber-moon platformer "STARLIGHT RUN"
# =============================================================================
def make_top_game():
    W, H = 960, 640
    img = Image.new("RGB", (W, H), (11, 16, 38))
    d = ImageDraw.Draw(img)

    # Night sky gradient
    for y in range(H):
        t = y / H
        r = int(10 + 38 * (t ** 1.4))
        g = int(14 + 22 * (t ** 1.6))
        b = int(42 + 65 * (t ** 0.9))
        d.line([(0, y), (W, y)], fill=(r, g, b))

    # Distant stars (crisp pixel squares)
    import random
    rng = random.Random(42)
    for _ in range(95):
        sx = rng.randrange(0, W, 4)
        sy = rng.randrange(48, int(H * 0.62), 4)
        sz = rng.choice([4, 4, 8])
        col = rng.choice([(255, 255, 255), (61, 245, 255), (255, 228, 92), (180, 140, 255)])
        d.rectangle([sx, sy, sx + sz - 1, sy + sz - 1], fill=col)

    # Glowing retro crescent moon in sky
    mx, my, mr = 760, 165, 76
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(61, 245, 255))
    d.ellipse([mx - mr + 28, my - mr - 14, mx + mr + 28, my + mr - 14], fill=(22, 24, 68))

    # Synthwave distant mountains (parallax layers)
    def poly_layer(pts, color):
        d.polygon(pts, fill=color)

    poly_layer([(0, 440), (110, 310), (230, 410), (380, 270), (540, 390), (690, 295), (840, 385), (960, 320), (960, 640), (0, 640)], (28, 22, 68))
    poly_layer([(0, 470), (150, 375), (300, 445), (460, 355), (620, 435), (790, 360), (960, 430), (960, 640), (0, 640)], (45, 26, 92))

    # Pixel-art ground & floating platforms
    def draw_platform(x0, y0, x1, y1, accent=(61, 245, 255)):
        d.rectangle([x0, y0, x1, y1], fill=(26, 20, 56))
        d.rectangle([x0, y0, x1, y0 + 10], fill=accent)
        # Brick grid
        for bx in range(x0, x1, 32):
            d.line([(bx, y0 + 10), (bx, y1)], fill=(44, 34, 88), width=2)
        for by in range(y0 + 26, y1, 24):
            d.line([(x0, by), (x1, by)], fill=(44, 34, 88), width=2)

    draw_platform(0, 536, 960, 640, (61, 245, 255))
    draw_platform(140, 416, 332, 448, (236, 72, 153))
    draw_platform(420, 332, 628, 364, (139, 92, 246))
    draw_platform(690, 404, 870, 436, (61, 245, 255))

    # Collectible glowing crystals / coins
    for cx, cy in [(190, 372), (245, 372), (300, 372), (480, 286), (540, 286), (760, 356), (820, 356)]:
        pts = [(cx, cy - 16), (cx + 12, cy), (cx, cy + 16), (cx - 12, cy)]
        d.polygon(pts, fill=(255, 228, 92), outline=(255, 255, 255))

    # Hero character sprite (cute neon astro-fox/knight jumping on middle platform)
    hx, hy = 468, 260
    # Cape
    d.polygon([(hx - 14, hy + 18), (hx - 44, hy + 38), (hx - 24, hy + 52), (hx, hy + 34)], fill=(236, 72, 153))
    # Body
    d.rectangle([hx - 16, hy + 16, hx + 16, hy + 52], fill=(61, 245, 255))
    d.rectangle([hx - 12, hy + 24, hx + 12, hy + 44], fill=(20, 32, 72))
    # Head / helmet
    d.rectangle([hx - 18, hy - 14, hx + 18, hy + 18], fill=(245, 248, 255))
    d.rectangle([hx - 10, hy - 6, hx + 14, hy + 10], fill=(15, 23, 54))
    # Visor eyes
    d.rectangle([hx - 4, hy - 2, hx + 2, hy + 6], fill=(61, 245, 255))
    d.rectangle([hx + 6, hy - 2, hx + 12, hy + 6], fill=(61, 245, 255))
    # Legs
    d.rectangle([hx - 14, hy + 52, hx - 4, hy + 70], fill=(139, 92, 246))
    d.rectangle([hx + 4, hy + 52, hx + 14, hy + 66], fill=(139, 92, 246))

    # Enemy bot on right platform
    ex, ey = 795, 360
    d.rectangle([ex - 18, ey, ex + 18, ey + 34], fill=(236, 72, 153))
    d.rectangle([ex - 12, ey + 8, ex + 12, ey + 18], fill=(18, 12, 34))
    d.rectangle([ex - 8, ey + 10, ex - 2, ey + 16], fill=(255, 228, 92))
    d.rectangle([ex + 2, ey + 10, ex + 8, ey + 16], fill=(255, 228, 92))
    d.rectangle([ex - 14, ey + 34, ex - 6, ey + 44], fill=(180, 40, 110))
    d.rectangle([ex + 6, ey + 34, ex + 14, ey + 44], fill=(180, 40, 110))

    # Top HUD bar
    d.rectangle([0, 0, W, 54], fill=(9, 12, 28))
    d.line([(0, 54), (W, 54)], fill=(61, 245, 255), width=3)
    f_hud = get_mono(24)
    d.text((24, 14), "SCORE 014,850", fill=(61, 245, 255), font=f_hud)
    d.text((355, 14), "WORLD 2-3", fill=(255, 228, 92), font=f_hud)
    # Hearts
    for i in range(3):
        hx0 = 640 + i * 36
        d.ellipse([hx0, 14, hx0 + 14, 28], fill=(236, 72, 153))
        d.ellipse([hx0 + 10, 14, hx0 + 24, 28], fill=(236, 72, 153))
        d.polygon([(hx0, 22), (hx0 + 24, 22), (hx0 + 12, 38)], fill=(236, 72, 153))
    d.text((780, 14), "60 FPS", fill=(160, 245, 190), font=f_hud)

    img.save(os.path.join(OUT, "screen_top_game.png"))

# =============================================================================
# 2. BOTTOM SCREEN (3.2" 320x240 -> rendered at 640x480):
#    LUNACADE OS Launcher & Companion Controls
# =============================================================================
def make_bottom_os():
    W, H = 640, 480
    img = Image.new("RGB", (W, H), (11, 16, 38))
    d = ImageDraw.Draw(img)

    # Top status bar
    d.rectangle([0, 0, W, 48], fill=(16, 22, 52))
    d.line([(0, 48), (W, 48)], fill=(58, 76, 130), width=2)
    f_title = get_font(22, bold=True)
    f_sm = get_font(16, bold=True)
    f_xs = get_font(14, bold=False)

    # Mini crescent moon icon
    d.ellipse([18, 10, 44, 36], fill=(61, 245, 255))
    d.ellipse([27, 8, 50, 32], fill=(16, 22, 52))
    d.text((54, 12), "LUNACADE OS", fill=(240, 246, 255), font=f_title)
    d.text((430, 15), "WiFi", fill=(61, 245, 255), font=f_sm)
    # Battery icon
    d.rectangle([500, 14, 548, 34], outline=(61, 245, 255), width=2)
    d.rectangle([548, 19, 553, 29], fill=(61, 245, 255))
    d.rectangle([504, 18, 538, 30], fill=(52, 211, 153))
    d.text((562, 15), "88%", fill=(220, 232, 255), font=f_sm)

    # Game Cards Grid (2x2)
    cards = [
        ("STARLIGHT RUN", "Playing Now", (61, 245, 255), True),
        ("NEON DRIFT", "Racing • Lua", (236, 72, 153), False),
        ("PIXEL DUNGEON", "RPG • 14 Ach.", (139, 92, 246), False),
        ("AI GAME MAKER", "Create New +", (52, 211, 153), False),
    ]
    cw, ch = 286, 136
    for i, (title, sub, accent, active) in enumerate(cards):
        col = i % 2
        row = i // 2
        x0 = 24 + col * (cw + 20)
        y0 = 68 + row * (ch + 18)
        bg = (24, 34, 76) if active else (18, 25, 56)
        d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=16, fill=bg, outline=accent if active else (46, 60, 108), width=3 if active else 2)
        # Color accent pill
        d.rounded_rectangle([x0 + 14, y0 + 16, x0 + 54, y0 + 56], radius=10, fill=accent)
        d.text((x0 + 68, y0 + 18), title, fill=(245, 248, 255), font=f_sm)
        d.text((x0 + 68, y0 + 42), sub, fill=accent if active else (160, 178, 220), font=f_xs)
        # Progress bar
        d.rounded_rectangle([x0 + 14, y0 + 96, x0 + cw - 14, y0 + 114], radius=6, fill=(11, 16, 38))
        fill_w = int((cw - 28) * (0.78 if active else (0.45 + 0.15 * i)))
        d.rounded_rectangle([x0 + 14, y0 + 96, x0 + 14 + fill_w, y0 + 114], radius=6, fill=accent)

    # Bottom navigation dock (Touch buttons)
    d.rectangle([0, 396, W, H], fill=(15, 20, 48))
    d.line([(0, 396), (W, 396)], fill=(58, 76, 130), width=2)
    tabs = [("GAMES", (61, 245, 255)), ("STORE", (139, 92, 246)), ("TROPHIES", (255, 228, 92)), ("SETTINGS", (236, 72, 153))]
    tw = W // 4
    for i, (label, col) in enumerate(tabs):
        tx = i * tw
        if i == 0:
            d.rounded_rectangle([tx + 12, 408, tx + tw - 12, 466], radius=12, fill=(28, 42, 92), outline=col, width=2)
        d.text((tx + 36, 428), label, fill=col if i == 0 else (170, 185, 225), font=f_sm)

    img.save(os.path.join(OUT, "screen_bottom_os.png"))

# =============================================================================
# 3. OUTER LID LOGO TEXTURE (high-res crisp LUNACADE crescent + wordmark on dark navy)
# =============================================================================
def make_lid_decal():
    W, H = 1200, 750
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Subtle geometric tech grid lines
    pass

    # Crescent moon emblem centered upper-mid
    cx, cy, r = W // 2, 280, 128
    # Gradient crescent via pixel loop inside bounding box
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

    img.save(os.path.join(OUT, "lid_logo_decal.png"))

make_top_game()
make_bottom_os()
make_lid_decal()
print("Generated all 3 textures successfully!")
