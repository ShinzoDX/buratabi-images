#!/usr/bin/env python3
"""ぶらたびゴリラ リール動画づくり(15秒・1080x1920)

使い方:
  python3 tools/make_reel.py posts/2026-12-18-kumamoto "熊本・阿蘇"
入力: フォルダ内の 01-cover.jpg 02-spot1.jpg 03-spot2.jpg 04-spot3.jpg(1080x1350)
出力: 同じフォルダに reel.mp4(音つき)と reel_cover.jpg(表紙)
必要: ffmpeg, Pillow, numpy
"""
import os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(HERE, '..', 'assets', 'gorilla.jpg')
FB = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
NAMES = ['01-cover', '02-spot1', '03-spot2', '04-spot3']


def font(path, size):
    for i in range(10):
        try:
            f = ImageFont.truetype(path, size, index=i)
        except Exception:
            break
        if 'JP' in ' '.join(f.getname()):
            return f
    return ImageFont.truetype(path, size)


def frame(src):
    im = Image.open(src).convert('RGB').resize((1080, 1350))
    bw = int(H * 1080 / 1350)
    bg = im.resize((bw, H)).crop(((bw - W) // 2, 0, (bw - W) // 2 + W, H))
    bg = bg.filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.55))
    bg.paste(im, (0, (H - 1350) // 2))
    return bg


def end_card(base, area):
    bg = base.filter(ImageFilter.GaussianBlur(30)).point(lambda v: int(v * 0.45))
    d = ImageDraw.Draw(bg)
    if os.path.exists(ICON):
        g = Image.open(ICON).convert('RGB').resize((360, 360))
        m = Image.new('L', (360, 360), 0)
        ImageDraw.Draw(m).ellipse((0, 0, 359, 359), fill=255)
        bg.paste(g, ((W - 360) // 2, 520), m)
        d.ellipse(((W - 360) // 2 - 8, 512, (W + 360) // 2 + 8, 888), outline=(255, 214, 0), width=8)

    def ct(y, t, s, c):
        f = font(FB, s)
        while d.textlength(t, font=f) > W - 120 and s > 30:
            s -= 4
            f = font(FB, s)
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c)
    ct(960, f'{area}の宿は', 64, (255, 255, 255))
    ct(1050, 'プロフィールのリンクから', 64, (255, 214, 0))
    ct(1170, '一緒に行きたい人に送ってね', 46, (255, 255, 255))
    ct(1260, '@gorira_buratabi', 40, (220, 220, 220))
    return bg


def music(path, T=15.0, sr=44100):
    t = np.arange(int(sr * T)) / sr
    chords = [[261.63, 329.63, 392.0], [220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 246.94, 293.66]]
    out = np.zeros_like(t)
    seg = T / 4
    for k, ch in enumerate(chords):
        m = (t >= k * seg) & (t < (k + 1) * seg + 0.6)
        tt = t[m] - k * seg
        env = np.minimum(1, tt / 0.8) * np.exp(-np.maximum(0, tt - seg) / 0.3)
        out[m] += sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt) for f in ch) * env
    for j, f in enumerate([523.25, 659.25, 783.99, 659.25] * 8):
        st = j * 0.47
        if st > T - 0.5:
            break
        m = (t >= st) & (t < st + 1.2)
        tt = t[m] - st
        out[m] += 0.35 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3)
    out *= np.minimum(1, t / 1.0) * np.minimum(1, (T - t) / 1.5)
    out = out / np.abs(out).max() * 0.35
    w = wave.open(path, 'wb')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((out * 32767).astype(np.int16).tobytes())
    w.close()


def run(cmd):
    subprocess.run(cmd, check=True)


def main(folder, area):
    tmp = os.path.join(folder, '_reel_tmp')
    os.makedirs(tmp, exist_ok=True)
    frames = []
    for n in NAMES:
        p = os.path.join(folder, n + '.jpg')
        if not os.path.exists(p):
            sys.exit(f'見つかりません: {p}')
        f = frame(p)
        fp = os.path.join(tmp, n + '.png')
        f.save(fp)
        frames.append(fp)
    last = Image.open(frames[-1])
    ep = os.path.join(tmp, '99-end.png')
    end_card(last, area).save(ep)
    frames.append(ep)
    clips = []
    for i, fp in enumerate(frames):
        dur = 3.0 if i == len(frames) - 1 else 3.5
        n = int(dur * 30)
        out = os.path.join(tmp, f'c{i}.mp4')
        run(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-i', fp, '-vf',
             f"scale=2160:3840,zoompan=z='1+0.06*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps=30,format=yuv420p",
             '-frames:v', str(n), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', out])
        clips.append(out)
    fc = ('[0][1]xfade=transition=fade:duration=0.5:offset=3[a];'
          '[a][2]xfade=transition=slideleft:duration=0.5:offset=6[b];'
          '[b][3]xfade=transition=slideleft:duration=0.5:offset=9[c];'
          '[c][4]xfade=transition=fade:duration=0.5:offset=12[v]')
    video = os.path.join(tmp, 'video.mp4')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error']
    for c in clips:
        cmd += ['-i', c]
    run(cmd + ['-filter_complex', fc, '-map', '[v]', '-c:v', 'libx264', '-preset', 'veryfast',
               '-crf', '20', '-pix_fmt', 'yuv420p', video])
    wav = os.path.join(tmp, 'music.wav')
    music(wav)
    reel = os.path.join(folder, 'reel.mp4')
    run(['ffmpeg', '-y', '-loglevel', 'error', '-i', video, '-i', wav, '-c:v', 'copy', '-c:a', 'aac',
         '-b:a', '128k', '-shortest', '-movflags', '+faststart', reel])
    Image.open(frames[0]).convert('RGB').save(os.path.join(folder, 'reel_cover.jpg'), quality=90)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    print(reel)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
