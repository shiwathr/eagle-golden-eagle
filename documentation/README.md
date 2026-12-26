# EAGLE — Realistic Golden Eagle (*Aquila chrysaetos daphanea*) 3D Character

Production-ready, anatomically accurate 3D Golden Eagle character built in Blender 4.0.2 for the wildlife survival game **EAGLE** (Darjeeling Himalayan environment).

## Project Structure

```
EAGLE_GOLDEN_EAGLE/
├── blender/
│   └── golden_eagle_master.blend       # Editable master Blender file (rigged, textured, packed, 11 animations)
├── exports/
│   ├── golden_eagle.glb                # Game-ready LOD0 GLB (11,472 tris, 38 bones, 16 textures, 11 animations)
│   ├── golden_eagle_lod1.glb           # Mobile-optimized LOD1 GLB (7,289 tris, full rig & animations)
│   ├── golden_eagle_lod2.glb           # Distant flight LOD2 GLB (5,232 tris, full rig & animations)
│   ├── golden_eagle.obj                # Rest-pose Wavefront OBJ + MTL
│   └── golden_eagle.mtl
├── textures/                           # 17 PBR PNG maps (Albedo, Normal, Roughness)
├── animations/
│   └── animations_manifest.json        # Frame ranges and looping metadata for all 11 actions
├── scripts/                            # Reproducible Python pipeline
│   ├── generate_textures.py            # Generates procedural-painted PBR PNG textures
│   ├── eagle_materials.py              # Builds Principled BSDF materials
│   ├── eagle_anatomy.py                # Builds body, head, beak, eyes, booted legs, scaled toes, 8 talons
│   ├── eagle_feathers.py               # Builds wings, coverts, alula, 10 primaries, 14 secondaries, 12 rectrices
│   ├── eagle_rig.py                    # Builds 38-bone GoldenEagle_Armature & deterministic skin weights
│   ├── eagle_animations.py             # Generates all 11 flight & ground animation actions + NLA tracks
│   ├── build_golden_eagle.py           # Master build & export script
│   └── qa_verify_and_render.py         # GLB round-trip verification & multi-angle Cycles QA renders
├── renders/                            # Multi-angle QA renders (Front, Rear, Side, Top, Underside, Poses)
└── documentation/
    ├── README.md
    ├── GODOT4_IMPORT_GUIDE.md
    └── qa_metrics.json
```

## Anatomical & Artistic Specifications

- **Species**: Himalayan Golden Eagle (*Aquila chrysaetos daphanea*)
- **Scale**: Real-world meters (`1 BU = 1 m`), Wingspan `2.095 m`, Facing `-Y` in Blender (`+Z` up; exported `+Y` up, `+Z` forward in GLB).
- **Component Hierarchy (22 Mesh Objects + 1 Armature)**:
  - `Eagle_Body`: Deep keeled pectoralis chest, tapered rump, layered mantle/scapular/breast contour plumage.
  - `Eagle_Head`: *Aquila* raptor skull with prominent supraorbital brow ridges, strong neck, and layered golden-ochre nape hackles.
  - `Eagle_Beak`: Hooked dark-keratin maxilla, lower mandible (rigged to `Jaw`), and fleshy yellow cere with sculpted nostrils.
  - `Eagle_Eyes`: Amber-hazel raptor iris with radial fibers, black pupil, glossy cornea, and sculpted eyelids.
  - `Eagle_Wing_L` / `Eagle_Wing_R`: Anatomical wing arm/patagium, upperwing marginal/median/greater coverts, underwing coverts, and 3-feather alula.
  - `Eagle_Primary_Feathers_L` / `_R`: 10 individual 3D primaries (`P1–P10`) with raised rachis, asymmetric vanes, and slotted/emarginated outer wingtips (`P5–P10`).
  - `Eagle_Secondary_Feathers_L` / `_R`: 14 overlapping secondaries and tertials.
  - `Eagle_Tail_Feathers`: 12 individual overlapping rectrices fanned in a natural arch.
  - `Eagle_Leg_L` / `_R`: Booted eagle anatomy (feathered tibiotarsus and feathered tarsometatarsus down to the toes) + 4 yellow scaled toes (`Hallux`, `Inner`, `Middle`, `Outer`).
  - `Eagle_Talon_{L,R}_{Hallux,Inner,Middle,Outer}`: 8 individual curved black keratin talons.

## Animations (11 Actions)

| # | Action Name | Frames | Looping | Description |
|---|-------------|--------|---------|-------------|
| 1 | `01_Idle_Standing` | 1–60 | Yes | Upright perched stance, folded wings, subtle breathing & head micro-motion |
| 2 | `02_Head_Movement` | 1–60 | Yes | Alert raptor head tilts, slight bobbing & beak articulation |
| 3 | `03_Looking_Around` | 1–90 | Yes | Sharp 45°–48° left/right predator gaze sweeps |
| 4 | `04_Walking` | 1–48 | Yes | Bipedal raptor stride with alternating leg lift, toe curl, lateral balance |
| 5 | `05_Wing_Stretching` | 1–75 | No | Classic mantling wing extension & tail fan |
| 6 | `06_Wing_Flapping` | 1–32 | Yes | Full power flight cycle (downstroke pronation, upstroke wrist fold) |
| 7 | `07_Take_Off` | 1–48 | No | Crouch launch, explosive downstrokes, leg tuck |
| 8 | `08_Gliding` | 1–60 | Yes | Steady forward glide with slight gull-wing anhedral |
| 9 | `09_Soaring` | 1–72 | Yes | Thermal soaring with dihedral wings, slotted primary tips, wide tail fan |
| 10 | `10_Diving` | 1–48 | Yes | High-speed stoop with M-shaped swept-back wings and narrow tail |
| 11 | `11_Landing` | 1–54 | No | Vertical braking flare, cupped wings, talons thrust forward to perch |

## Rebuilding from Scratch

```bash
/usr/bin/python3 EAGLE_GOLDEN_EAGLE/scripts/generate_textures.py
blender --background --python EAGLE_GOLDEN_EAGLE/scripts/build_golden_eagle.py
blender --background --python EAGLE_GOLDEN_EAGLE/scripts/qa_verify_and_render.py
```
