# Scientists Are Growing Miniature Human Brains in a Lab

A 70-second documentary YouTube Short (9:16, 1080×1920, 30 fps) about brain organoids and assembloids. It uses the same 3D look as *AI Isn't the Problem* and *Hank's Last Question*. It is built with Remotion, react-three-fiber and postprocessing; everything is generated in code.

- **Shot list (sentence by sentence, with audio timestamps):** [SHOTLIST.md](SHOTLIST.md)
- **Storyboard:** [storyboard.jpg](storyboard.jpg)

## How it is timed

The narration is the master clock. `voice/process.py` trims the eleven sentence takes, then joins them with short breathing gaps (longer at scene changes). It does not change their speed. It writes `public/narration.mp3` and `src/data/narration.json`, with sentence and estimated word times. `src/timeline.ts` places every scene and cut on those times (`S`, `E`, `W`, `GAP`, `CUT`), so a new recording re-times the whole film.

```bash
python3 voice/extract.py <session transcript>   # pull the guide takes (FreeTTS, Adam HD)
python3 voice/process.py voice/raw/s{01,02,03,04,05,06,07,08,09,10,11}.mp3
```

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

## Commands

```bash
npm run studio                                 # preview in Remotion Studio
node scripts/stills.mjs out/stills 0.5 48 882  # render a few frames
npm run render                                 # full render (after storyboard approval)
```
