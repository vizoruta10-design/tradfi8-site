"""Обкладинки статей для соцмереж (og:image 1200×630) — беклог п. 40.

Запуск (локально, без -I — Pillow у user site-packages; потрібен Pillow і шрифт Liberation Sans):
    python3 _build/og_covers.py            # наступні 5 статей без обкладинки
    python3 _build/og_covers.py slug1 slug2 # конкретні статті
PNG лягають у assets/og/<slug>.png; build_articles.py бере їх автоматично,
а для статей без файлу лишає загальний /og-image.png. По 5 статей за PR.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "assets", "og")
sys.path.insert(0, HERE)

W, H = 1200, 630
BG = (251, 251, 253)
INK = (29, 29, 31)
GREY = (110, 110, 115)
BLUE = (0, 102, 204)
GRAD = [(48, 209, 88), (10, 132, 255), (94, 92, 230)]
FONT_DIRS = [os.path.expanduser("~/.fonts"), os.path.expanduser("~/.local/share/fonts"),
             "/usr/share/fonts/truetype/liberation", "/usr/share/fonts/truetype/liberation2"]


def font(name, size):
    for d in FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise SystemExit(f"Немає шрифту {name} (Liberation Sans)")


def lerp(c1, c2, t):
    return tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))


def grad_color(t):
    if t < 0.5:
        return lerp(GRAD[0], GRAD[1], t * 2)
    return lerp(GRAD[1], GRAD[2], (t - 0.5) * 2)


def wrap(draw, text, f, width):
    lines, cur = [], ""
    for word in text.split():
        test = (cur + " " + word).strip()
        if draw.textlength(test, font=f) <= width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_title(draw, title, width, height, max_lines=4):
    for size in (72, 66, 60, 54, 48, 44):
        f = font("LiberationSans-Bold.ttf", size)
        lines = wrap(draw, title, f, width)
        if len(lines) <= max_lines and len(lines) * int(size * 1.18) <= height:
            return f, lines, size
    return f, lines[:max_lines], size


def cover(a):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # градієнтна смуга зліва — фірмові кольори з /og-image.png
    for y in range(H):
        d.line([(0, y), (15, y)], fill=grad_color(y / (H - 1)))
    x = 80
    d.text((x, 56), "TradFi8", font=font("LiberationSans-Regular.ttf", 38), fill=INK)
    tag = a["tag"].upper()
    tf = font("LiberationSans-Bold.ttf", 24)
    tw = d.textlength(tag, font=tf)
    d.rounded_rectangle([x, 124, x + tw + 36, 168], radius=22, fill=(232, 242, 255))
    d.text((x + 18, 133), tag, font=tf, fill=BLUE)
    title = a.get("og_title") or a["title"]
    top = 200
    f, lines, size = fit_title(d, title, W - x - 90, H - 130 - top)
    y = top
    for ln in lines:
        d.text((x, y), ln, font=f, fill=INK)
        y += int(size * 1.18)
    d.text((x, H - 96), "Простими словами · не є фінансовою порадою",
           font=font("LiberationSans-Regular.ttf", 26), fill=GREY)
    url = "tradfi8.com.ua"
    uf = font("LiberationSans-Bold.ttf", 28)
    d.text((W - 80 - d.textlength(url, font=uf), H - 98), url, font=uf, fill=BLUE)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, a["slug"] + ".png")
    img.save(path, optimize=True)
    return path


def main(argv):
    import build_articles as b
    by_slug = {a["slug"]: a for a in b.ARTICLES}
    if argv:
        todo = [by_slug[s] for s in argv]
    else:
        todo = [a for a in b.ARTICLES if not os.path.exists(os.path.join(OUT, a["slug"] + ".png"))][:5]
    for a in todo:
        print(cover(a))


if __name__ == "__main__":
    main(sys.argv[1:])
