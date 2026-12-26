"""
Animation Suite for EAGLE - Golden Eagle (Aquila chrysaetos daphanea)
Creates all 11 required animation actions and pushes them to NLA tracks
for multi-animation GLB & Godot 4 export:
  01_Idle_Standing
  02_Head_Movement
  03_Looking_Around
  04_Walking
  05_Wing_Stretching
  06_Wing_Flapping
  07_Take_Off
  08_Gliding
  09_Soaring
  10_Diving
  11_Landing
"""

import math
import bpy
from mathutils import Euler, Vector


def _set_world_rot(arm_obj, bone_name: str, rx_deg: float = 0.0, ry_deg: float = 0.0, rz_deg: float = 0.0):
    """Apply an armature/world-space XYZ Euler rotation to a pose bone."""
    pbone = arm_obj.pose.bones.get(bone_name)
    if pbone is None:
        return
    pbone.rotation_mode = "QUATERNION"
    m_rest = pbone.bone.matrix_local.to_3x3()
    r_world = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    r_local = m_rest.inverted() @ r_world @ m_rest
    pbone.rotation_quaternion = r_local.to_quaternion()


def _set_world_loc(arm_obj, bone_name: str, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0):
    """Apply an armature/world-space translation to a pose bone (typically Pelvis/Root)."""
    pbone = arm_obj.pose.bones.get(bone_name)
    if pbone is None:
        return
    m_rest = pbone.bone.matrix_local.to_3x3()
    pbone.location = m_rest.inverted() @ Vector((dx, dy, dz))


def _reset_pose(arm_obj):
    for pbone in arm_obj.pose.bones:
        pbone.rotation_mode = "QUATERNION"
        pbone.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pbone.location = (0.0, 0.0, 0.0)
        pbone.scale = (1.0, 1.0, 1.0)


def _key_all_bones(arm_obj, frame: int):
    for pbone in arm_obj.pose.bones:
        pbone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        if pbone.name in ("Root", "Pelvis"):
            pbone.keyframe_insert(data_path="location", frame=frame)


def _apply_folded_wings(arm_obj, fold_amount: float = 1.0):
    """Fold both wings neatly against the body flanks for perched/standing/walking poses."""
    for side, s in (("L", 1.0), ("R", -1.0)):
        _set_world_rot(arm_obj, f"Shoulder_{side}", rx_deg=10 * fold_amount, ry_deg=s * 22 * fold_amount, rz_deg=s * 28 * fold_amount)
        _set_world_rot(arm_obj, f"UpperArm_{side}", rx_deg=12 * fold_amount, ry_deg=s * 36 * fold_amount, rz_deg=s * 58 * fold_amount)
        _set_world_rot(arm_obj, f"Forearm_{side}", rx_deg=-6 * fold_amount, ry_deg=-s * 14 * fold_amount, rz_deg=-s * 88 * fold_amount)
        _set_world_rot(arm_obj, f"Hand_{side}", rx_deg=4 * fold_amount, ry_deg=s * 14 * fold_amount, rz_deg=s * 82 * fold_amount)
        _set_world_rot(arm_obj, f"WingTip_{side}", rx_deg=0, ry_deg=s * 8 * fold_amount, rz_deg=s * 24 * fold_amount)


def _apply_perched_posture(arm_obj, pitch_up_deg: float = 22.0, breathe: float = 0.0):
    """Upright perched Golden Eagle posture with folded wings and tail angled down."""
    _set_world_loc(arm_obj, "Pelvis", 0.0, 0.0, 0.015 + breathe * 0.004)
    _set_world_rot(arm_obj, "Pelvis", rx_deg=-pitch_up_deg)
    _set_world_rot(arm_obj, "Spine_01", rx_deg=-6.0 + breathe * 1.5)
    _set_world_rot(arm_obj, "Chest", rx_deg=-4.0 + breathe * 2.0)
    _set_world_rot(arm_obj, "Neck_01", rx_deg=12.0 - breathe * 1.0)
    _set_world_rot(arm_obj, "Neck_02", rx_deg=10.0)
    _set_world_rot(arm_obj, "Head", rx_deg=8.0)
    _set_world_rot(arm_obj, "Tail_Base", rx_deg=12.0)
    _set_world_rot(arm_obj, "Tail_Fan_L", rz_deg=-10.0)
    _set_world_rot(arm_obj, "Tail_Fan_R", rz_deg=10.0)
    _apply_folded_wings(arm_obj, 1.0)


def _build_action(arm_obj, name: str, frame_end: int, keyframe_fn):
    action = bpy.data.actions.new(name=name)
    action.use_fake_user = True
    arm_obj.animation_data.action = action
    _reset_pose(arm_obj)
    keyframe_fn(arm_obj)
    # Set smooth Bezier interpolation
    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"
    # Push to NLA track for multi-animation GLB export
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, 1, action)
    strip.action_frame_start = 1
    strip.action_frame_end = frame_end
    arm_obj.animation_data.action = None
    return action


def create_all_animations(arm_obj):
    """Create all 11 required Golden Eagle animations and register NLA tracks."""
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()

    # Clear any existing NLA tracks
    while arm_obj.animation_data.nla_tracks:
        arm_obj.animation_data.nla_tracks.remove(arm_obj.animation_data.nla_tracks[0])

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")

    # 1. 01_Idle_Standing (1..60)
    def anim_idle(arm):
        for f, br in ((1, 0.0), (15, 0.7), (30, 1.0), (45, 0.3), (60, 0.0)):
            _reset_pose(arm)
            _apply_perched_posture(arm, pitch_up_deg=22.0, breathe=br)
            _set_world_rot(arm, "Head", rx_deg=8.0 + br * 2.5, rz_deg=math.sin(f * 0.1) * 3.0)
            _key_all_bones(arm, f)

    # 2. 02_Head_Movement (1..60)
    def anim_head_movement(arm):
        poses = [
            (1, 8, 0, 0, 0),
            (15, 4, 14, 10, 4),
            (30, 12, -10, -8, 0),
            (45, 2, 12, 6, 8),
            (60, 8, 0, 0, 0),
        ]
        for f, hx, hy, hz, jaw in poses:
            _reset_pose(arm)
            _apply_perched_posture(arm, pitch_up_deg=22.0, breathe=0.4)
            _set_world_rot(arm, "Neck_02", rx_deg=10.0, ry_deg=hy * 0.4, rz_deg=hz * 0.4)
            _set_world_rot(arm, "Head", rx_deg=hx, ry_deg=hy, rz_deg=hz)
            _set_world_rot(arm, "Jaw", rx_deg=jaw)
            _key_all_bones(arm, f)

    # 3. 03_Looking_Around (1..90)
    def anim_looking_around(arm):
        poses = [
            (1, 0, 0, 0),
            (18, 42, 8, -6),    # Sharp raptor scan left
            (34, 48, 10, -4),   # Hold & tilt
            (50, -45, -8, -5),  # Snap right
            (72, -38, -6, 4),
            (90, 0, 0, 0),
        ]
        for f, yaw, roll, pitch in poses:
            _reset_pose(arm)
            _apply_perched_posture(arm, pitch_up_deg=22.0, breathe=0.3)
            _set_world_rot(arm, "Neck_01", rx_deg=12.0, rz_deg=yaw * 0.30)
            _set_world_rot(arm, "Neck_02", rx_deg=10.0, rz_deg=yaw * 0.35)
            _set_world_rot(arm, "Head", rx_deg=8.0 + pitch, ry_deg=roll, rz_deg=yaw * 0.55)
            _key_all_bones(arm, f)

    # 4. 04_Walking (1..48)
    def anim_walking(arm):
        for f in (1, 12, 24, 36, 48):
            phase = ((f - 1) / 47.0) * 2.0 * math.pi
            _reset_pose(arm)
            _apply_perched_posture(arm, pitch_up_deg=16.0, breathe=0.2)
            # Subtle lateral waddle & vertical bob
            _set_world_loc(arm, "Pelvis", dx=math.sin(phase) * 0.015, dy=0.0, dz=abs(math.cos(phase)) * 0.014)
            _set_world_rot(arm, "Pelvis", rx_deg=-16.0, ry_deg=math.sin(phase) * 5.0, rz_deg=math.sin(phase) * 4.0)

            for side, s, ph_off in (("L", 1.0, 0.0), ("R", -1.0, math.pi)):
                sp = math.sin(phase + ph_off)
                cp = math.cos(phase + ph_off)
                lift = max(0.0, cp)
                _set_world_rot(arm, f"Thigh_{side}", rx_deg=-sp * 22.0)
                _set_world_rot(arm, f"Shin_{side}", rx_deg=lift * 28.0)
                _set_world_rot(arm, f"Tarsus_{side}", rx_deg=-lift * 16.0 + sp * 10.0)
                _set_world_rot(arm, f"Foot_{side}", rx_deg=lift * 18.0)
                for tn in ("Inner", "Middle", "Outer"):
                    _set_world_rot(arm, f"Toe_{tn}_{side}", rx_deg=lift * 24.0)
            _key_all_bones(arm, f)

    # 5. 05_Wing_Stretching (1..75)
    def anim_wing_stretching(arm):
        for f, ext in ((1, 0.0), (22, 1.0), (48, 1.0), (75, 0.0)):
            _reset_pose(arm)
            _apply_perched_posture(arm, pitch_up_deg=18.0, breathe=0.5 * ext)
            # Override wings from folded (ext=0) to high mantle stretch (ext=1)
            _apply_folded_wings(arm, 1.0 - ext)
            if ext > 0.01:
                for side, s in (("L", 1.0), ("R", -1.0)):
                    _set_world_rot(arm, f"Shoulder_{side}", ry_deg=-s * 18.0 * ext, rz_deg=-s * 8.0 * ext)
                    _set_world_rot(arm, f"UpperArm_{side}", rx_deg=-15.0 * ext, ry_deg=-s * 24.0 * ext)
                    _set_world_rot(arm, f"Forearm_{side}", ry_deg=-s * 10.0 * ext)
                    _set_world_rot(arm, f"WingTip_{side}", ry_deg=-s * 12.0 * ext)
            _set_world_rot(arm, "Tail_Fan_L", rz_deg=-10.0 + 26.0 * ext)
            _set_world_rot(arm, "Tail_Fan_R", rz_deg=10.0 - 26.0 * ext)
            _key_all_bones(arm, f)

    # 6. 06_Wing_Flapping (1..32, looping)
    def anim_wing_flapping(arm):
        for f in (1, 8, 16, 24, 32):
            phase = ((f - 1) / 31.0) * 2.0 * math.pi
            stroke = math.cos(phase)  # +1 top of upstroke, -1 bottom of downstroke
            vel = -math.sin(phase)    # >0 moving down, <0 moving up
            _reset_pose(arm)
            _set_world_loc(arm, "Pelvis", 0.0, 0.0, 0.08 - stroke * 0.035)
            _set_world_rot(arm, "Pelvis", rx_deg=-6.0 + stroke * 4.0)
            _set_world_rot(arm, "Neck_01", rx_deg=8.0)
            _set_world_rot(arm, "Head", rx_deg=4.0)
            # Tuck legs back in flight
            for side, s in (("L", 1.0), ("R", -1.0)):
                _set_world_rot(arm, f"Thigh_{side}", rx_deg=42.0)
                _set_world_rot(arm, f"Shin_{side}", rx_deg=-24.0)
                _set_world_rot(arm, f"Tarsus_{side}", rx_deg=35.0)
                # Wings
                _set_world_rot(arm, f"Shoulder_{side}", ry_deg=-s * stroke * 12.0)
                _set_world_rot(arm, f"UpperArm_{side}", rx_deg=vel * 16.0, ry_deg=-s * stroke * 36.0)
                _set_world_rot(arm, f"Forearm_{side}", rx_deg=vel * 10.0, ry_deg=-s * (stroke * 18.0 - vel * 12.0), rz_deg=-s * max(0.0, -vel) * 22.0)
                _set_world_rot(arm, f"Hand_{side}", ry_deg=-s * (stroke * 14.0 - vel * 14.0), rz_deg=s * max(0.0, -vel) * 18.0)
                _set_world_rot(arm, f"WingTip_{side}", ry_deg=-s * (-vel * 16.0))
            _key_all_bones(arm, f)

    # 7. 07_Take_Off (1..48)
    def anim_take_off(arm):
        # 1: crouch, 12: explosive push + wings up, 26: power downstroke + lift, 38: recovery, 48: climb
        frames = [
            (1,  0.00, -18.0, 25.0,  0.0, 0.7),   # Crouch
            (12, 0.06, -32.0, -15.0, -45.0, 0.0), # Launch + wings raised
            (24, 0.24, -22.0, 35.0,  42.0, 0.0),  # Deep downstroke
            (36, 0.36, -18.0, 42.0, -32.0, 0.0),  # Upstroke + leg tuck
            (48, 0.45, -14.0, 45.0,  28.0, 0.0),  # Climbing flight
        ]
        for f, dz, pitch, leg_tuck, wing_y, fold in frames:
            _reset_pose(arm)
            _set_world_loc(arm, "Pelvis", 0.0, -f * 0.006, dz)
            _set_world_rot(arm, "Pelvis", rx_deg=pitch)
            _set_world_rot(arm, "Neck_01", rx_deg=10.0)
            _set_world_rot(arm, "Tail_Fan_L", rz_deg=16.0)
            _set_world_rot(arm, "Tail_Fan_R", rz_deg=-16.0)
            if fold > 0.1:
                _apply_folded_wings(arm, fold)
            else:
                for side, s in (("L", 1.0), ("R", -1.0)):
                    _set_world_rot(arm, f"UpperArm_{side}", ry_deg=s * wing_y)
                    _set_world_rot(arm, f"Forearm_{side}", ry_deg=s * wing_y * 0.4)
                    _set_world_rot(arm, f"Hand_{side}", ry_deg=s * wing_y * 0.3)
            for side in ("L", "R"):
                _set_world_rot(arm, f"Thigh_{side}", rx_deg=leg_tuck)
                _set_world_rot(arm, f"Shin_{side}", rx_deg=-leg_tuck * 0.6)
                _set_world_rot(arm, f"Tarsus_{side}", rx_deg=leg_tuck * 0.8)
            _key_all_bones(arm, f)

    # 8. 08_Gliding (1..60, looping)
    def anim_gliding(arm):
        for f, sway in ((1, 0.0), (15, 1.0), (30, 0.0), (45, -1.0), (60, 0.0)):
            _reset_pose(arm)
            _set_world_loc(arm, "Pelvis", 0.0, 0.0, 0.10 + sway * 0.01)
            _set_world_rot(arm, "Pelvis", rx_deg=4.0, ry_deg=sway * 4.0)
            _set_world_rot(arm, "Neck_01", rx_deg=-4.0)
            _set_world_rot(arm, "Head", rx_deg=4.0)
            _set_world_rot(arm, "Tail_Fan_L", rz_deg=6.0)
            _set_world_rot(arm, "Tail_Fan_R", rz_deg=-6.0)
            for side, s in (("L", 1.0), ("R", -1.0)):
                # Slight gull-wing anhedral at wrist/tip for fast glide
                _set_world_rot(arm, f"UpperArm_{side}", ry_deg=-s * (4.0 + sway * 2.0))
                _set_world_rot(arm, f"Forearm_{side}", ry_deg=s * 6.0, rz_deg=-s * 8.0)
                _set_world_rot(arm, f"Hand_{side}", ry_deg=s * 5.0, rz_deg=-s * 10.0)
                _set_world_rot(arm, f"WingTip_{side}", ry_deg=-s * 10.0)
                _set_world_rot(arm, f"Thigh_{side}", rx_deg=46.0)
                _set_world_rot(arm, f"Shin_{side}", rx_deg=-26.0)
                _set_world_rot(arm, f"Tarsus_{side}", rx_deg=38.0)
            _key_all_bones(arm, f)

    # 9. 09_Soaring (1..72, looping)
    def anim_soaring(arm):
        for f, bank in ((1, 0.0), (18, 1.0), (36, 0.0), (54, -1.0), (72, 0.0)):
            _reset_pose(arm)
            _set_world_loc(arm, "Pelvis", 0.0, 0.0, 0.12)
            _set_world_rot(arm, "Pelvis", rx_deg=-5.0, ry_deg=bank * 10.0)
            _set_world_rot(arm, "Tail_Base", rx_deg=6.0)
            _set_world_rot(arm, "Tail_Fan_L", rz_deg=18.0)
            _set_world_rot(arm, "Tail_Fan_R", rz_deg=-18.0)
            for side, s in (("L", 1.0), ("R", -1.0)):
                # Classic Golden Eagle thermal dihedral + slotted upward primary tips
                _set_world_rot(arm, f"UpperArm_{side}", ry_deg=-s * 12.0)
                _set_world_rot(arm, f"Forearm_{side}", ry_deg=-s * 6.0)
                _set_world_rot(arm, f"WingTip_{side}", ry_deg=-s * 18.0)
                _set_world_rot(arm, f"Thigh_{side}", rx_deg=44.0)
                _set_world_rot(arm, f"Shin_{side}", rx_deg=-25.0)
                _set_world_rot(arm, f"Tarsus_{side}", rx_deg=36.0)
            _key_all_bones(arm, f)

    # 10. 10_Diving (1..48, looping)
    def anim_diving(arm):
        for f, tremble in ((1, 0.0), (12, 1.0), (24, 0.0), (36, -1.0), (48, 0.0)):
            _reset_pose(arm)
            _set_world_loc(arm, "Pelvis", 0.0, 0.0, 0.14)
            _set_world_rot(arm, "Pelvis", rx_deg=38.0, ry_deg=tremble * 2.0)
            _set_world_rot(arm, "Neck_01", rx_deg=-16.0)
            _set_world_rot(arm, "Head", rx_deg=-12.0)
            # Narrow folded tail
            _set_world_rot(arm, "Tail_Fan_L", rz_deg=-12.0)
            _set_world_rot(arm, "Tail_Fan_R", rz_deg=12.0)
            for side, s in (("L", 1.0), ("R", -1.0)):
                # M-shaped swept-back stoop wings
                _set_world_rot(arm, f"UpperArm_{side}", rz_deg=-s * 34.0, ry_deg=s * 6.0)
                _set_world_rot(arm, f"Forearm_{side}", rz_deg=s * 18.0)
                _set_world_rot(arm, f"Hand_{side}", rz_deg=-s * 42.0, ry_deg=s * 10.0)
                _set_world_rot(arm, f"WingTip_{side}", rz_deg=-s * 18.0)
                _set_world_rot(arm, f"Thigh_{side}", rx_deg=50.0)
                _set_world_rot(arm, f"Shin_{side}", rx_deg=-28.0)
                _set_world_rot(arm, f"Tarsus_{side}", rx_deg=42.0)
            _key_all_bones(arm, f)

    # 11. 11_Landing (1..54)
    def anim_landing(arm):
        # 1: approach glide -> 20: flare vertical + wings cupped forward -> 38: talons forward touch -> 54: perched settle
        stages = [
            (1,  0.22,  0.0,  40.0, 0.0,  0.0),
            (20, 0.14, -46.0, -32.0, 1.0, 0.0),
            (38, 0.02, -30.0, -18.0, 0.4, 0.3),
            (54, 0.015, -22.0, 0.0,  0.0, 1.0),
        ]
        for f, dz, pitch, leg_fwd, flare, fold in stages:
            _reset_pose(arm)
            _set_world_loc(arm, "Pelvis", 0.0, 0.0, dz)
            _set_world_rot(arm, "Pelvis", rx_deg=pitch)
            _set_world_rot(arm, "Neck_01", rx_deg=14.0)
            _set_world_rot(arm, "Head", rx_deg=10.0)
            _set_world_rot(arm, "Tail_Base", rx_deg=24.0 * flare + 12.0 * fold)
            _set_world_rot(arm, "Tail_Fan_L", rz_deg=22.0 * flare - 10.0 * fold)
            _set_world_rot(arm, "Tail_Fan_R", rz_deg=-22.0 * flare + 10.0 * fold)
            if fold > 0.5:
                _apply_folded_wings(arm, fold)
            else:
                for side, s in (("L", 1.0), ("R", -1.0)):
                    _set_world_rot(arm, f"UpperArm_{side}", rx_deg=-35.0 * flare, ry_deg=-s * 22.0 * flare, rz_deg=s * 16.0 * flare)
                    _set_world_rot(arm, f"Forearm_{side}", rx_deg=-20.0 * flare, rz_deg=s * 18.0 * flare)
                    _set_world_rot(arm, f"Hand_{side}", ry_deg=s * 18.0 * flare)
            for side in ("L", "R"):
                _set_world_rot(arm, f"Thigh_{side}", rx_deg=leg_fwd)
                _set_world_rot(arm, f"Shin_{side}", rx_deg=-leg_fwd * 0.4)
                _set_world_rot(arm, f"Tarsus_{side}", rx_deg=leg_fwd * 0.3)
                for tn in ("Hallux", "Inner", "Middle", "Outer"):
                    _set_world_rot(arm, f"Toe_{tn}_{side}", rx_deg=-25.0 * flare)
            _key_all_bones(arm, f)

    actions = [
        _build_action(arm_obj, "01_Idle_Standing", 60, anim_idle),
        _build_action(arm_obj, "02_Head_Movement", 60, anim_head_movement),
        _build_action(arm_obj, "03_Looking_Around", 90, anim_looking_around),
        _build_action(arm_obj, "04_Walking", 48, anim_walking),
        _build_action(arm_obj, "05_Wing_Stretching", 75, anim_wing_stretching),
        _build_action(arm_obj, "06_Wing_Flapping", 32, anim_wing_flapping),
        _build_action(arm_obj, "07_Take_Off", 48, anim_take_off),
        _build_action(arm_obj, "08_Gliding", 60, anim_gliding),
        _build_action(arm_obj, "09_Soaring", 72, anim_soaring),
        _build_action(arm_obj, "10_Diving", 48, anim_diving),
        _build_action(arm_obj, "11_Landing", 54, anim_landing),
    ]

    _reset_pose(arm_obj)
    bpy.ops.object.mode_set(mode="OBJECT")
    return actions
