"""
Master Build Script for EAGLE - Golden Eagle (Aquila chrysaetos daphanea)
Run with:
  blender --background --python /home/antigravity/EAGLE_GOLDEN_EAGLE/scripts/build_golden_eagle.py
"""

import os
import sys
import json
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import eagle_materials
import eagle_anatomy
import eagle_feathers
import eagle_rig
import eagle_animations


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_glb(filepath: str):
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=False,
        export_animations=True,
        export_nla_strips=True,
        export_nla_strips_merged_animation_name="",
        export_animation_mode="NLA_TRACKS",
        export_skins=True,
        export_all_influences=False,
        export_def_bones=False,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_yup=True,
    )


def export_obj(filepath: str):
    bpy.ops.wm.obj_export(
        filepath=filepath,
        export_selected_objects=False,
        export_uv=True,
        export_normals=True,
        export_materials=True,
        path_mode="COPY",
    )


def apply_decimate_lod(objects_dict: dict, ratio: float):
    """Apply non-destructive then baked Decimate modifier for LOD1/LOD2 while preserving UVs & weights."""
    for key, obj in objects_dict.items():
        if obj is None or obj.type != "MESH":
            continue
        # Skip eyes & talons from heavy decimation so silhouette stays crisp
        if key in ("eyes",) or key.startswith("talon_"):
            continue
        mod = obj.modifiers.new(name="LOD_Decimate", type="DECIMATE")
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)


def build_all():
    clear_scene()

    scene = bpy.context.scene
    root_col = scene.collection

    col_rig = bpy.data.collections.new("GoldenEagle_Rig")
    col_body = bpy.data.collections.new("GoldenEagle_Body")
    col_wings = bpy.data.collections.new("GoldenEagle_Wings")
    col_legs = bpy.data.collections.new("GoldenEagle_Legs_Talons")
    for c in (col_rig, col_body, col_wings, col_legs):
        root_col.children.link(c)

    # 1. Materials
    mats = eagle_materials.create_all_materials()

    # 2. Anatomy & Plumage Objects
    objs = {}
    objs["body"] = eagle_anatomy.build_body(col_body, mats)
    objs["head"] = eagle_anatomy.build_head(col_body, mats)
    objs["beak"] = eagle_anatomy.build_beak(col_body, mats)
    objs["eyes"] = eagle_anatomy.build_eyes(col_body, mats)

    for side, s in (("L", 1.0), ("R", -1.0)):
        objs[f"wing_{side}"] = eagle_feathers.build_wing_structure(side, s, col_wings, mats)
        objs[f"primaries_{side}"] = eagle_feathers.build_primary_feathers(side, s, col_wings, mats)
        objs[f"secondaries_{side}"] = eagle_feathers.build_secondary_feathers(side, s, col_wings, mats)

    objs["tail"] = eagle_feathers.build_tail_feathers(col_body, mats)

    for side, s in (("L", 1.0), ("R", -1.0)):
        leg_obj, toe_tips = eagle_anatomy.build_leg_and_foot(side, s, col_legs, mats)
        objs[f"leg_{side}"] = leg_obj
        talon_lengths = {"Hallux": 0.036, "Inner": 0.034, "Middle": 0.030, "Outer": 0.026}
        for t_name, (tip_pos, dir_vec, rad) in toe_tips.items():
            objs[f"talon_{side}_{t_name}"] = eagle_anatomy.build_individual_talon(
                f"Eagle_Talon_{side}_{t_name}",
                tip_pos, dir_vec, rad, talon_lengths[t_name],
                col_legs, mats,
            )

    # 3. Rig & Vertex Weights
    arm_obj = eagle_rig.create_armature(col_rig)
    eagle_rig.bind_and_weight_all(arm_obj, objs)

    # 4. Animations (11 actions + NLA tracks)
    actions = eagle_animations.create_all_animations(arm_obj)

    # Save animation manifest
    anim_manifest = {
        "character": "Golden Eagle (Aquila chrysaetos daphanea)",
        "fps": scene.render.fps,
        "actions": [
            {
                "name": a.name,
                "frame_start": int(a.frame_range[0]),
                "frame_end": int(a.frame_range[1]),
                "looping": a.name not in ("05_Wing_Stretching", "07_Take_Off", "11_Landing"),
            }
            for a in actions
        ],
    }
    with open(os.path.join(BASE_DIR, "animations", "animations_manifest.json"), "w") as f:
        json.dump(anim_manifest, f, indent=2)

    # 5. Stats for LOD0
    total_verts = sum(len(o.data.vertices) for o in objs.values() if o)
    total_polys = sum(len(o.data.polygons) for o in objs.values() if o)
    total_tris = sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in objs.values() if o)
    print(f"LOD0 Stats -> Objects: {len(objs)}, Bones: {len(arm_obj.data.bones)}, Verts: {total_verts}, Polys: {total_polys}, Tris: {total_tris}, Actions: {len(actions)}")

    # 6. Pack images & Save Master .blend
    bpy.ops.file.pack_all()
    blend_path = os.path.join(BASE_DIR, "blender", "golden_eagle_master.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("Saved master blend:", blend_path)

    # 7. Export LOD0 GLB & OBJ
    glb_path = os.path.join(BASE_DIR, "exports", "golden_eagle.glb")
    export_glb(glb_path)
    print("Exported LOD0 GLB:", glb_path)

    obj_path = os.path.join(BASE_DIR, "exports", "golden_eagle.obj")
    export_obj(obj_path)
    print("Exported OBJ:", obj_path)

    # 8. Export LOD1 (~50% tris) & LOD2 (~25% tris)
    apply_decimate_lod(objs, 0.50)
    lod1_tris = sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in objs.values() if o)
    lod1_path = os.path.join(BASE_DIR, "exports", "golden_eagle_lod1.glb")
    export_glb(lod1_path)
    print(f"Exported LOD1 GLB ({lod1_tris} tris):", lod1_path)

    apply_decimate_lod(objs, 0.50)  # 0.5 * 0.5 = 0.25 of original
    lod2_tris = sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in objs.values() if o)
    lod2_path = os.path.join(BASE_DIR, "exports", "golden_eagle_lod2.glb")
    export_glb(lod2_path)
    print(f"Exported LOD2 GLB ({lod2_tris} tris):", lod2_path)


if __name__ == "__main__":
    build_all()
