# Recording the narration

The video is currently timed to a temporary guide voice. When you record your own narration, every scene, cut and
camera move re-times itself to your voice automatically. You don't need to match the guide's timing.

## What to record

Read the script exactly as written, in one continuous take. Leave a short natural pause (about half a second)
between sentences.

1. For years, people have feared artificial intelligence.
2. They worry that AI will take away their jobs, make humans more dangerous, and eventually become a threat to humanity itself.
3. But what if we're focusing too much on what AI could destroy, instead of what it could create?
4. Think about it.
5. AI can help doctors detect diseases earlier, help scientists discover new medicines, improve education, make transportation smarter, and solve problems that once seemed impossible.
6. Yes, AI comes with serious risks.
7. It can be misused, and it must be developed responsibly.
8. But stopping progress isn't necessarily the solution.
9. Instead, we need to understand this technology, build proper safeguards, and use it for the benefit of humanity.
10. Because AI doesn't have to be humanity's replacement.
11. It could become humanity's most powerful tool.
12. The future isn't about humans versus AI.
13. It's about what humans can achieve with AI.

You can also send 13 separate files, one per sentence, named `s01` to `s13`.

## Tips

- A natural documentary pace lands around 55–62 seconds for the script. The finished video adds about 6 seconds
  (opening shot and end title).
- Record in a quiet, soft-furnished room, 15–20 cm from the microphone, slightly off-axis to avoid pops.
- WAV (48 kHz) is ideal. MP3 or M4A also works.
- Don't add music or effects; the video is voice-only.

## Swapping it in (for whoever runs the project)

```bash
python3 voice/process.py voice/raw/narration.wav     # or: voice/raw/s01.wav ... s13.wav
npm run render && npm run master
```
