# AI Isn't the Problem — It's the Solution

A vertical (1080×1920, 30 fps, about 64 s) 3D documentary-style YouTube Short, built entirely in code with
[Remotion](https://www.remotion.dev/), react-three-fiber and `postprocessing`. There is a single narrator; there is no
dialogue, no music, no sound effects and no subtitles. The only on-screen text is the end title, HUMANITY + AI = A MORE
POWERFUL FUTURE.

The video is currently timed to a **temporary guide narration** (a text-to-speech voice). See
[voice/RECORDING_GUIDE.md](voice/RECORDING_GUIDE.md) to record the real one. Every scene, cut and camera move re-times
itself to the recording.

## Commands

```bash
npm install
npm run studio              # live preview in Remotion Studio
npm run preview             # half-resolution render       -> out/preview.mp4
npm run render              # full 1080x1920 render         -> out/ai_solution.mp4
npm run master              # loudness -14 LUFS + yuv420p   -> out/ai_solution_final.mp4
npm run stills -- 120 900   # PNG stills of chosen frames   -> out/stills/
```

Swapping in a new narration (one continuous take, or `s01` to `s13`):

```bash
python3 voice/process.py voice/raw/narration.wav
npm run render && npm run master
```

`voice/process.py` does the following:
- finds the 13 sentences
- keeps short breathing gaps at scene changes
- estimates word timings
- writes `public/narration.mp3` and `src/data/narration.json`

It needs `ffmpeg` and `numpy`. Rendering works without a GPU (SwiftShader).

## Story and structure

| Scene | Narration | Picture |
| --- | --- | --- |
| 1 | For years, people have feared artificial intelligence. | A lone human in a dark city; a giant AI powers up behind him; the camera moves to his frightened face. |
| 2 | They worry that AI will take away their jobs, … | His tasks fly to a faster AI and his desk empties. A reckless user spreads red corrupted code. A giant AI looms over a flickering city while people look up. |
| 3 | But what if … instead of what it could create? / Think about it. | He stands before a screen of destruction. On a 180° orbit a wave of light turns the city bright. An idea glows above his palm. |
| 4 | AI can help doctors … impossible. | Doctor and AI find a spot on a body scan; scientists discover a medicine; the AI tutor helps a student; smart traffic around an AI hub; a holographic globe heals from red to green. |
| 5 | Yes, AI comes with serious risks … responsibly. | Risks for privacy, cyber threats, bias and misuse turn red on a giant interface; the human activates security; barriers lock and everything turns safe. |
| 6 | But stopping progress … benefit of humanity. | His hand pulls back from the emergency stop; engineers study the AI's data; a safety shield locks around an AI core; the camera pulls back to reveal the bright lab. |
| 7 | Because AI doesn't have to be … achieve with AI. | Sunrise rooftop: the AI steps from in front of him to his side; he drives a hologram while the AI assists; glimpses of the future; a pull-back to the city and the end title. |

| Path | What it is |
| --- | --- |
| `src/timeline.ts` | The single clock: scene ranges and word anchors (`S`, `E`, `W`, `GAP`) come from `src/data/narration.json`. |
| `src/scenes/Scene1.tsx` … `Scene7.tsx` | One component per scene: choreography, cameras, lighting and effects. |
| `src/components/Stickman.tsx` | The human: a rounded stickman with a white spherical head and expressive eyes and brows. Supporting characters use the same rig with outfits (doctor, scientist, student, engineer). |
| `src/components/Android.tsx` | The AI: a metallic humanoid with glowing blue energy lines and digital eyes (cold in the fear scenes, warm later). |
| `src/components/City.tsx` | Procedural city that morphs from night to day and sunrise, with an optional threat tint, flickering lights, greenery, traffic and the AI hub. |
| `src/components/Sets.tsx`, `Holo.tsx` | Interior kit; holograms, particles, volumetric light shafts, rings and the sky. |
| `src/components/PostFX.tsx` | Depth of field, bloom, ACES tone mapping, vignette and grain. |
| `src/lib/holoArt.ts` | The hologram artwork (icons only, no words). |
