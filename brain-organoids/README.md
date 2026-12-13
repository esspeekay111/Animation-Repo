# Scientists Are Growing Miniature Human Brains in a Lab

A 72-second documentary YouTube Short (9:16, 1080×1920, 30 fps) about brain organoids and assembloids. It uses the same 3D look as *AI Isn't the Problem* and *Hank's Last Question*. It is built with Remotion, react-three-fiber and postprocessing; everything is generated in code.

- **Shot list (sentence by sentence, with audio timestamps):** [SHOTLIST.md](SHOTLIST.md)
- **Storyboard:** [storyboard.jpg](storyboard.jpg)
- **Final film:** `brain_organoids.mp4` (1080×1920, 30 fps, −14 LUFS) · **subtitles for upload:** [subtitles_en.srt](subtitles_en.srt) · [CREDITS.md](CREDITS.md)

## How it is timed

The narration is the master clock. `voice/process.py` trims the narration (one continuous take or eleven sentence files), splits it into the sentences, drops the in-breaths before them and joins them with short breathing gaps (longer at scene changes). It does not change their speed. It writes `public/narration.mp3` and `src/data/narration.json`, with sentence and estimated word times. `src/timeline.ts` places every scene and cut on those times (`S`, `E`, `W`, `GAP`, `CUT`), so a new recording re-times the whole film.

The narration is the creator's own recording (`voice/raw/myvoice.m4a`). It is cleaned first, then timed:

```bash
sh voice/clean.sh voice/raw/myvoice.m4a voice/raw/myvoice_clean.wav   # mono, rumble filter, noise reduction, EQ, de-esser
python3 voice/process.py voice/raw/myvoice_clean.wav                  # split into the 11 sentences, gaps, loudness, word times
python3 voice/subs.py                                                  # phrase subtitles (burned in) + subtitles_en.srt
```

(The first guide voice, FreeTTS Adam HD, is still in `voice/raw/s01…s11.mp3`.)

## Layout

| Path | What it is |
|---|---|
| `src/scenes/S1.tsx` … `S6.tsx` | The six scenes of the brief. Each file lists its shots at the top. |
| `src/components/Bio.tsx` | Cells (skin, stem, neurons, astrocytes), instanced cell swarms, growing neurons, the organoid, pulses, the culture-medium world. |
| `src/components/Brain.tsx` | The hologram brain (folds, network, pathways) and the neural space for the dive. |
| `src/components/Skin.tsx` | The skin close-up, the punch sample with its layers, and the 3D tissue cross-section. |
| `src/components/Lab.tsx` | The neuroscience lab, microscope, biosafety cabinet, dishes, pedestal, analysis wall and windows (night to sunrise). |
| `src/components/Stickman.tsx` | The scientist (rounded stickman, lab coat, blue gloves) and colleagues. |
| `src/lib/shaders.ts` | Translucent tissue shader (fresnel, cell texture, colour drift), growing-neurite shader, hologram shader. |
| `src/lib/bio.ts` | Procedural organoid shapes, neuron trees, the brain mesh, networks. |
| `src/lib/labArt.ts` | Screen drawings: typical and altered circuits, activity traces, microscope view, city view. |
| `scripts/score.py`, `scripts/mix.py` | The original score on the narration clock, and the voice-over-music mix. |

## Commands

```bash
npm run studio                                 # preview in Remotion Studio
node scripts/stills.mjs out/stills 0.5 48 882  # render a few frames
node scripts/render.mjs 270 1 up               # picture in resumable chunks (run up / down / mid workers in parallel)
sh scripts/finish.sh                           # score -> mix (music ducked under the voice) -> master -> brain_organoids.mp4
```
