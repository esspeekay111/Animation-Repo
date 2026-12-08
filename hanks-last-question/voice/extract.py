"""Pull the FreeTTS generations for this short out of the session transcript.
Each generate_speech call is matched to a line by its exact text; the latest
generation of a line wins. Writes raw/<id>.mp3 and raw/voices.json."""
import base64, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
J = sys.argv[1]
lines = json.load(open(os.path.join(HERE, "lines.json")))
by_text = {l["tts"]: l for l in lines}
calls, got = {}, {}
for raw in open(J):
    try:
        d = json.loads(raw)
    except Exception:
        continue
    m = d.get("message")
    if not isinstance(m, dict) or not isinstance(m.get("content"), list):
        continue
    for b in m["content"]:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "tool_use" and "generate_speech" in b.get("name", ""):
            calls[b["id"]] = b["input"]
        elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
            inp = calls[b["tool_use_id"]]
            line = by_text.get(inp.get("text"))
            tr = d.get("toolUseResult")
            if not line or not isinstance(tr, str) or "audioBase64" not in tr:
                continue
            try:
                r = json.loads(tr)
            except ValueError:
                continue  # result overflowed to a file (see OVERFLOW)
            got[line["id"]] = (r, inp)
# results too large for the transcript are saved as files; map them by id
TR = os.path.join(os.path.dirname(J), os.path.splitext(os.path.basename(J))[0], "tool-results")
OVERFLOW = {"h05": "mcp-Free_Voice-generate_speech-1796708182479-c38bwf.txt",
            "h06": "mcp-Free_Voice-generate_speech-1796708201310-qho0y2.txt"}
for lid, fn in OVERFLOW.items():
    fp = os.path.join(TR, fn)
    if lid not in got and os.path.exists(fp):
        r = json.load(open(fp))
        line = next(l for l in lines if l["id"] == lid)
        got[lid] = (r, {"speed": r.get("regenerateParams", {}).get("speed", 1.0)})
os.makedirs(os.path.join(HERE, "raw"), exist_ok=True)
meta = {}
for lid, (r, inp) in got.items():
    open(os.path.join(HERE, "raw", lid + ".mp3"), "wb").write(base64.b64decode(r["audioBase64"]))
    meta[lid] = {"voice": r["voice"], "speed": inp.get("speed", 1.0), "generationId": r["generationId"]}
json.dump(meta, open(os.path.join(HERE, "raw", "voices.json"), "w"), indent=1)
missing = [l["id"] for l in lines if l["id"] not in got]
print("extracted", len(got), "missing", missing)
