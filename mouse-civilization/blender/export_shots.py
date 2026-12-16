"""Write render/shots.json (id, start, end, kind, note) so the sound scripts know every shot without Blender."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots as SH

out = [{'id': s['id'], 'start': round(s['start'], 4), 'end': round(s['end'], 4), 'kind': s.get('kind', 'in'), 'note': s.get('note', '')}
       for s in SH.SHOTS]
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'render', 'shots.json')
json.dump(out, open(p, 'w'), indent=1)
for s in out:
    print(f"{s['id']:5s} {s['start']:7.2f}-{s['end']:7.2f} {s['end'] - s['start']:5.2f}s {s['kind']:6s} {s['note'][:70]}")
