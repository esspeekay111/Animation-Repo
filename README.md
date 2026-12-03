# Alien Village — procedural 3D animated world (Blender / Cycles)

A cute alien girl ("Zuri") and her peaceful alien village, built **100% from
code** with Blender 5 (`bpy` Python module) and rendered with Cycles. No
external models or textures are used: every character part, prop, material and
set is generated procedurally, so everything shares one consistent look.

## What's inside

| Path | What it builds |
|---|---|
| `alienverse/lib/sdf.py` | Tiny signed-distance-field modeller (smooth-blended capsules/ellipsoids → marching cubes) |
| `alienverse/lib/skeleton.py` | Forward-kinematics skeleton, two-bone IK arms, hand gestures, pose library |
| `alienverse/lib/character.py` | The character: lime skin, glossy eyes, antennae, magenta bob + buns, crop top with blue trim, denim shorts with frill, chunky sneakers, bead bracelets; villager colour variants |
| `alienverse/lib/accessories.py` | Straw hat, goggles, sunglasses, backpack, tool belt, wrench, flask, vegetable basket |
| `alienverse/lib/props.py` | Mushroom houses, trees with leaves, bushes, grass, flowers, fences, cobbled paths, stone ledges, signs, clouds, towers |
| `alienverse/lib/market.py` | Market stalls with striped awnings, crates of fruit, baskets, bunting, pavilion |
| `alienverse/lib/structures.py` | Corn field, red barn, windmill, school, playground, palm trees, beach umbrella, ocean, futuristic towers, flying cars |
| `alienverse/lib/interiors.py` | Garage (pegboard, workbench, tool carts, energy ring) and lab (benches, holo-screens, glowing tubes) |
| `alienverse/scenes/sNN_*.py` | The 10 shots: village street, market, home, farm, school, park, beach, futuristic city, garage, science lab |
| `alienverse/scenes/turnaround.py` | Character turnaround sheet (front / side / back) + face close-up |

## Running

```bash
pip install bpy==5.1.2 scikit-image
```

```bash
python3 alienverse/scenes/s01_village_street.py --out renders
```

Add `--preview` for a fast half-resolution test render. Each scene builds in
~1–2 minutes and renders a 1920×1080 still on CPU in roughly 5–15 minutes.
Run one render at a time on machines with ≤16 GB RAM.

Environment overrides: `ALIEN_EXPOSURE` (default `-0.2`), `ALIEN_VIEW`
(`AgX`/`Standard`), `ALIEN_LOOK`.

## Poses

Poses live in `skeleton.POSES`. Arms use IK targets relative to a bone, e.g.

```python
"ik_R": dict(target=("head", (0.17, -0.12, 0.02)), hand_dir=(0.15, 0.1, 1.0), palm=(0, -1, 0.1))
```

so new poses are quick to author. Hands use named gestures (`relaxed`, `peace`,
`grip`, `hold`, `fist`, `point`, `chin`, `open`).
