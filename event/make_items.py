# -*- coding: utf-8 -*-
"""event/assets/items_src/*.png（白背景のアイテム絵）→ 白を透明にして 256px の webp に。
   python event/make_items.py"""
import glob, os
from PIL import Image
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for f in sorted(glob.glob(os.path.join(HERE, "assets", "items_src", "*.png"))):
    im = Image.open(f).convert("RGBA")
    a = np.asarray(im).astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mn = np.minimum(np.minimum(r, g), b)              # 白に近い＝3色とも高い
    alpha = np.clip((252 - mn) * 6, 0, 255)           # 252以上は透明、210以下は不透明
    out = a.copy(); out[..., 3] = alpha
    img = Image.fromarray(out.astype(np.uint8), "RGBA")
    bbox = img.split()[3].point(lambda v: 255 if v > 30 else 0).getbbox()
    if bbox: img = img.crop(bbox)
    k = 256 / max(img.size)
    img = img.resize((max(1, round(img.size[0] * k)), max(1, round(img.size[1] * k))), Image.LANCZOS)
    dst = os.path.join(HERE, "assets", "items", os.path.basename(f).replace(".png", ".webp"))
    img.save(dst, "WEBP", quality=90, method=6)
    print(dst, img.size, os.path.getsize(dst) // 1024, "KB")
