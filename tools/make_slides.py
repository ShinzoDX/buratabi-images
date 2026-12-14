"""ぶらたびゴリラ「〇選」カルーセル画像を作る道具。

使い方:
  python3 tools/make_slides.py spec.json

spec.json の例:
{
  "out_dir": "posts/2026-12-15-yamanashi",
  "target": "カップル向け",
  "area": "山梨",
  "title": "デート3選",
  "sub": "富士山が見える絶景スポット",
  "cover_photo": "https://images.pexels.com/photos/31710067/pexels-photo-31710067.jpeg",
  "spots": [
    {"name": "新倉山浅間公園", "lines": ["五重塔と富士山を一枚に", "下吉田駅から徒歩約10分"],
     "photo": "https://images.pexels.com/photos/31710067/pexels-photo-31710067.jpeg"}
  ]
}
出力: out_dir/01-cover.jpg, 02-spot1.jpg, 03-spot2.jpg ...(1080x1350, 4:5)
"""
import io
import json
import os
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H = 1080, 1350
BLACK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
YELLOW = (255, 210, 63)
CREAM = (255, 248, 230)
INK = (31, 42, 34)
EDGE = (20, 30, 25)


def font(path, size):
    return ImageFont.truetype(path, size, index=0)  # index 0 = 日本語(JP)


def fit(d, text, path, size, max_w, min_size=28):
    while size > min_size:
        f = font(path, size)
        if d.textlength(text, font=f) <= max_w:
            return f
        size -= 4
    return font(path, min_size)


def load_photo(src):
    if src.startswith("http"):
        if "pexels.com" in src and "?" not in src:
            src += "?auto=compress&cs=tinysrgb&w=1600"
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=60).read()
        im = Image.open(io.BytesIO(data))
    else:
        im = Image.open(src)
    return ImageOps.fit(im.convert("RGB"), (W, H), Image.LANCZOS)


def shade(im, top, bottom):
    g = Image.new("L", (1, H))
    for y in range(H):
        a = 0
        if y < top:
            a = int(190 * (1 - y / top))
        elif y > H - bottom:
            a = int(200 * ((y - (H - bottom)) / bottom))
        g.putpixel((0, y), a)
    g = g.resize((W, H))
    return Image.composite(Image.new("RGB", (W, H), (10, 20, 15)), im, g)


def center(d, y, text, f, fill, stroke=0):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill,
           stroke_width=stroke, stroke_fill=EDGE)


def cover(spec, out):
    im = shade(load_photo(spec["cover_photo"]), 620, 360)
    d = ImageDraw.Draw(im)
    f = font(BOLD, 34)
    w = d.textlength(spec["target"], font=f)
    d.rounded_rectangle((60, 64, 60 + w + 44, 126), 31, fill=YELLOW)
    d.text((82, 72), spec["target"], font=f, fill=INK)
    center(d, 170, spec["area"], fit(d, spec["area"], BLACK, 150, W - 120), (255, 255, 255), 4)
    center(d, 340, spec["title"], fit(d, spec["title"], BLACK, 118, W - 120), YELLOW, 4)
    if spec.get("sub"):
        center(d, 500, spec["sub"], fit(d, spec["sub"], BOLD, 46, W - 120), CREAM, 2)
    center(d, 1250, "保存して旅の計画に使ってね  ぶらたびゴリラ", font(BOLD, 36), CREAM)
    im.save(out, quality=90)


def spot(s, num, out):
    im = shade(load_photo(s["photo"]), 300, 420)
    d = ImageDraw.Draw(im)
    d.ellipse((60, 60, 170, 170), fill=YELLOW)
    f = font(BLACK, 76)
    n = str(num)
    d.text((115 - d.textlength(n, font=f) / 2, 64), n, font=f, fill=INK)
    d.text((195, 72), s["name"], font=fit(d, s["name"], BLACK, 72, W - 255),
           fill=(255, 255, 255), stroke_width=3, stroke_fill=EDGE)
    lines = s.get("lines", [])[:3]
    y = H - 90 - 64 * len(lines)
    for line in lines:
        d.text((70, y), line, font=fit(d, line, BOLD, 42, W - 140), fill=CREAM)
        y += 64
    im.save(out, quality=90)


def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    os.makedirs(spec["out_dir"], exist_ok=True)
    files = [os.path.join(spec["out_dir"], "01-cover.jpg")]
    cover(spec, files[0])
    for i, s in enumerate(spec["spots"], 1):
        p = os.path.join(spec["out_dir"], f"{i + 1:02d}-spot{i}.jpg")
        spot(s, i, p)
        files.append(p)
    print("\n".join(files))


if __name__ == "__main__":
    main()
