"""Side-by-side contact sheet of a folder's images with their file names and sizes, for a quick look.
Usage: python -I sheet.py <folder> <out.jpg> [tile=360]"""
import os, sys
from PIL import Image, ImageDraw

folder, out = sys.argv[1], sys.argv[2]
tile = int(sys.argv[3]) if len(sys.argv) > 3 else 360
files = sorted(f for f in os.listdir(folder) if f.lower().endswith((".jpg", ".png")))
cols = min(4, len(files)) or 1
rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (cols * tile, rows * (tile + 36)), "white")
d = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    im = Image.open(os.path.join(folder, f))
    w, h = im.size
    im = im.convert("RGB").resize((tile, tile))
    x, y = (i % cols) * tile, (i // cols) * (tile + 36)
    sheet.paste(im, (x, y))
    d.text((x + 6, y + tile + 4), f"{i}: {f[-19:]}", fill="black")
    d.text((x + 6, y + tile + 18), f"{w}x{h}", fill="black")
sheet.save(out, quality=90)
print(len(files), "images ->", out)
