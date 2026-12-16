# The Civilization Inside Your Mouse — script (draft 2 for approval)

YouTube Short · 9:16 · about 60 s · photoreal environments (Blender Cycles)
**No narrator.** The miniatures talk to each other, and every line of the story and the science is theirs.

**Cast**
- **Volt** (orange): Communication leader. Calm and deadpan; he runs the loudspeakers and gets the last word.
- **Lumo** (blue): Sensor leader. Sharp-eyed and quick.
- **Zippy** (yellow): Illumination leader. Bright and fast-talking.
- **Cortex** (green): Processing leader. Precise.
- **Bloop** (red): Click leader. Nervous.
- **Workers:** short call-backs from the crowd, in small voices with each department's colour.

**The science is real.** It's all said in their own words:
1. An LED lights the desk at a low angle, so tiny bumps cast shadows.
2. A tiny camera photographs the desk thousands of times a second.
3. A processor compares each picture with the one before to measure movement.
4. A metal microswitch snaps shut when you click, and the computer decides whether two clicks were a double-click.
5. The controller sends movement and click reports to the computer hundreds of times a second.

---

### Scene 1: Hidden civilization (0:00–0:09)
*The camera dives through the seam of an ordinary mouse on a desk. Wide reveal: a vast circuit-board city with all five departments and hundreds of workers. A human fingertip lands on the shell, and a ripple of tiny movements runs through the whole city.*

**VOLT** *(on the loudspeakers)*: Hand on the mouse! All departments, positions!
**WORKERS** *(everywhere)*: Positions! Positions!

### Scene 2: Sensor and Illumination (0:09–0:20)
*Zippy's yellow workers fire up the LED; Lumo's blue workers crowd the optical sensor.*

**ZIPPY:** Light on! Keep it low, so every bump on that desk throws a shadow!
**LUMO:** Camera rolling: thousands of pictures every second! Wood grain… a crumb… next picture!
**BLUE WORKER:** Pictures going to Processing!

### Scene 3: Processing (0:20–0:31)
*Cortex's huge green department: tiers of glowing workstations, with pictures sliding from screen to screen.*

**CORTEX:** Compare it with the last picture. Where did the pattern go?
**GREEN WORKERS:** Three pixels left! One pixel up!
**CORTEX:** Then that's how far we moved. Volt, move the cursor!

### Scene 4: Click (0:31–0:41)
*Bloop's red workers surround the left microswitch. The finger presses, and the metal spring snaps shut.*

**RED WORKER:** Switch closed!
**BLOOP:** CLICK! Click confirmed! Wait, was that a double-click?! Somebody tell me!
**VOLT:** Not our job, Bloop. The computer decides that.

### Scene 5: Communication (0:41–0:50)
*Volt's orange control room at the controller chip and the USB connector; data packets stream down the cable.*

**VOLT:** Movement, clicks, pack it all into one report and down the cable. Hundreds of times a second, people!
**ORANGE WORKERS:** Report sent! Report sent! Report sent!

### Scene 6: Final chaos (0:50–1:00)
*The human shakes the mouse wildly. All five departments explode into action: pictures blur past, the light strains, screens overflow, switches rattle, and workers sprint between stations with antennae whipping.*

**LUMO:** Pictures changing too fast!
**ZIPPY:** Hold that light!
**CORTEX:** Recalculating!
**BLOOP:** Are we under attack?!
**VOLT** *(calm, sipping something)*: Relax, everyone. He just lost the cursor again.

---

**Length:** about 160 words of dialogue in quick exchanges, which leaves room for the reveal, the click and the chaos.
**Voices:** six distinct voices: the five leaders plus a small, sped-up worker chorus per department. The voices are guide voices unless you'd like to cast or record them yourself.
**On-screen text:** subtitles, colour-coded by speaker, unless you'd prefer none.

---

### Revision: real-time pacing (the hand drives everything)

Every department now reacts to what the hand is doing, second by second (`blender/inputs.py`); picture, packets and sound all follow the same timeline.

| When | The hand | Inside |
|---|---|---|
| 0:01.9 | lands on the mouse | the whole city sprints to its stations ("Positions!") |
| 0:09.1 | rests | Zippy throws the light switch |
| 0:13.3 | starts gliding the mouse | new pictures only while the desk moves; belt, runners and processing speed up with it |
| 0:25.2 | jinks left and up | "Three pixels left! One pixel up!" |
| 0:31.5 | stops on target | pictures freeze, the cable goes quiet |
| 0:32.95 | clicks | the post slams the switch; the click team hops, antennae snap, alarm flashes |
| 0:36.1 | clicks again | the double-click Bloop asks about |
| 0:42.4 | moves on | reports start flowing down the cable again |
| 0:54.2 | whips the mouse in circles | pictures blur past, everyone works flat out; Bloop's team gets more frantic with each of six rapid clicks |
| 1:01.15 | stops dead | everything settles within half a second; Volt sips |

New exterior cutaways show the cause each time: the hand landing, starting to glide, pressing the button, shaking the mouse, and stopping. Dialogue lines no longer overlap, and every line has room to land. Running time: 67.6 s.

---

### Revision: cinematic hook, natural voice cast, audio upgrade

**New opening (0:00–0:12.6)**
*A real mouse on a desk; the camera drifts in until the black plastic fills the frame, then dives in past the scroll wheel to reveal a busy city at work.*

**NARRATOR** *(warm documentary storyteller, opening only)*: What if your computer mouse… had a living civilization hidden inside it?

*The "sky" lifts and slams down: the first click hits like an earthquake. The floor shakes, a third of the creatures tumble, the rest brace or grab on, dust flies, warning lamps flash, loose kit rattles, every antenna quivers.*

**BLOOP** *(panicking)*: Incoming click! Everybody… hold on!
*The button springs back up; the aftershock knocks a worker flat on his back.*
**RED WORKER** *(staring up)*: Why is the sky falling?!
**VOLT** *(supervisor)*: It's just the human! Get back to work!

*…and the original story continues with Volt on the PA: "Hand on the mouse! All departments… positions!"*

**New lines in the chaos**
**VOLT** *(on the PA, heard through the shell as the hand whips the mouse around)*: Everybody, keep working!
**ZIPPY**: Hold that light! Ugh… I preferred working in a stationary building!
**CORTEX**: Comparing surface patterns… recalculating displacement!

**Cast (one natural voice per character, no pitch shifting)**
| Character | Voice |
|---|---|
| Narrator | Daniel HD (en-GB), warm, medium-low |
| Volt | Adam HD (en-US), medium-low, authoritative |
| Cortex | Echo HD (en-US), deep-medium, precise |
| Lumo | Brian Multilingual (en-US), medium, calm, technical |
| Bloop | Andrew Multilingual (en-US), medium-high, expressive |
| Zippy | Nova HD (en-US), bright, energetic |
| Red worker (sky) | Ana (en-US), small and young |
| Red worker (switch) | Roger (en-US) |
| Worker crowds | Emma + Andrew, layered as a group |

**Audio**: cinematic electronic score (mysterious opening, boom on the first click, comic stings, driving beats, tape-stop on the dead stop); dialogue edited and levelled (-18 LUFS, narrator -17), music and effects ducked under every line; master -14 LUFS. Running time: 83 s.
