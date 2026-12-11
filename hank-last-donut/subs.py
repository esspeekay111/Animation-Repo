# Subtitle cues for the .srt, timed exactly like the on-screen dialogue boxes and narrator lines in ui.js
# (dialogue box: in 0.18 s before the line, out after the voice plus a beat, never before the reading time; narrator: same rule).
# Usage: python subs.py cues.json
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(HERE, 'timeline.json'))); DURS = json.load(open(os.path.join(HERE, 'voices', 'dur.json')))
VO = TL['VO']
need = lambda s: max(1.8, len(''.join(s.split())) / 15 + 1.5)
cues = []
for i, v in enumerate(VO):
    d = DURS[v['id']]
    if v.get('dlg'):
        out = v['t'] + max(d + .9, need(v['who'] + ': ' + v['sub']) + .1)
        nxt = next((x for x in VO[i + 1:] if x.get('dlg')), None)
        if nxt: out = min(out, nxt['t'] - .12)
        cues.append({'t0': v['t'] - .18, 't1': out, 'text': f"{v['who']}: {v['sub']}"})
    else:
        cues.append({'t0': v['t'] - .35, 't1': v['t'] + max(d + .8, need(v['sub'])), 'text': v['sub']})
json.dump(cues, open(sys.argv[1], 'w'), ensure_ascii=False, indent=1); print(sys.argv[1], len(cues), 'cues')
