#!/usr/bin/env python3
"""【最初の画面テスト版】hook_raw.jpg(実写)を全画面に出す。元は make_reel.py
ぶらたびゴリラ リール動画づくり v2(約15秒・1080x1920)

使い方:
  python3 tools/make_reel.py posts/2026-12-18-kumamoto "熊本・阿蘇" "冬の熊本、どこ行く?"
  3つ目(つかみの一言)は省略可。省略すると「{エリア}、どこ行く?」になる。
入力: フォルダ内の 01-cover.jpg 02-spot1.jpg 03-spot2.jpg 04-spot3.jpg(1080x1350)
出力: 同じフォルダに reel.mp4(音つき)と reel_cover.jpg(表紙)

v2(2026-12-19):スキップ率89%の改善。
 ・最初の0.1秒で、つかみの一言を画面の真ん中に大きく出す
 ・表紙は1.6秒に短縮してすぐスポットへ
 ・スポットごとに「1/3」の番号と、上に進み具合のバーを出す
 ・写真のズームを強めて、止まって見えないようにする
必要: ffmpeg, Pillow, numpy, opencv(cv2)
"""
import os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(HERE, '..', 'assets', 'gorilla.jpg')
FB = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
FK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'
NAMES = ['01-cover', '02-spot1', '03-spot2', '04-spot3']
YEL = (255, 214, 0)
HOOK, SPOT, END, TR = 1.6, 3.6, 3.0, 0.3
ZOOM = 0.12

_fc = {}
def font(path, size):
    k = (path, size)
    if k in _fc: return _fc[k]
    f = None
    for i in range(10):
        try: g = ImageFont.truetype(path, size, index=i)
        except Exception: break
        if 'JP' in ' '.join(g.getname()): f = g; break
    _fc[k] = f or ImageFont.truetype(path, size); return _fc[k]

def clamp(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c1 = 2.2; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def frame(src):
    im = Image.open(src).convert('RGB').resize((1080, 1350))
    bw = int(H * 1080 / 1350)
    bg = im.resize((bw, H)).crop(((bw - W) // 2, 0, (bw - W) // 2 + W, H))
    bg = bg.filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.55))
    bg.paste(im, (0, (H - 1350) // 2))
    return np.array(bg)

def end_card(base, area):
    bg = Image.fromarray(base).filter(ImageFilter.GaussianBlur(30)).point(lambda v: int(v * 0.45))
    d = ImageDraw.Draw(bg)
    if os.path.exists(ICON):
        g = Image.open(ICON).convert('RGB').resize((360, 360))
        m = Image.new('L', (360, 360), 0); ImageDraw.Draw(m).ellipse((0, 0, 359, 359), fill=255)
        bg.paste(g, ((W - 360) // 2, 520), m)
        d.ellipse(((W - 360) // 2 - 8, 512, (W + 360) // 2 + 8, 888), outline=YEL, width=8)
    def ct(y, t, s, c):
        f = font(FB, s)
        while d.textlength(t, font=f) > W - 120 and s > 30: s -= 4; f = font(FB, s)
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c)
    ct(960, f'{area}の' + os.environ.get('END_WORD', '宿') + 'は', 64, (255, 255, 255))
    ct(1050, 'プロフィールのリンクから', 64, YEL)
    ct(1170, '一緒に行きたい人に送ってね', 46, (255, 255, 255))
    ct(1260, '@gorira_buratabi', 40, (220, 220, 220))
    return np.array(bg)

class Sprite:
    def __init__(self, im):
        a = np.array(im.convert('RGBA')); self.rgb = a[:, :, :3].astype(np.float32); self.a = a[:, :, 3:].astype(np.float32) / 255
        self.h, self.w = a.shape[:2]

def blit(f, sp, cx, cy, alpha=1.0, scale=1.0):
    if alpha <= 0.01 or scale <= 0.02: return
    rgb, a = sp.rgb, sp.a
    if abs(scale - 1) > 0.002:
        nw, nh = max(1, int(sp.w * scale)), max(1, int(sp.h * scale))
        rgb = cv2.resize(rgb, (nw, nh)); a = cv2.resize(a, (nw, nh))[:, :, None]
    h, w = rgb.shape[:2]; x, y = int(cx - w / 2), int(cy - h / 2)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1: return
    s = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x)); al = a[s] * alpha
    f[y0:y1, x0:x1] = (f[y0:y1, x0:x1].astype(np.float32) * (1 - al) + rgb[s] * al).astype(np.uint8)

def text_sprite(lines, sizes, colors, stroke=10):
    """ふちどり付きの大きな文字(中央ぞろえ)"""
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    fitted = []
    for t, s in zip(lines, sizes):
        while d0.textlength(t, font=font(FK, s)) > W - 100 and s > 40: s -= 4
        fitted.append(s)
    hh = sum(int(s * 1.3) for s in fitted) + 40
    im = Image.new('RGBA', (W, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = 20
    for t, s, c in zip(lines, fitted, colors):
        f = font(FK, s); tw = d.textlength(t, font=f)
        d.text(((W - tw) / 2, y), t, font=f, fill=c, stroke_width=stroke, stroke_fill=(20, 20, 20))
        y += int(s * 1.3)
    return Sprite(im)

def chip_sprite(n, total):
    t = f'{n}/{total}'; f = font(FK, 64); d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    tw = d0.textlength(t, font=f); w, h = int(tw + 70), 110
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=YEL)
    b = d.textbbox((0, 0), t, font=f); d.text(((w - (b[2] - b[0])) / 2 - b[0], (h - (b[3] - b[1])) / 2 - b[1]), t, font=f, fill=(30, 30, 30))
    return Sprite(im)

def zoomed(img, z):
    cw, ch = W / z, H / z; x0, y0 = (W - cw) / 2, (H - ch) / 2
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR)

def music(path, T, sr=44100):
    t = np.arange(int(sr * T)) / sr
    chords = [[261.63, 329.63, 392.0], [220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 246.94, 293.66]]
    out = np.zeros_like(t); seg = T / 4
    for k, ch in enumerate(chords):
        m = (t >= k * seg) & (t < (k + 1) * seg + 0.6); tt = t[m] - k * seg
        env = np.minimum(1, tt / 0.3) * np.exp(-np.maximum(0, tt - seg) / 0.3)
        out[m] += sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt) for f in ch) * env
    for j, f in enumerate([523.25, 659.25, 783.99, 659.25] * 10):
        st = j * 0.40
        if st > T - 0.5: break
        m = (t >= st) & (t < st + 1.2); tt = t[m] - st
        out[m] += 0.35 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3)
    out *= np.minimum(1, t / 0.15) * np.minimum(1, (T - t) / 1.5)
    out = out / np.abs(out).max() * 0.35
    w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()

def main(folder, area, hook=None):
    hook = hook or f'{area}、どこ行く?'
    imgs = []
    for n in NAMES:
        p = os.path.join(folder, n + '.jpg')
        if not os.path.exists(p): sys.exit(f'見つかりません: {p}')
        imgs.append(frame(p))
    endimg = end_card(imgs[-1], area)
    # 表紙は暗くして文字を目立たせる
    # テスト版(2026/12/28): 最初の画面は「実写を全画面+大きい文字1行」だけ。帯・飾り・番号は入れない
    raw = Image.open(os.path.join(folder, 'hook_raw.jpg')).convert('RGB')
    sc = max(W / raw.width, H / raw.height); raw = raw.resize((int(raw.width * sc) + 1, int(raw.height * sc) + 1))
    ox = (raw.width - W) // 2; oy = (raw.height - H) // 2
    cover_dark = np.array(raw.crop((ox, oy, ox + W, oy + H)))
    hook_sp = text_sprite([hook], [124], [(255, 255, 255)], stroke=14)
    chips = [chip_sprite(i, 3) for i in (1, 2, 3)]
    scenes = [('hook', HOOK, cover_dark)] + [('spot', SPOT, imgs[i]) for i in (1, 2, 3)] + [('end', END, endimg)]
    starts = np.cumsum([0] + [s[1] for s in scenes]); total = float(starts[-1]); nf = int(total * FPS)
    tmp_v = os.path.join(folder, '_v.mp4'); wav = os.path.join(folder, '_a.wav')
    music(wav, total)
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', tmp_v], stdin=subprocess.PIPE)

    def render_scene(si, t):
        kind, dur, img = scenes[si]
        z = 1.0 + ZOOM * (t / dur) if kind != 'end' else 1.0 + 0.04 * (t / dur)
        f = zoomed(img, z)
        if kind == 'hook':
            blit(f, hook_sp, W / 2, 1280, alpha=clamp(t / .08), scale=back(t / .35) if t < .35 else 1.0)
        if kind == 'spot':
            k = si - 1
            blit(f, chips[k], W - 60 - chips[k].w / 2, 200, alpha=clamp(t / .1), scale=back(t / .3) if t < .3 else 1.0)
        if kind in ('spot', 'end'):  # 進み具合のバー
            prog = (starts[si] + t - HOOK) / (total - HOOK)
            f[130:142, 60:W - 60] = (f[130:142, 60:W - 60] * 0.5).astype(np.uint8)
            f[130:142, 60:60 + int((W - 120) * clamp(prog))] = YEL
        return f

    for fi in range(nf):
        T = fi / FPS; si = min(int(np.searchsorted(starts, T, side='right') - 1), len(scenes) - 1); t = T - starts[si]
        f = render_scene(si, t)
        if si < len(scenes) - 1 and t > scenes[si][1] - TR:  # 次の場面が右からすべりこむ
            p = ease((t - (scenes[si][1] - TR)) / TR); nxt = render_scene(si + 1, 0.0); off = int(W * (1 - p))
            f2 = np.empty_like(f); f2[:, :off] = f[:, W - off:]; f2[:, off:] = nxt[:, :W - off]; f = f2
        enc.stdin.write(np.ascontiguousarray(f).tobytes())
    enc.stdin.close(); enc.wait()
    reel = os.path.join(folder, 'reel.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp_v, '-i', wav, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-shortest',
                    '-movflags', '+faststart', reel], check=True)
    os.remove(tmp_v); os.remove(wav)
    cov = render_scene(0, 0.6); Image.fromarray(cov).save(os.path.join(folder, 'reel_cover.jpg'), quality=90)
    print(reel)

if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
