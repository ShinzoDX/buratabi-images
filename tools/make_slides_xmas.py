"""クリスマス版の「3選」画像。使い方: python3 tools/make_slides_xmas.py spec.json
spec は make_slides.py と同じ。写真ごとに "note"(右下の注記)と "crop"([左,上,右,下] 0〜1)を追加できる。"""
import json, math, os, random, sys
from PIL import Image, ImageDraw, ImageOps
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_slides import W, H, BLACK, BOLD, font, fit, shade, center

RED, GREEN, GOLD, WHITE = (190, 24, 40), (14, 92, 56), (255, 209, 84), (255, 255, 255)

def load(src, crop=None):
    im = Image.open(src).convert('RGB')
    if crop:
        w, h = im.size
        im = im.crop((int(w * crop[0]), int(h * crop[1]), int(w * crop[2]), int(h * crop[3])))
    return ImageOps.fit(im, (W, H), Image.LANCZOS)

def star(d, x, y, r, fill):
    d.polygon([(x + (r if i % 2 == 0 else r * .45) * math.sin(i * math.pi / 5),
                y - (r if i % 2 == 0 else r * .45) * math.cos(i * math.pi / 5)) for i in range(10)], fill=fill)

def tree(d, x, base, s):
    d.rectangle((x - s * .12, base - s * .25, x + s * .12, base), fill=(110, 70, 40))
    for k, (yy, ww) in enumerate(((0.2, .75), (0.65, .6), (1.1, .45))):
        d.polygon([(x - s * ww, base - s * yy), (x + s * ww, base - s * yy), (x, base - s * (yy + .8))], fill=GREEN, outline=GOLD, width=2)
    for i, (dx, dy) in enumerate(((-.35, .4), (.3, .5), (-.1, .85), (.2, 1.05), (-.12, 1.35), (.05, .35))):
        d.ellipse((x + dx * s - 7, base - dy * s - 7, x + dx * s + 7, base - dy * s + 7), fill=(RED, GOLD, WHITE)[i % 3])
    star(d, x, base - s * 1.95, s * .2, GOLD)

def decorate(im, seed):
    big = Image.new('RGBA', (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    rnd = random.Random(seed)
    for _ in range(230):
        x, y, r = rnd.uniform(0, W * 2), rnd.uniform(0, H * 2), rnd.choice((3, 4, 5, 6, 9))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rnd.randint(90, 220)))
    d.rectangle((0, 0, W * 2 - 1, H * 2 - 1), outline=RED, width=40)
    d.rectangle((40, 40, W * 2 - 41, H * 2 - 41), outline=GOLD, width=10)
    pts = [(x, 62 + 46 * abs(math.sin(x / (W * 2) * math.pi * 5))) for x in range(40, W * 2 - 40, 8)]
    d.line(pts, fill=GREEN, width=12)
    for i, (x, y) in enumerate(pts[6::15]):
        c = (RED, GOLD, WHITE)[i % 3]
        d.ellipse((x - 17, y - 4, x + 17, y + 36), fill=c, outline=(120, 80, 20), width=3)
    small = big.resize((W, H), Image.LANCZOS)
    im.paste(small, (0, 0), small)

def ribbon(d, y, text, size=40):
    f = font(BLACK, size); w = d.textlength(text, font=f) + 80
    x0, x1 = (W - w) / 2, (W + w) / 2
    for sx, e in ((x0, -46), (x1, 46)):
        d.polygon([(sx, y + 8), (sx + e, y + 8), (sx + e * .55, y + size * .85), (sx + e, y + size * 1.7), (sx, y + size * 1.7)], fill=(130, 14, 28))
    d.rectangle((x0, y, x1, y + size * 1.6), fill=RED, outline=GOLD, width=4)
    d.text((x0 + 40, y + size * .12), text, font=f, fill=WHITE)

def note(d, text, y):
    if not text: return
    f = font(BOLD, 26); w = d.textlength(text, font=f)
    d.text((W - 60 - w, y), text, font=f, fill=(235, 235, 235), stroke_width=2, stroke_fill=(20, 20, 20))

def cover(spec, out):
    im = shade(load(spec['cover_photo'], spec.get('cover_crop')), 700, 420)
    decorate(im, 1); d = ImageDraw.Draw(im)
    ribbon(d, 150, spec['target'])
    center(d, 250, spec['area'], fit(d, spec['area'], BLACK, 160, W - 140), WHITE, 7)
    center(d, 450, spec['title'], fit(d, spec['title'], BLACK, 132, W - 140), GOLD, 7)
    center(d, 640, spec['sub'], fit(d, spec['sub'], BOLD, 48, W - 160), WHITE, 4)
    tree(d, 160, 1225, 135); tree(d, W - 160, 1225, 135)
    center(d, 1240, '保存してね  ぶらたびゴリラ', font(BOLD, 34), WHITE, 3)
    note(d, spec.get('cover_note'), 1190) if spec.get('cover_note') else None
    im.save(out, quality=92)

def spot(s, num, out):
    im = shade(load(s['photo'], s.get('crop')), 320, 520)
    decorate(im, num + 1); d = ImageDraw.Draw(im)
    d.ellipse((60, 130, 176, 246), fill=RED, outline=GOLD, width=6)
    f = font(BLACK, 72); n = str(num)
    d.text((118 - d.textlength(n, font=f) / 2, 136), n, font=f, fill=WHITE)
    d.text((200, 140), s['name'], font=fit(d, s['name'], BLACK, 74, W - 260), fill=WHITE, stroke_width=6, stroke_fill=(70, 8, 16))
    d.rounded_rectangle((55, 1060, W - 55, 1248), 26, fill=(14, 70, 45), outline=GOLD, width=5)
    y = 1082
    for i, line in enumerate(s['lines'][:2]):
        center(d, y, line, fit(d, line, BOLD, 46, W - 170), GOLD if i == 0 else WHITE)
        y += 76
    note(d, s.get('note'), 1268)
    im.save(out, quality=92)

if __name__ == '__main__':
    spec = json.load(open(sys.argv[1], encoding='utf-8'))
    o = spec['out_dir']; os.makedirs(o, exist_ok=True)
    cover(spec, f'{o}/01-cover.jpg')
    for i, s in enumerate(spec['spots'], 1):
        spot(s, i, f'{o}/{i + 1:02d}-spot{i}.jpg')
