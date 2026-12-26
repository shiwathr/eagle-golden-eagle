"""
QA Verification & Multi-Angle Render Script for EAGLE - Golden Eagle
1. Re-imports exports/golden_eagle.glb into an empty scene and verifies meshes,
   skeleton bones, materials, embedded textures, and all 11 animation actions.
2. Opens blender/golden_eagle_master.blend and renders QA views:
   - Front, Rear, Side, Top, Underside (Rest Pose)
   - Hero 3/4 Perched (01_Idle_Standing, frame 15)
   - Hero Flight Soaring (09_Soaring, frame 18)
   - Hero Wing Flapping (06_Wing_Flapping, frame 16)
"""

import os
import sys
import json
import math
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLB_PATH = os.path.join(BASE_DIR, "exports", "golden_eagle.glb")
BLEND_PATH = os.path.join(BASE_DIR, "blender", "golden_eagle_master.blend")
RENDER_DIR = os.path.join(BASE_DIR, "renders")
os.makedirs(RENDER_DIR, exist_ok=True)


def verify_glb_import() -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    armatures = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    total_verts = sum(len(m.data.vertices) for m in meshes)
    total_tris = sum(sum(max(1, len(p.vertices) - 2) for p in m.data.polygons) for m in meshes)
    bone_count = len(armatures[0].data.bones) if armatures else 0
    action_names = sorted([a.name for a in bpy.data.actions])
    mat_names = sorted([m.name for m in bpy.data.materials])
    img_count = len(bpy.data.images)

    # Bounding box check
    min_co = Vector((1e9, 1e9, 1e9))
    max_co = Vector((-1e9, -1e9, -1e9))
    for m in meshes:
        for v in m.data.vertices:
            w = m.matrix_world @ v.co
            min_co.x = min(min_co.x, w.x)
            min_co.y = min(min_co.y, w.y)
            min_co.z = min(min_co.z, w.z)
            max_co.x = max(max_co.x, w.x)
            max_co.y = max(max_co.y, w.y)
            max_co.z = max(max_co.z, w.z)

    report = {
        "glb_path": GLB_PATH,
        "glb_size_mb": round(os.path.getsize(GLB_PATH) / (1024 * 1024), 2),
        "mesh_objects": len(meshes),
        "armatures": len(armatures),
        "bones": bone_count,
        "vertices": total_verts,
        "triangles": total_tris,
        "materials": len(mat_names),
        "embedded_images": img_count,
        "actions_count": len(action_names),
        "actions": action_names,
        "dimensions_m": {
            "wingspan_x": round(max_co.x - min_co.x, 3),
            "length_y": round(max_co.y - min_co.y, 3),
            "height_z": round(max_co.z - min_co.z, 3),
        },
        "symmetry_x_diff_m": round(abs(abs(max_co.x) - abs(min_co.x)), 4),
    }
    print("GLB_QA_REPORT:", json.dumps(report, indent=2))
    return report


def _setup_studio_lighting_and_camera(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 960
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"

    # Neutral bright Himalayan sky ambient
    world = bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.55, 0.62, 0.72, 1.0)
        bg.inputs["Strength"].default_value = 1.1

    # Key sun light
    sun_data = bpy.data.lights.new("QA_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_obj = bpy.data.objects.new("QA_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(45), math.radians(15), math.radians(-35))
    scene.collection.objects.link(sun_obj)

    # Rim / fill light from below-front
    fill_data = bpy.data.lights.new("QA_Fill", type="AREA")
    fill_data.energy = 60.0
    fill_data.size = 3.0
    fill_obj = bpy.data.objects.new("QA_Fill", fill_data)
    fill_obj.location = (1.5, -2.0, -0.5)
    fill_obj.rotation_euler = (math.radians(110), 0.0, math.radians(35))
    scene.collection.objects.link(fill_obj)

    cam_data = bpy.data.cameras.new("QA_Camera")
    cam_data.lens = 45.0
    cam_obj = bpy.data.objects.new("QA_Camera", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def _aim_camera(cam_obj, loc: tuple, target: tuple):
    cam_obj.location = Vector(loc)
    direction = Vector(target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render_qa_views():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    scene = bpy.context.scene
    cam_obj = _setup_studio_lighting_and_camera(scene)
    arm_obj = bpy.data.objects.get("GoldenEagle_Armature")

    center = (0.0, 0.02, 0.36)
    views = [
        ("qa_01_front.png",     (0.0, -2.55, 0.42), center),
        ("qa_02_rear.png",      (0.0,  2.55, 0.42), center),
        ("qa_03_side.png",      (2.40, -0.05, 0.38), center),
        ("qa_04_top.png",       (0.0,  0.02, 2.75), center),
        ("qa_05_underside.png", (0.0, -0.35, -1.95), center),
    ]
    for fname, loc, tgt in views:
        _aim_camera(cam_obj, loc, tgt)
        scene.render.filepath = os.path.join(RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)

    # Render 3 key animation poses
    if arm_obj:
        # Disable NLA evaluation briefly to preview individual actions cleanly
        for track in arm_obj.animation_data.nla_tracks:
            track.mute = True

        pose_renders = [
            ("qa_06_idle_perched.png",  "01_Idle_Standing",  15, (0.85, -1.15, 0.58), (0.0, -0.06, 0.35)),
            ("qa_07_soaring.png",       "09_Soaring",        18, (1.45, -1.95, 1.05), (0.0,  0.00, 0.45)),
            ("qa_08_flapping.png",      "06_Wing_Flapping",  16, (1.65, -1.75, 0.80), (0.0,  0.00, 0.42)),
        ]
        for fname, act_name, frame, loc, tgt in pose_renders:
            act = bpy.data.actions.get(act_name)
            if act:
                arm_obj.animation_data.action = act
                scene.frame_set(frame)
                _aim_camera(cam_obj, loc, tgt)
                scene.render.filepath = os.path.join(RENDER_DIR, fname)
                bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    report = verify_glb_import()
    with open(os.path.join(BASE_DIR, "documentation", "qa_metrics.json"), "w") as f:
        json.dump(report, f, indent=2)
    render_qa_views()
