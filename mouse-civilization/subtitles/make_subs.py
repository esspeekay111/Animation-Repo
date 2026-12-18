"""Colour-coded subtitles (one colour per department) for the 1080x1920 master.

Each line is split into short phrases at punctuation; phrase times are proportional to their
length inside the line's audio span. Writes mouse.ass (burned in by the master) and mouse_en.srt.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'blender'))
import beats as B   # draft 3: line times come from the master timeline (real recordings once they exist)

dlg = {'lines': [{'id': i, 'speaker': B.SPEAKER[i], 'text': B.TEXT[i].replace('...', '…'), 'start': B.START[i], 'end': B.END[i]}
                 for i, *_ in B.LINES]}
# ASS colours are &HBBGGRR
STYLE = {'VOLT': ('Volt', '&H0028A0FF'), 'LUMO': ('Lumo', '&H00FFA85A'), 'ZIPPY': ('Zippy', '&H0030DCFF'),
         'CORTEX': ('Cortex', '&H0050DC6E'), 'BLOOP': ('Bloop', '&H005050FF'), 'BLUE WORKER': ('Lumo', '&H00FFC890'),
         'GREEN WORKER': ('Cortex', '&H0090F0A0'), 'RED WORKER': ('Bloop', '&H008080FF'), 'ORANGE WORKER': ('Volt', '&H0070C0FF'),
         'YELLOW WORKER': ('Zippy', '&H0080E8FF'), 'EVERYONE': ('Workers', '&H00F0F0F0')}


def phrases(text):
    parts = [p.strip() for p in re.split(r'(?<=[!?.…:,])\s+', text) if p.strip()]
    out, cur = [], ''
    for p in parts:
        if cur and len(cur) + len(p) + 1 > 34 and len(cur) >= 12:   # never flash a lone word ("Next,") on its own
            out.append(cur)
            cur = p
        else:
            cur = (cur + ' ' + p).strip()
    if cur:
        if out and len(cur) < 12:
            out[-1] += ' ' + cur
        else:
            out.append(cur)
    return out


def ts_ass(t):
    return f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'


def ts_srt(t):
    ms = int(round(t * 1000))
    return f'{ms // 3600000:02d}:{ms % 3600000 // 60000:02d}:{ms % 60000 // 1000:02d},{ms % 1000:03d}'


def spans(ln):
    """(text, start, end) per sentence: on the recording's own sentence timings where they match the text
    (the narration is recorded in Tamil, so English words can only be pinned to the sentence they belong to)."""
    sens = B.sentences(ln['text'])
    seg = B.SEG.get(ln['id'])
    if seg and len(seg) == len(sens):
        return [(x, ln['start'] + a, ln['start'] + b) for x, (a, b) in zip(sens, seg)]
    return [(ln['text'], ln['start'], ln['end'])]


events = []
for ln in dlg['lines']:
    for text, t0, t1 in spans(ln):
        ph = phrases(text)
        total = sum(len(p) for p in ph)
        t = t0
        for p in ph:
            d = (t1 - t0) * len(p) / total
            events.append((t, t + d, ln['speaker'], p))
            t += d
# never overlap two subtitles: trim each to the next start (scene 6 overlaps)
events.sort()
fixed = []
for i, (a, b, sp, p) in enumerate(events):
    if i + 1 < len(events):
        b = min(b + 0.15, events[i + 1][0])
    fixed.append((a, max(a + 0.35, b), sp, p))

head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Base,DejaVu Sans,62,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,2,70,70,520,1
Style: Name,DejaVu Sans,40,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,1,0,1,4,1,2,70,70,600,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
lines = [head]
srt = []
for i, (a, b, sp, p) in enumerate(fixed):
    name, col = STYLE.get(sp, ('', '&H00FFFFFF'))
    label = sp.title()
    if sp == 'NARRATOR':  # the storyteller: no name tag, soft italic white
        lines.append(f'Dialogue: 1,{ts_ass(a)},{ts_ass(b)},Base,,0,0,0,,{{\\i1\\c&H00F4F4F4&}}{p}\n')
        srt.append(f'{i + 1}\n{ts_srt(a)} --> {ts_srt(b)}\n{p}\n')
        continue
    # the speaker's name sits in the same event, on its own small line above the text, so a line that
    # wraps onto two or three rows pushes the name up instead of covering it
    lines.append(f'Dialogue: 1,{ts_ass(a)},{ts_ass(b)},Base,,0,0,0,,{{\\c{col}\\fs40\\fsp1\\bord4}}{label.upper()}\\N{{\\fs62\\fsp0\\bord5}}{p}\n')
    srt.append(f'{i + 1}\n{ts_srt(a)} --> {ts_srt(b)}\n{label}: {p}\n')
open(os.path.join(HERE, 'mouse.ass'), 'w').write(''.join(lines))
open(os.path.join(HERE, 'mouse_en.srt'), 'w').write('\n'.join(srt))
print(len(fixed), 'subtitle events')
