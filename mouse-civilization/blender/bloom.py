"""Post bloom: bright pixels are blurred and added back (glowing antenna tips, screens, LEDs).
usage: python3 bloom.py in.png out.png [strength]"""
import sys
import numpy as np
from PIL import Image, ImageFilter
im = Image.open(sys.argv[1]).convert('RGB')
k = float(sys.argv[3]) if len(sys.argv) > 3 else 0.9
a = np.asarray(im).astype(np.float32) / 255
lum = a.max(axis=2, keepdims=True)
bright = np.clip((lum - 0.72) / 0.28, 0, 1) * a
b = Image.fromarray((bright * 255).astype(np.uint8))
r = max(2, im.width // 160)
glow = sum(np.asarray(b.filter(ImageFilter.GaussianBlur(r * m))).astype(np.float32) / 255 * w for m, w in ((1, 0.5), (3, 0.35), (8, 0.25)))
out = 1 - (1 - a) * (1 - np.clip(glow * k, 0, 1))  # screen blend
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(sys.argv[2])
