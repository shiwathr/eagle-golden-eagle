# Godot 4 Import & Integration Guide — Golden Eagle (`EAGLE`)

## 1. Importing the GLB Assets

1. Copy `exports/golden_eagle.glb` (and optionally `golden_eagle_lod1.glb`, `golden_eagle_lod2.glb`) into your Godot 4 project, e.g. `res://characters/golden_eagle/`.
2. Select `golden_eagle.glb` in the **FileSystem** dock and open the **Import** tab:
   - **Root Type**: `CharacterBody3D` (or `Node3D` wrapped inside your Eagle controller scene).
   - **Meshes -> Ensure Tangents**: Enabled (for normal-mapped feathers & scales).
   - **Animation -> FPS**: `24` (matches Blender source).
   - **Animation -> Import**: Enabled. All 11 NLA tracks (`01_Idle_Standing` through `11_Landing`) are imported into the `AnimationPlayer` automatically.
3. Click **Reimport**.

## 2. Setting Loop Modes in Godot 4

In the **Advanced Import Settings** dialog (double-click `golden_eagle.glb`):
- Set **Loop Mode = Linear** for:
  - `01_Idle_Standing`
  - `02_Head_Movement`
  - `03_Looking_Around`
  - `04_Walking`
  - `06_Wing_Flapping`
  - `08_Gliding`
  - `09_Soaring`
  - `10_Diving`
- Keep **Loop Mode = None** for:
  - `05_Wing_Stretching`
  - `07_Take_Off`
  - `11_Landing`

## 3. Mobile Performance & LOD Configuration

- **LOD0 (`golden_eagle.glb`)**: 11,472 triangles — ideal as the flagship playable character on mobile (10k–15k tri budget).
- **LOD1 (`golden_eagle_lod1.glb`)**: 7,289 triangles — recommended for `visibility_range_begin = 18.0` m.
- **LOD2 (`golden_eagle_lod2.glb`)**: 5,232 triangles — recommended for `visibility_range_begin = 45.0` m.
- **Materials**: 9 shared PBR materials (`Mat_Eagle_Body`, `Mat_Eagle_Nape`, `Mat_Eagle_Flight`, `Mat_Eagle_Beak`, `Mat_Eagle_Cere`, `Mat_Eagle_Leg_Scales`, `Mat_Eagle_Talons`, `Mat_Eagle_Eye_Amber`, `Mat_Eagle_Eyelid`). On mobile (`Mobile` renderer), enable VRAM compression (`VRAM Compressed` / ETC2 / ASTC) on the embedded textures in Godot's import settings to reduce GPU memory footprint.

## 4. Recommended `AnimationTree` State Machine

- **Grounded States**: `01_Idle_Standing` <-> `04_Walking` (plus one-shots `02_Head_Movement`, `03_Looking_Around`, `05_Wing_Stretching`).
- **Take-Off Transition**: `01_Idle_Standing` -> `07_Take_Off` -> `06_Wing_Flapping`.
- **Flight BlendSpace**: Blend between `06_Wing_Flapping`, `08_Gliding`, `09_Soaring`, and `10_Diving` based on airspeed, pitch angle, and vertical climb rate.
- **Landing Transition**: Flight -> `11_Landing` -> `01_Idle_Standing`.
