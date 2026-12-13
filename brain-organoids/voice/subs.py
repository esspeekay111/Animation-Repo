#!/usr/bin/env python3
"""Subtitles from the narration timing.

Each sentence is split into short phrases (natural reading units, one or two lines on a
phone). A phrase appears when its first word starts and stays until the next phrase starts;
the last phrase of a sentence holds a moment after the sentence ends. {braces} mark key
terms that the video highlights (the .srt gets plain text).

Writes src/data/subtitles.json (burned into the video) and subtitles_en.srt (for upload).
usage: python3 voice/subs.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FPS = 30

PHRASES = [
    "What if I told you | that scientists can grow | parts of a human brain | without taking a brain | out of someone's head?",
    "It starts with something | surprisingly ordinary: | a tiny sample | of human {skin.}",
    "Scientists can reprogram | those skin cells | into special cells | called {stem cells.}",
    "With the right | biological signals, | these stem cells can develop | into different types | of {brain cells.}",
    "Gradually, they organize themselves | into tiny three-dimensional structures | called {brain organoids.}",
    "But scientists | didn't stop there.",
    "They began connecting | different brain organoids, | allowing them | to form {neural circuits.}",
    "These remarkable structures | are called {assembloids.}",
    "Now researchers can investigate | how human brain circuits develop, | what goes wrong | in certain brain disorders, | and why conditions | such as autism, | epilepsy and schizophrenia | affect the brain.",
    "This research could open | new possibilities | for understanding brain disorders | and developing better treatments.",
    "We may finally be able | to study parts | of the human brain | that were once | almost impossible | to investigate.",
]
LEAD = 0.06  # show a phrase this much before its first word
HOLD = 0.35  # keep the last phrase of a sentence after it ends


def plain(s: str) -> str:
    return s.replace("{", "").replace("}", "")


def main() -> None:
    nar = json.load(open(ROOT / "src" / "data" / "narration.json"))
    sents = nar["sentences"]
    assert len(sents) == len(PHRASES)
    subs = []
    for i, (s, spec) in enumerate(zip(sents, PHRASES)):
        parts = [p.strip() for p in spec.split("|")]
        words = s["words"]
        # the phrases must reproduce the sentence exactly
        assert " ".join(plain(p) for p in parts).split() == [w["w"] for w in words], f"phrase split does not match sentence {i + 1}"
        k = 0
        starts = []
        for p in parts:
            starts.append(words[k]["s"])
            k += len(plain(p).split())
        nxt = sents[i + 1]["start"] if i + 1 < len(sents) else s["end"] + 1.0
        for j, p in enumerate(parts):
            a = max(s["start"], starts[j] - LEAD)
            b = starts[j + 1] - LEAD if j + 1 < len(parts) else min(s["end"] + HOLD, nxt - 0.1)
            subs.append({"text": p, "start": round(a, 3), "end": round(b, 3), "from": round(a * FPS), "to": round(b * FPS)})
    json.dump(subs, open(ROOT / "src" / "data" / "subtitles.json", "w"), indent=1)

    def ts(t: float) -> str:
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    with open(ROOT / "subtitles_en.srt", "w") as f:
        for n, c in enumerate(subs, 1):
            f.write(f"{n}\n{ts(c['start'])} --> {ts(c['end'])}\n{plain(c['text'])}\n\n")
    print(f"{len(subs)} subtitles")


if __name__ == "__main__":
    main()
