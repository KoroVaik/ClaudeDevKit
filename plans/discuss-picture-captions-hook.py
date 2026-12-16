"""Prototype PreToolUse hook for SendUserFile: prints the caption in a white strip on top of each picture."""
import json
import os
import re
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

data = json.load(sys.stdin)
ti = data.get('tool_input') or {}
caption = ti.get('caption') or ''
files = ti.get('files') or []
lines = [re.sub(r'</?u>', '', l).strip() for l in caption.splitlines() if l.strip()]
if not lines or not files:
    sys.exit(0)

out_dir = os.path.join(tempfile.gettempdir(), 'captioned')
os.makedirs(out_dir, exist_ok=True)


def stamp(path):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    size = max(14, w // 40, min(w, int(h * 1.4)) // 28)
    font = ImageFont.truetype('arial.ttf', size)
    dr0 = ImageDraw.Draw(im)
    rows = []
    for l in lines:
        cur = ''
        for wd in l.split():
            t = (cur + ' ' + wd).strip()
            if dr0.textlength(t, font=font) <= w - size * 2 or not cur:
                cur = t
            else:
                rows.append(cur)
                cur = wd
        if cur:
            rows.append(cur)
    lh, pad = int(size * 1.2), size // 3
    bar = pad * 2 + len(rows) * lh
    res = Image.new('RGB', (w, h + bar), (255, 255, 255))
    res.paste(im, (0, bar))
    dr = ImageDraw.Draw(res)
    for i, r in enumerate(rows):
        dr.text((pad, pad + i * lh), r, fill=(20, 20, 20), font=font)
    out = os.path.join(out_dir, os.path.basename(path))
    res.save(out)
    return out


new = []
for f in files:
    if f.lower().endswith(('.png', '.jpg', '.jpeg')) and os.path.isfile(f):
        try:
            new.append(stamp(f))
            continue
        except Exception:
            pass
    new.append(f)
print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'updatedInput': dict(ti, files=new)}}))
