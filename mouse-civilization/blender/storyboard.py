# Storyboard sheets from render/board/<shot>.png: shot id, time, what happens, and the dialogue in it.
import json, os, sys, textwrap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
import shots as SH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
dlg = json.load(open(os.path.join(ROOT, 'voice', 'dialogue.json')))
F = '/usr/share/fonts/truetype/dejavu/'
fb = ImageFont.truetype(F + 'DejaVuSans-Bold.ttf', 22)
fr = ImageFont.truetype(F + 'DejaVuSans.ttf', 17)
fi = ImageFont.truetype(F + ('DejaVuSans-Oblique.ttf' if os.path.exists(F + 'DejaVuSans-Oblique.ttf') else 'DejaVuSans.ttf'), 17)
ft = ImageFont.truetype(F + 'DejaVuSans-Bold.ttf', 34)
COL = {'VOLT': (255, 150, 40), 'LUMO': (90, 160, 255), 'ZIPPY': (255, 215, 40), 'CORTEX': (110, 220, 80), 'BLOOP': (255, 80, 70)}
CW, IH, CAP = 360, 640, 190
SCENES = {1: 'Hidden civilization', 2: 'Sensor & Illumination', 3: 'Processing', 4: 'Click', 5: 'Communication', 6: 'Final chaos'}


def cell(s):
    im = Image.new('RGB', (CW, IH + CAP), (16, 17, 20))
    p = os.path.join(ROOT, 'render', 'board', s['id'] + '.png')
    if os.path.exists(p):
        im.paste(Image.open(p).convert('RGB').resize((CW, IH)), (0, 0))
    d = ImageDraw.Draw(im)
    d.text((10, IH + 8), f"{s['id']}   {s['start']:.1f}-{s['end']:.1f}s", fill=(240, 240, 240), font=fb)
    y = IH + 38
    for ln in textwrap.wrap(s['note'], 36):
        d.text((10, y), ln, fill=(185, 190, 200), font=fr)
        y += 21
    for line in dlg['lines']:
        if s['start'] <= line['start'] < s['end']:
            sp = line['speaker']
            col = next((c for k, c in COL.items() if k in sp), (200, 200, 200))
            for i, ln in enumerate(textwrap.wrap(f"{sp.title()}: “{line['text']}”", 38)):
                if y > IH + CAP - 20:
                    break
                d.text((10, y), ln, fill=col, font=fi)
                y += 21
    return im


def sheet(ids, title, out):
    sel = [s for s in SH.SHOTS if s['id'][0] in ids]
    cols = 4
    rows = (len(sel) + cols - 1) // cols
    W_, H_ = cols * (CW + 12) + 12, 70 + rows * (IH + CAP + 12)
    pg = Image.new('RGB', (W_, H_), (8, 8, 10))
    d = ImageDraw.Draw(pg)
    d.text((16, 16), title, fill=(255, 255, 255), font=ft)
    for i, s in enumerate(sel):
        x = 12 + (i % cols) * (CW + 12)
        y = 70 + (i // cols) * (IH + CAP + 12)
        pg.paste(cell(s), (x, y))
    pg.save(out, quality=88)
    print(out, pg.size)


if __name__ == '__main__':
    out = os.path.join(ROOT, 'storyboard')
    os.makedirs(out, exist_ok=True)
    sheet('123', 'The Civilization Inside Your Mouse - storyboard 1/2 (scenes 1-3)', os.path.join(out, 'storyboard_1.jpg'))
    sheet('456', 'The Civilization Inside Your Mouse - storyboard 2/2 (scenes 4-6)', os.path.join(out, 'storyboard_2.jpg'))
