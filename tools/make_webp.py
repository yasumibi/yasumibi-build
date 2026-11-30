"""assets/img の写真（.jpg）から、一覧のタイル用に軽い WebP を作る（480px と 640px 幅。タイルは画面で最大272px・2〜3倍の画面でも足りる幅）。2026/11/12

・元の JPG はそのまま残す（エリアページの大きな写真などで使う）
・画質を落とさないよう、WebP は quality 84・method 6（いちばんていねいな圧縮）。色・明るさは変えない
・すでにあって、元の JPG より新しいものは作り直さない
使い方: python3 tools/make_webp.py <サイトのフォルダ>
"""
import os, sys, glob
from PIL import Image

SIZES = (480, 640, 960)   # 960 はエリアページ・特集のいちばん上の写真用（2026/11/16。スマホの高精細画面で全幅）
QUALITY = 84
# 3:1 に切った WebP を作るのは、エリアページの写真（listdata.py の AREA_IMG）だけ
import re as _re
_LD = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "listdata.py"), encoding="utf-8").read()
_m = _re.search(r"AREA_IMG = \{(.*?)\}", _LD, _re.S)
WIDE = set(_re.findall(r'"([^"]+)\.jpg"', _m.group(1))) if _m else set()


def make(src):
    stem = src[:-4]; im = None; made = 0
    for w in SIZES:
        dst = f"{stem}-{w}.webp"
        if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src): continue
        if im is None:
            im = Image.open(src); im.load()
            icc = im.info.get("icc_profile"); im = im.convert("RGB")
        r = im if im.width <= w else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        r.save(dst, "WEBP", quality=QUALITY, method=6, **({"icc_profile": icc} if icc else {}))
        made += 1
    # エリアページの細い写真（横3：縦1で表示）用に、真ん中を3:1で切った WebP も作る（-w640・-w960）。
    # 表示は object-fit: cover の真ん中なので、見た目は同じで、ファイルは約1/3になる（2026/11/30 計測で LCP の写真が重かった）
    for w in ((640, 960) if os.path.basename(stem) in WIDE else ()):
        dst = f"{stem}-w{w}.webp"
        if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src): continue
        if im is None:
            im = Image.open(src); im.load()
            icc = im.info.get("icc_profile"); im = im.convert("RGB")
        ch = round(im.width / 3)
        if ch > im.height: continue
        top = (im.height - ch) // 2
        c = im.crop((0, top, im.width, top + ch))
        c = c if c.width <= w else c.resize((w, round(w / 3)), Image.LANCZOS)
        c.save(dst, "WEBP", quality=QUALITY, method=6, **({"icc_profile": icc} if icc else {}))
        made += 1
    return made


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("YB_OUT", "../yasumibi-site")
    n = sum(make(f) for f in sorted(glob.glob(f"{root}/assets/img/*.jpg")) if not f.endswith(("-hero.jpg",)))
    print("webp made", n)
