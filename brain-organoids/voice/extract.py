"""Pull this film's FreeTTS narration out of the session transcript.
Each generate_speech call is matched to a sentence by its exact text; the latest
generation wins. Results too large for the transcript were saved by the harness
to a file whose path is quoted in the tool result; those are read from there.
usage: python3 voice/extract.py <session.jsonl> [id=file.mp3 ...]
Writes voice/raw/<id>.mp3 and voice/raw/voices.json."""
import base64, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
J = sys.argv[1]
lines = json.load(open(os.path.join(HERE, "lines.json")))
by_text = {l["tts"]: l for l in lines}
calls, got = {}, {}


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(c.get("text", "") for c in content if isinstance(c, dict))
    return ""


def parse(s):
    try:
        r = json.loads(s)
    except ValueError:
        return None
    if isinstance(r, list) and r and isinstance(r[0], dict) and "text" in r[0]:
        r = json.loads(r[0]["text"])
    return r if isinstance(r, dict) else None


for raw in open(J):
    try:
        d = json.loads(raw)
    except ValueError:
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
            if not line:
                continue
            t = text_of(b.get("content"))
            r = parse(t) if t.lstrip().startswith(("{", "[")) else None
            if r is None:
                mm = re.search(r"saved to:? (\S+\.txt)", t)
                if mm and os.path.exists(mm.group(1)):
                    r = parse(open(mm.group(1)).read())
            if r and r.get("audioBase64"):
                got[line["id"]] = (r, inp)
os.makedirs(os.path.join(HERE, "raw"), exist_ok=True)
meta = {}
for lid, (r, inp) in got.items():
    open(os.path.join(HERE, "raw", lid + ".mp3"), "wb").write(base64.b64decode(r["audioBase64"]))
    meta[lid] = {"voice": r["voice"], "speed": inp.get("speed", 1.0), "generationId": r["generationId"]}
json.dump(meta, open(os.path.join(HERE, "raw", "voices.json"), "w"), indent=1)
missing = [l["id"] for l in lines if l["id"] not in got]
print("extracted", sorted(got), "missing", missing)
