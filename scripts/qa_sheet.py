#!/usr/bin/env python3
"""Tile QA stills into one labelled contact sheet. Usage: qa_sheet.py OUT.png IMG... [--cols N] [--w WIDTH]"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
argv = sys.argv[1:]
cols, w = 2, 640
positional = []
i = 0
while i < len(argv):
    if argv[i] == '--cols':
        cols = int(argv[i + 1]); i += 2; continue
    if argv[i] == '--w':
        w = int(argv[i + 1]); i += 2; continue
    positional.append(argv[i]); i += 1
out, files = positional[0], positional[1:]
cols = max(1, min(cols, len(files)))
rows = (len(files) + cols - 1) // cols
ims = [Image.open(f).convert('RGB') for f in files]
h = int(w * ims[0].height / ims[0].width)
sheet = Image.new('RGB', (cols * w, rows * h), (0, 0, 0))
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', 14)
except Exception:
    font = ImageFont.load_default()
for i, (f, im) in enumerate(zip(files, ims)):
    im = im.resize((w, h), Image.LANCZOS)
    x, y = (i % cols) * w, (i // cols) * h
    sheet.paste(im, (x, y))
    label = os.path.basename(f).rsplit('.', 1)[0]
    d.rectangle((x + 4, y + 4, x + 10 + 9 * len(label), y + 22), fill=(0, 0, 0))
    d.text((x + 8, y + 6), label, fill=(255, 255, 0), font=font)
sheet.save(out)
print('wrote', out, sheet.size)
