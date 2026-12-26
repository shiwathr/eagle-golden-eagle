"""
Avian Armature & Deterministic Skin Weighting for EAGLE - Golden Eagle
Builds GoldenEagle_Armature with full flight, wing-folding, tail-fanning,
neck/head/jaw, and leg/toe/talon articulation, plus clean vertex weights.
"""

import math
import bpy
from mathutils import Vector


def _add_bone(edit_bones, name: str, head: tuple, tail: tuple, parent=None, roll: float = 0.0, use_connect: bool = False):
    b = edit_bones.new(name)
    b.head = Vector(head)
    b.tail = Vector(tail)
    b.roll = roll
    if parent is not None:
        b.parent = parent
        b.use_connect = use_connect
    return b


def create_armature(collection) -> bpy.types.Object:
    """Create the GoldenEagle_Armature in Rest Pose."""
    arm_data = bpy.data.armatures.new("GoldenEagle_Armature_Data")
    arm_data.display_type = "STICK"
    arm_obj = bpy.data.objects.new("GoldenEagle_Armature", arm_data)
    collection.objects.link(arm_obj)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    # Core Spine & Head
    root = _add_bone(eb, "Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.22))
    pelvis = _add_bone(eb, "Pelvis", (0.0, 0.06, 0.35), (0.0, 0.01, 0.37), parent=root)
    spine_01 = _add_bone(eb, "Spine_01", (0.0, 0.01, 0.37), (0.0, -0.07, 0.395), parent=pelvis, use_connect=True)
    chest = _add_bone(eb, "Chest", (0.0, -0.07, 0.395), (0.0, -0.17, 0.435), parent=spine_01, use_connect=True)

    neck_01 = _add_bone(eb, "Neck_01", (0.0, -0.17, 0.435), (0.0, -0.22, 0.50), parent=chest, use_connect=True)
    neck_02 = _add_bone(eb, "Neck_02", (0.0, -0.22, 0.50), (0.0, -0.25, 0.545), parent=neck_01, use_connect=True)
    head = _add_bone(eb, "Head", (0.0, -0.25, 0.545), (0.0, -0.34, 0.540), parent=neck_02, use_connect=True)
    _add_bone(eb, "Jaw", (0.0, -0.305, 0.530), (0.0, -0.370, 0.515), parent=head)

    # Tail
    tail_base = _add_bone(eb, "Tail_Base", (0.0, 0.21, 0.30), (0.0, 0.34, 0.275), parent=pelvis)
    _add_bone(eb, "Tail_Mid", (0.0, 0.34, 0.275), (0.0, 0.50, 0.245), parent=tail_base, use_connect=True)
    _add_bone(eb, "Tail_Fan_L", (0.018, 0.225, 0.295), (0.10, 0.48, 0.245), parent=tail_base)
    _add_bone(eb, "Tail_Fan_R", (-0.018, 0.225, 0.295), (-0.10, 0.48, 0.245), parent=tail_base)

    # Symmetric Wings & Legs
    for side, s in (("L", 1.0), ("R", -1.0)):
        sh = _add_bone(eb, f"Shoulder_{side}", (s * 0.055, -0.145, 0.435), (s * 0.095, -0.130, 0.435), parent=chest)
        ua = _add_bone(eb, f"UpperArm_{side}", (s * 0.095, -0.130, 0.435), (s * 0.265, -0.035, 0.445), parent=sh, use_connect=True)
        fa = _add_bone(eb, f"Forearm_{side}", (s * 0.265, -0.035, 0.445), (s * 0.495, -0.145, 0.458), parent=ua, use_connect=True)
        ha = _add_bone(eb, f"Hand_{side}", (s * 0.495, -0.145, 0.458), (s * 0.690, -0.085, 0.458), parent=fa, use_connect=True)
        _add_bone(eb, f"WingTip_{side}", (s * 0.690, -0.085, 0.458), (s * 0.980, 0.020, 0.475), parent=ha, use_connect=True)

        th = _add_bone(eb, f"Thigh_{side}", (s * 0.068, 0.025, 0.340), (s * 0.075, -0.015, 0.255), parent=pelvis)
        sh_leg = _add_bone(eb, f"Shin_{side}", (s * 0.075, -0.015, 0.255), (s * 0.085, 0.062, 0.145), parent=th, use_connect=True)
        ta = _add_bone(eb, f"Tarsus_{side}", (s * 0.085, 0.062, 0.145), (s * 0.085, 0.012, 0.022), parent=sh_leg, use_connect=True)
        ft = _add_bone(eb, f"Foot_{side}", (s * 0.085, 0.012, 0.022), (s * 0.085, -0.025, 0.016), parent=ta, use_connect=True)

        # Toes
        foot_c = Vector((s * 0.085, 0.010, 0.022))
        toes = [
            ("Hallux", 180.0, 0.052),
            ("Inner", -28.0 * s, 0.056),
            ("Middle", 0.0, 0.070),
            ("Outer", 32.0 * s, 0.054),
        ]
        for t_name, yaw_deg, t_len in toes:
            yaw = math.radians(yaw_deg)
            d = Vector((math.sin(yaw), -math.cos(yaw), 0.0)).normalized()
            t_head = foot_c + d * 0.010
            t_tail = foot_c + d * (0.010 + t_len) + Vector((0, 0, -0.007))
            _add_bone(eb, f"Toe_{t_name}_{side}", tuple(t_head), tuple(t_tail), parent=ft)

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _assign_vg(obj, bone_name: str, vert_indices: list, weight: float = 1.0):
    vg = obj.vertex_groups.get(bone_name)
    if vg is None:
        vg = obj.vertex_groups.new(name=bone_name)
    if vert_indices:
        vg.add(vert_indices, weight, "REPLACE")


def _add_vg_weight(obj, bone_name: str, vert_idx: int, weight: float):
    if weight <= 1e-4:
        return
    vg = obj.vertex_groups.get(bone_name)
    if vg is None:
        vg = obj.vertex_groups.new(name=bone_name)
    vg.add([vert_idx], weight, "ADD")


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 == edge0:
        return 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def bind_and_weight_all(arm_obj, objects_dict: dict):
    """Parent all eagle mesh objects to GoldenEagle_Armature and assign deterministic vertex weights."""
    # Ensure every mesh has Armature modifier & is parented to arm_obj
    for key, obj in objects_dict.items():
        if obj is None:
            continue
        obj.parent = arm_obj
        mod = obj.modifiers.get("Armature")
        if mod is None:
            mod = obj.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True

    # 1. Eyes -> 100% Head
    eyes = objects_dict.get("eyes")
    if eyes:
        _assign_vg(eyes, "Head", [v.index for v in eyes.data.vertices], 1.0)

    # 2. Beak -> Jaw (lower mandible) vs Head (upper beak & cere)
    beak = objects_dict.get("beak")
    if beak:
        jaw_verts, head_verts = [], []
        for v in beak.data.vertices:
            # Lower mandible sits below z=0.534 behind y=-0.370 (upper hooked tip drops below 0.525 at y<-0.370)
            if v.co.z < 0.534 and v.co.y > -0.370:
                jaw_verts.append(v.index)
            else:
                head_verts.append(v.index)
        _assign_vg(beak, "Jaw", jaw_verts, 1.0)
        _assign_vg(beak, "Head", head_verts, 1.0)

    # 3. Head -> Chest / Neck_01 / Neck_02 / Head
    head = objects_dict.get("head")
    if head:
        for v in head.data.vertices:
            z = v.co.z
            if z < 0.455:
                w_n1 = _smoothstep(0.435, 0.455, z)
                _add_vg_weight(head, "Chest", v.index, 1.0 - w_n1)
                _add_vg_weight(head, "Neck_01", v.index, w_n1)
            elif z < 0.505:
                w_n2 = _smoothstep(0.465, 0.505, z)
                _add_vg_weight(head, "Neck_01", v.index, 1.0 - w_n2)
                _add_vg_weight(head, "Neck_02", v.index, w_n2)
            elif z < 0.542 and v.co.y > -0.265:
                w_hd = _smoothstep(0.505, 0.542, z)
                _add_vg_weight(head, "Neck_02", v.index, 1.0 - w_hd)
                _add_vg_weight(head, "Head", v.index, w_hd)
            else:
                _add_vg_weight(head, "Head", v.index, 1.0)

    # 4. Body -> Tail_Base / Pelvis / Spine_01 / Chest / Neck_01
    body = objects_dict.get("body")
    if body:
        for v in body.data.vertices:
            y = v.co.y
            if y > 0.17:
                w_tb = _smoothstep(0.17, 0.23, y)
                _add_vg_weight(body, "Pelvis", v.index, 1.0 - w_tb)
                _add_vg_weight(body, "Tail_Base", v.index, w_tb)
            elif y > 0.03:
                w_pel = _smoothstep(0.03, 0.10, y)
                _add_vg_weight(body, "Spine_01", v.index, 1.0 - w_pel)
                _add_vg_weight(body, "Pelvis", v.index, w_pel)
            elif y > -0.07:
                w_sp = _smoothstep(-0.07, 0.01, y)
                _add_vg_weight(body, "Chest", v.index, 1.0 - w_sp)
                _add_vg_weight(body, "Spine_01", v.index, w_sp)
            elif y > -0.155:
                _add_vg_weight(body, "Chest", v.index, 1.0)
            else:
                w_nk = _smoothstep(-0.155, -0.185, y)
                _add_vg_weight(body, "Chest", v.index, 1.0 - w_nk)
                _add_vg_weight(body, "Neck_01", v.index, w_nk)

    # 5. Tail Feathers -> Tail_Base / Tail_Mid / Tail_Fan_L / Tail_Fan_R
    tail = objects_dict.get("tail")
    if tail:
        for v in tail.data.vertices:
            y = v.co.y
            x = v.co.x
            w_mid = _smoothstep(0.28, 0.42, y)
            w_fan = _smoothstep(0.035, 0.10, abs(x)) * w_mid
            w_center = max(0.0, 1.0 - w_fan)
            _add_vg_weight(tail, "Tail_Base", v.index, 1.0 - w_mid)
            _add_vg_weight(tail, "Tail_Mid", v.index, w_mid * w_center)
            if x >= 0:
                _add_vg_weight(tail, "Tail_Fan_L", v.index, w_fan)
            else:
                _add_vg_weight(tail, "Tail_Fan_R", v.index, w_fan)

    # 6. Wings, Primaries, Secondaries -> Shoulder / UpperArm / Forearm / Hand / WingTip
    for side, s in (("L", 1.0), ("R", -1.0)):
        for key in (f"wing_{side}", f"primaries_{side}", f"secondaries_{side}"):
            wobj = objects_dict.get(key)
            if not wobj:
                continue
            for v in wobj.data.vertices:
                ax = abs(v.co.x)
                if ax < 0.115:
                    w_ua = _smoothstep(0.085, 0.115, ax)
                    _add_vg_weight(wobj, f"Shoulder_{side}", v.index, 1.0 - w_ua)
                    _add_vg_weight(wobj, f"UpperArm_{side}", v.index, w_ua)
                elif ax < 0.265:
                    w_fa = _smoothstep(0.225, 0.275, ax)
                    _add_vg_weight(wobj, f"UpperArm_{side}", v.index, 1.0 - w_fa)
                    _add_vg_weight(wobj, f"Forearm_{side}", v.index, w_fa)
                elif ax < 0.495:
                    w_ha = _smoothstep(0.455, 0.505, ax)
                    _add_vg_weight(wobj, f"Forearm_{side}", v.index, 1.0 - w_ha)
                    _add_vg_weight(wobj, f"Hand_{side}", v.index, w_ha)
                elif ax < 0.72:
                    w_wt = _smoothstep(0.64, 0.72, ax)
                    _add_vg_weight(wobj, f"Hand_{side}", v.index, 1.0 - w_wt)
                    _add_vg_weight(wobj, f"WingTip_{side}", v.index, w_wt)
                else:
                    _add_vg_weight(wobj, f"WingTip_{side}", v.index, 1.0)

    # 7. Legs & Feet -> Thigh / Shin / Tarsus / Foot / Toes
    for side, s in (("L", 1.0), ("R", -1.0)):
        leg = objects_dict.get(f"leg_{side}")
        if leg:
            foot_c = Vector((s * 0.085, 0.010, 0.022))
            toe_dirs = {
                "Hallux": Vector((0.0, 1.0, 0.0)),
                "Inner": Vector((-s * math.sin(math.radians(28)), -math.cos(math.radians(28)), 0.0)).normalized(),
                "Middle": Vector((0.0, -1.0, 0.0)),
                "Outer": Vector((s * math.sin(math.radians(28)), -math.cos(math.radians(28)), 0.0)).normalized(),
            }
            for v in leg.data.vertices:
                z = v.co.z
                if z > 0.255:
                    w_sh = _smoothstep(0.32, 0.255, z)
                    _add_vg_weight(leg, f"Thigh_{side}", v.index, 1.0 - w_sh * 0.3)
                    _add_vg_weight(leg, f"Shin_{side}", v.index, w_sh * 0.3)
                elif z > 0.145:
                    w_ta = _smoothstep(0.18, 0.145, z)
                    _add_vg_weight(leg, f"Shin_{side}", v.index, 1.0 - w_ta)
                    _add_vg_weight(leg, f"Tarsus_{side}", v.index, w_ta)
                elif z > 0.035:
                    w_ft = _smoothstep(0.055, 0.035, z)
                    _add_vg_weight(leg, f"Tarsus_{side}", v.index, 1.0 - w_ft)
                    _add_vg_weight(leg, f"Foot_{side}", v.index, w_ft)
                else:
                    # Toe assignment by direction from foot center
                    dv = Vector((v.co.x - foot_c.x, v.co.y - foot_c.y, 0.0))
                    if dv.length < 0.016:
                        _add_vg_weight(leg, f"Foot_{side}", v.index, 1.0)
                    else:
                        dn = dv.normalized()
                        best_toe = max(toe_dirs.keys(), key=lambda tn: dn.dot(toe_dirs[tn]))
                        _add_vg_weight(leg, f"Toe_{best_toe}_{side}", v.index, 1.0)

        # 8. Individual Talons -> 100% rigid to their toe bone
        for t_name in ("Hallux", "Inner", "Middle", "Outer"):
            talon = objects_dict.get(f"talon_{side}_{t_name}")
            if talon:
                _assign_vg(talon, f"Toe_{t_name}_{side}", [v.index for v in talon.data.vertices], 1.0)
