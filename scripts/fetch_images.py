#!/usr/bin/env python3
"""在 GitHub Actions 里跑：把 data.json 里引用到的房源照片从源站抓到 img/ 下（转 webp 压缩）。
每次最多抓 BATCH 张，多跑几次就补齐。已经存在的跳过。
"""
import json, os, re, sys, urllib.parse, urllib.request

BATCH = int(os.environ.get('BATCH', '500'))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, 'img')
CDN = 'http://cdns.showoh.com/'
Q = '?x-oss-process=image/auto-orient,1/resize,w_900,h_2000/quality,q_100/format,jpg'

os.makedirs(IMG, exist_ok=True)
data = json.load(open(os.path.join(ROOT, 'data.json'), encoding='utf-8'))

names = []
for h in data['d']:
    for r in h['rooms']:
        for p in r.get('photos', []):
            if p.startswith('http'):
                m = re.search(r'/([^/]+?\.(?:jpg|jpeg|png))\?', p)
                p = m.group(1) if m else ''
            if p and p not in names:
                names.append(p)

existing = set(os.listdir(IMG))
todo = [n for n in names if n.rsplit('.', 1)[0] + '.webp' not in existing]
print(f'总照片 {len(names)}，已有 {len(existing)}，本次待抓 {len(todo)}', flush=True)

from PIL import Image
import io

done = 0
for n in todo[:BATCH]:
    out = os.path.join(IMG, n.rsplit('.', 1)[0] + '.webp')
    try:
        raw = urllib.request.urlopen(CDN + n + Q, timeout=30).read()
        im = Image.open(io.BytesIO(raw)).convert('RGB')
        w, h = im.size
        if w > 420:
            im = im.resize((420, int(h * 420 / w)), Image.LANCZOS)
        if im.size[1] > 560:
            im = im.crop((0, 0, im.size[0], 560))
        im.save(out, 'WEBP', quality=58, method=4)
        done += 1
    except Exception as e:
        print('skip', n, e.__class__.__name__, flush=True)
print(f'本次完成 {done}', flush=True)
