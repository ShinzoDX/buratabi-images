#!/usr/bin/env python3
"""リールの表紙(一覧に並ぶ画像)を作る。01-cover.jpg(エリア名入り)を1080x1920に収めて cover_title.jpg にする。
動画の最初の画面(写真+1行)は変えない。使い方: python3 tools/make_cover.py posts/フォルダ名"""
import os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_reel import frame

folder = sys.argv[1]
out = os.path.join(folder, 'cover_title.jpg')
Image.fromarray(frame(os.path.join(folder, '01-cover.jpg'))).save(out, quality=92)
print(out)
