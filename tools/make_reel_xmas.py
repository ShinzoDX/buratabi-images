#!/usr/bin/env python3
"""クリスマス版リール。使い方: python3 tools/make_reel_xmas.py posts/<folder> "つかみ1行目" "つかみ2行目" "締めの1行目" """
import os, sys, random, wave, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_reel import (W, H, FPS, ICON, FB, FK, NAMES, HOOK, SPOT, END, TR, ZOOM, font, clamp, ease, back,
                       frame, blit, text_sprite, zoomed)
from make_slides_xmas import RED, GREEN, GOLD, WHITE, tree

def end_card(base, line1):
    bg = Image.fromarray(base).filter(ImageFilter.GaussianBlur(30)).point(lambda v: int(v * 0.35))
    d = ImageDraw.Draw(bg)
    d.rectangle((14, 14, W - 15, H - 15), outline=RED, width=28); d.rectangle((44, 44, W - 45, H - 45), outline=GOLD, width=6)
    def ct(y, t, s, c, face=FK):
        while d.textlength(t, font=font(face, s)) > W - 130 and s > 30: s -= 4
        d.text(((W - d.textlength(t, font=font(face, s))) / 2, y), t, font=font(face, s), fill=c, stroke_width=4, stroke_fill=(40, 10, 10))
    ct(250, 'メリークリスマス', 108, GOLD)
    g = Image.open(ICON).convert('RGB').resize((340, 340)); m = Image.new('L', (340, 340), 0)
    ImageDraw.Draw(m).ellipse((0, 0, 339, 339), fill=255); bg.paste(g, (370, 470), m)
    d.ellipse((360, 460, 720, 820), outline=GOLD, width=10)
    d.polygon([(470, 505), (610, 505), (650, 390)], fill=RED); d.rounded_rectangle((455, 490, 625, 525), 17, fill=WHITE); d.ellipse((628, 368, 672, 412), fill=WHITE)
    ct(880, line1, 62, WHITE)
    d.rounded_rectangle((90, 990, W - 90, 1140), 75, fill=RED, outline=GOLD, width=7)
    ct(1022, '宿はプロフィールから', 66, WHITE)
    ct(1200, '一緒に行きたい人に送ってね', 50, WHITE, FB)
    ct(1290, '@gorira_buratabi', 40, (225, 225, 225), FB)
    tree(d, 210, 1680, 170); tree(d, W - 210, 1680, 170); tree(d, W // 2, 1720, 130)
    return np.array(bg)

_r = random.Random(7)
FLAKES = [(_r.uniform(0, W), _r.uniform(0, H), _r.choice((3, 4, 5, 7, 10)), _r.uniform(90, 230), _r.uniform(0, 6.28)) for _ in range(120)]

def snow(f, T):
    layer = f.copy()
    for x, y, r, v, p in FLAKES:
        cv2.circle(layer, (int((x + 30 * np.sin(T * 1.3 + p)) % W), int((y + v * T) % H)), r, (255, 255, 255), -1, cv2.LINE_AA)
    return cv2.addWeighted(layer, 0.75, f, 0.25, 0)

def music(path, T, sr=44100):
    """自作のベル曲(鈴の音つき)"""
    t = np.arange(int(sr * T)) / sr; out = np.zeros_like(t); rng = np.random.default_rng(3)
    def add(st, f, amp, dec, partials=((1, 1), (2.0, .4), (3.0, .2), (4.2, .1))):
        i = int(st * sr); j = min(len(t), i + int(sr * 1.4))
        if i >= j: return
        tt = t[i:j] - t[i]; out[i:j] += amp * sum(a * np.sin(2 * np.pi * f * m * tt) for m, a in partials) * np.exp(-tt * dec) * np.minimum(1, tt / .005)
    C, D, E_, F, G, A, B, C2, D2, E2 = 523.25, 587.33, 659.25, 698.46, 783.99, 880, 987.77, 1046.5, 1174.7, 1318.5
    mel = [G, E2, D2, C2, G, 0, G, A, C2, B, A, G, E_, 0, A, D2, C2, B, G, 0, C2, E2, D2, C2, G, E_, C2, 0]
    k = 0; st = 0.0
    while st < T - .8:
        if mel[k % len(mel)]: add(st, mel[k % len(mel)], .5, 3.2)
        k += 1; st += .3
    for n, ch in enumerate([(261.63, 329.63, 392), (349.23, 440, 523.25), (293.66, 369.99, 440), (392, 493.88, 587.33)] * 4):
        if n * 1.2 < T:
            for f in ch: add(n * 1.2, f, .13, 2.0, ((1, 1), (2, .2)))
    for n in range(int(T / .3)):
        i = int(n * .3 * sr); j = min(len(t), i + int(sr * .09)); tt = t[i:j] - t[i]
        noise = np.diff(rng.standard_normal(j - i + 2), 2)
        out[i:j] += (.05 if n % 2 else .09) * (noise * .5 + np.sin(2 * np.pi * 6200 * tt)) * np.exp(-tt * 45)
    out *= np.minimum(1, t / .05) * np.minimum(1, (T - t) / 1.5); out = out / np.abs(out).max() * .4
    w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()

def main(folder, h1, h2, line1):
    imgs = [frame(os.path.join(folder, n + '.jpg')) for n in NAMES]
    scenes = [('hook', HOOK, imgs[0])] + [('spot', SPOT, imgs[i]) for i in (1, 2, 3)] + [('end', END, end_card(imgs[-1], line1))]
    starts = np.cumsum([0] + [s[1] for s in scenes]); total = float(starts[-1])
    hook = text_sprite([h1, h2], [120, 100], [WHITE, GOLD], stroke=13)
    band_y, band_h = 1200, hook.h
    tmp, wav = os.path.join(folder, '_v.mp4'), os.path.join(folder, '_a.wav'); music(wav, total)
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    def scene(si, t):
        kind, dur, img = scenes[si]
        f = zoomed(img, 1 + (ZOOM if kind != 'end' else .03) * (t / dur))
        if kind == 'hook':
            y0 = int(band_y - band_h / 2); r = f[y0:y0 + band_h]
            r[:] = cv2.addWeighted(r, .2, np.full_like(r, (120, 12, 28)), .8, 0)
            f[y0 - 8:y0] = GOLD; f[y0 + band_h:y0 + band_h + 8] = GOLD
            blit(f, hook, W / 2, band_y, scale=1 + .08 * (1 - ease(t / .35)))
        if kind in ('spot', 'end'):
            p = clamp((starts[si] + t - HOOK) / (total - HOOK))
            f[140:152, 80:W - 80] = (f[140:152, 80:W - 80] * .5).astype(np.uint8)
            f[140:152, 80:80 + int((W - 160) * p)] = GOLD
        return f
    for fi in range(int(total * FPS)):
        T = fi / FPS; si = min(int(np.searchsorted(starts, T, side='right') - 1), len(scenes) - 1); t = T - starts[si]
        f = scene(si, t)
        if si < len(scenes) - 1 and t > scenes[si][1] - TR:
            off = int(W * (1 - ease((t - (scenes[si][1] - TR)) / TR))); nxt = scene(si + 1, 0.0)
            f2 = np.empty_like(f); f2[:, :off] = f[:, W - off:]; f2[:, off:] = nxt[:, :W - off]; f = f2
        enc.stdin.write(snow(np.ascontiguousarray(f), T).tobytes())
    enc.stdin.close(); enc.wait()
    reel = os.path.join(folder, 'reel.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-i', wav, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', reel], check=True)
    os.remove(tmp); os.remove(wav)
    Image.fromarray(snow(scene(0, .6), .6)).save(os.path.join(folder, 'reel_cover.jpg'), quality=92)

if __name__ == '__main__':
    main(*sys.argv[1:5])
