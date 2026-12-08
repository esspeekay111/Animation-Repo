# Human vs AI: Hank's Last Question

A 60-second vertical (1080×1920, 30 fps, 1800 frames) 3D animated YouTube Short, built entirely in code with
[Remotion](https://www.remotion.dev/) and react-three-fiber. The audio is voice-over only: no music and no sound effects.

**The story:** Hank competes against an AI, and the loser gets fired. The AI wins a speed-reading round and a
calculation round, and Hank is fired. At the door he asks one last question: what caused yesterday's hospital
alert outage, and how did the team fix it? The AI is not stupid. It simply has no access to the internal incident
records. Hank handled that incident himself, so he wins, is promoted to Head of AI Operations, and gets the AI as his
assistant. The incident, the dashboard and the company are fictional, and no patient information is shown.

## Commands

```bash
npm install                 # once
npm run studio              # live preview / scrubbing in Remotion Studio
npm run preview             # quick half-resolution render  -> out/preview.mp4
npm run render              # full 1080x1920 render         -> out/hanks_last_question.mp4
npm run master              # audio to -14 LUFS / -1 dBTP    -> out/hanks_last_question_final.mp4
npm run stills -- 100 870   # PNG stills of chosen frames    -> out/stills/
npm run typecheck
```

On a machine without a GPU, Remotion uses SwiftShader (`swangle`), so no extra setup is needed. Two environment
variables are optional:
- `REMOTION_BROWSER` points to a specific Chrome Headless Shell.
- `REMOTION_CONCURRENCY` sets the number of parallel browser tabs (default 2).

Voices: the 28 lines are in `voice/lines.json`. The raw TTS clips in `voice/raw/` are processed with
`python3 voice/process.py`, which does the following:
- trims and tightens pauses
- time-stretches each clip with pitch and formants preserved
- adds the robot voice treatment
- normalises loudness
- writes `public/audio/*.mp3` and the per-frame mouth/word data in `src/data/voice.json`

You need `ffmpeg` (built with rubberband) and `numpy`.

## How it fits together

| Path | What it is |
| --- | --- |
| `src/timeline.ts` | The single clock. Each line's start frame is derived from its measured clip length, so audio, lip sync, subtitles, animation and cameras all share the same numbers. |
| `src/Video.tsx` | Root composition. It loads the fonts, switches between the six scenes inside one `ThreeCanvas`, draws the 2D overlays, places the 28 voice clips, and handles the final freeze frame. |
| `src/scenes/Scene1.tsx` … `Scene6.tsx` | One component per scene. Each describes its characters' poses and faces, props, screen contents, lighting mood and camera shots for every frame. |
| `src/scenes/cast.ts`, `beats.ts` | Shared staging (seats, stage marks, gestures, walk cycle, lighting moods) and story beats (split screens, big texts, freeze). |
| `src/components/Humanoid.tsx` | Hank and the Evaluator: one rigged cartoon human with two looks, plus an expressive face (blinks, lip sync, brows, sweat). |
| `src/components/Robot.tsx` | The AI: a white and blue robot with a visor whose glowing eyes change mode (normal, loading, scan, confused, happy, angry). It has an antenna and a "?" sprite. |
| `src/components/Office.tsx` | The meeting room: windows onto the skyline, exit door, presentation screen, competition desks, executive desk, plants and mood lighting. |
| `src/components/Props.tsx` | Laptop, burger, giant report, flying pages, calculator, batteries, termination letter, mug, confetti. |
| `src/components/CameraRig.tsx` | Camera per shot, and the split-screen renderer (two cameras, scissor viewports). |
| `src/components/Overlays.tsx` | Subtitles (white, black outline, yellow keywords), big pop texts, split-screen frame, dip to black, flashes, THE END. |
| `src/lib/textures.ts` | Canvas-drawn screens: the challenge slides, the fictional incident dashboard, the laptop screens (including ACCESS DENIED), and printed props. |
| `src/lib/rig.ts`, `anim.ts` | Pose and face model, keyframes, envelopes, and the shot helpers. |
