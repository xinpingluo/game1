"""Packs rendered dog frames into one sheet per animation: 16 rows of directions, one column per frame.

python tools/pack_dog.py FRAMES_DIR corgi walk [idle ...]
"""
import glob, os, sys
from PIL import Image
from make_art import ART, bleed

DIRS = 16
src, name = sys.argv[1:3]
for anim in sys.argv[3:]:
    n = len(glob.glob(f"{src}/{anim}_0_*.png"))
    s = Image.open(f"{src}/{anim}_0_00.png").width
    sheet = Image.new("RGBA", (s * n, s * DIRS))
    for d in range(DIRS):
        for f in range(n):
            sheet.paste(bleed(Image.open(f"{src}/{anim}_{d}_{f:02d}.png").convert("RGBA")), (f * s, d * s))
    sheet.save(os.path.join(ART, f"{name}_{anim}.png"))
    print(name, anim, n, "frames", sheet.size)
