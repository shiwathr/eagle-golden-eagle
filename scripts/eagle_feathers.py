"""
Flight Feather & Wing Structure Builder for EAGLE - Golden Eagle (Aquila chrysaetos daphanea)
Builds:
  - Eagle_Wing_L / Eagle_Wing_R (anatomical wing arm + patagium + upper/median/greater/underwing coverts + alula)
  - Eagle_Primary_Feathers_L / Eagle_Primary_Feathers_R (10 individual 3D primaries with slotted/emarginated tips)
  - Eagle_Secondary_Feathers_L / Eagle_Secondary_Feathers_R (14 individual 3D overlapping secondaries & tertials)
  - Eagle_Tail_Feathers (12 individual 3D rectrices in a natural fanned arch)
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix


def _create_mesh_obj(name: str, bm: bmesh.types.BMesh, collection: bpy.types.Collection, mat=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if mat is not None:
        if isinstance(mat, list):
            for m in mat:
                obj.data.materials.append(m)
        else:
            obj.data.materials.append(mat)
    return obj


def _add_flight_feather(
    bm: bmesh.types.BMesh,
    uv_layer,
    origin: Vector,
    dir_vec: Vector,
    up_vec: Vector,
    length: float,
    width: float,
    camber: float = 0.014,
    tip_lift: float = 0.022,
    emarginated: bool = False,
    mat_index: int = 0,
    rows: int = 7,
):
    """
    Build a realistic 3D flight feather with:
      - Longitudinal arch / camber + optional upward wingtip curl
      - Raised central rachis (shaft)
      - Asymmetric inner/outer vane + optional emargination (slotted eagle wingtip)
    """
    fwd = dir_vec.normalized()
    up = up_vec.normalized()
    side = fwd.cross(up).normalized()
    up = side.cross(fwd).normalized()

    cols = 5  # -1.0, -0.45, 0.0 (rachis), +0.45, +1.0
    u_coords = [-1.0, -0.45, 0.0, 0.45, 1.0]
    grid = []

    for r in range(rows):
        t = r / (rows - 1)
        # Width envelope: narrow quill base -> broad mid-vane -> rounded/tapered tip
        if t < 0.12:
            env = 0.25 + (t / 0.12) * 0.75
        elif t < 0.78:
            env = 1.0 - 0.12 * ((t - 0.12) / 0.66)
        else:
            env = max(0.08, math.cos(((t - 0.78) / 0.22) * math.pi * 0.48) * 0.88)

        # Emargination notch on outer 40% of primary feathers (classic eagle slotted wingtip)
        if emarginated and t > 0.56:
            notch = 0.52 + 0.48 * math.cos(min(1.0, (t - 0.56) / 0.12) * math.pi * 0.5)
            env *= notch

        # Natural aerodynamic camber + subtle upward primary tip flex
        z_curve = math.sin(t * math.pi) * camber + (t ** 2.4) * tip_lift
        center = origin + fwd * (t * length) + up * z_curve

        row_verts = []
        for c, u in enumerate(u_coords):
            # Asymmetric vane (leading edge narrower than trailing edge)
            asym = 0.72 if u < 0 else 1.12
            w = width * 0.5 * env * asym * abs(u)
            x_off = math.copysign(w, u) if u != 0.0 else 0.0
            # Central rachis ridge slightly raised, edges drop slightly for cupping
            if c == 2:
                z_vane = 0.0028 * (1.0 - 0.6 * t)
            else:
                z_vane = -abs(u) * width * 0.045
            pos = center + side * x_off + up * z_vane
            row_verts.append(bm.verts.new(pos))
        grid.append(row_verts)

    for r in range(rows - 1):
        v0 = r / (rows - 1)
        v1 = (r + 1) / (rows - 1)
        for c in range(cols - 1):
            u0 = c / (cols - 1)
            u1 = (c + 1) / (cols - 1)
            f = bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
            f.material_index = mat_index
            f.loops[0][uv_layer].uv = (u0, v0)
            f.loops[1][uv_layer].uv = (u1, v0)
            f.loops[2][uv_layer].uv = (u1, v1)
            f.loops[3][uv_layer].uv = (u0, v1)


def _wing_arm_points(sign: float):
    """Return anatomical wing skeletal landmarks for Left (+1) or Right (-1)."""
    shoulder = Vector((sign * 0.095, -0.130, 0.435))
    elbow = Vector((sign * 0.265, -0.035, 0.445))
    wrist = Vector((sign * 0.495, -0.145, 0.458))
    hand_tip = Vector((sign * 0.690, -0.085, 0.458))
    return shoulder, elbow, wrist, hand_tip


def build_wing_structure(side_name: str, sign: float, collection, mats: dict):
    """
    Build Eagle_Wing_L or Eagle_Wing_R:
      - Anatomical wing arm & leading-edge propatagium
      - Upperwing marginal, median, and greater covert feathers
      - Underwing coverts
      - Alula (bastard wing)
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    shoulder, elbow, wrist, hand_tip = _wing_arm_points(sign)

    # 1. Anatomical wing arm / patagium volume (airfoil cross-section along arm)
    arm_stations = [
        (shoulder, 0.14, 0.026),
        (shoulder.lerp(elbow, 0.5), 0.12, 0.022),
        (elbow, 0.11, 0.019),
        (elbow.lerp(wrist, 0.5), 0.105, 0.016),
        (wrist, 0.090, 0.014),
        (wrist.lerp(hand_tip, 0.55), 0.068, 0.010),
        (hand_tip, 0.035, 0.005),
    ]
    n_seg = 12
    rings = []
    for (pt, chord, thick) in arm_stations:
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            ca, sa = math.cos(ang), math.sin(ang)
            # Airfoil: thicker near leading edge (-Y), tapered toward trailing edge (+Y)
            y_off = ca * chord * 0.55 + chord * 0.18
            z_off = sa * thick * (1.0 if sa >= 0 else 0.7) * (1.0 - 0.35 * max(0.0, ca))
            ring.append((pt.x, pt.y + y_off, pt.z + z_off))
        rings.append(ring)

    bm_rings = [[bm.verts.new(Vector(p)) for p in r] for r in rings]
    for i in range(len(bm_rings) - 1):
        v0, v1 = i / (len(bm_rings) - 1), (i + 1) / (len(bm_rings) - 1)
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            f = bm.faces.new((bm_rings[i][j], bm_rings[i][jn], bm_rings[i + 1][jn], bm_rings[i + 1][j]))
            f.material_index = 0
            f.loops[0][uv_layer].uv = (j / n_seg, v0)
            f.loops[1][uv_layer].uv = ((j + 1) / n_seg, v0)
            f.loops[2][uv_layer].uv = ((j + 1) / n_seg, v1)
            f.loops[3][uv_layer].uv = (j / n_seg, v1)
    try:
        bm.faces.new(list(reversed(bm_rings[0]))).material_index = 0
        bm.faces.new(bm_rings[-1]).material_index = 0
    except ValueError:
        pass

    # 2. Upperwing Coverts (Median & Greater Covert rows overlapping primaries & secondaries)
    for row_idx, (z_off, f_len, f_wid, y_shift) in enumerate([
        (0.016, 0.115, 0.044, -0.02),  # Median coverts
        (0.010, 0.165, 0.048, 0.02),   # Greater coverts
    ]):
        n_cov = 14
        for k in range(n_cov):
            t = k / (n_cov - 1)
            if t < 0.55:
                u = t / 0.55
                base = elbow.lerp(wrist, u)
            else:
                u = (t - 0.55) / 0.45
                base = wrist.lerp(hand_tip, u)
            origin = base + Vector((0.0, y_shift, z_off))
            sweep_x = sign * (0.12 + 0.55 * max(0.0, t - 0.45))
            fwd = Vector((sweep_x, 0.96, -0.08 - row_idx * 0.03)).normalized()
            up = Vector((0.0, 0.08, 1.0)).normalized()
            _add_flight_feather(
                bm, uv_layer, origin, fwd, up,
                length=f_len * (1.0 - 0.25 * max(0.0, t - 0.6)),
                width=f_wid,
                camber=0.008,
                tip_lift=0.0,
                emarginated=False,
                mat_index=0,
                rows=4,
            )

    # 3. Underwing Coverts (for clean underside silhouette)
    for k in range(10):
        t = k / 9.0
        base = elbow.lerp(hand_tip, t) + Vector((0.0, 0.01, -0.012))
        fwd = Vector((sign * 0.25 * t, 0.96, -0.04)).normalized()
        up = Vector((0.0, 0.04, -1.0)).normalized()
        _add_flight_feather(
            bm, uv_layer, base, fwd, up,
            length=0.135 * (1.0 - 0.25 * t),
            width=0.045,
            camber=0.005,
            tip_lift=0.0,
            emarginated=False,
            mat_index=0,
            rows=4,
        )

    # 4. Alula (3 stiff bastard-wing feathers on wrist leading edge)
    for a in range(3):
        origin = wrist + Vector((sign * (0.01 + a * 0.016), -0.038 + a * 0.006, 0.015))
        fwd = Vector((sign * 0.72, 0.68, 0.04)).normalized()
        up = Vector((0.0, -0.05, 1.0)).normalized()
        _add_flight_feather(
            bm, uv_layer, origin, fwd, up,
            length=0.105 - a * 0.018,
            width=0.024,
            camber=0.006,
            tip_lift=0.008,
            emarginated=False,
            mat_index=1,  # dark flight feather
            rows=5,
        )

    return _create_mesh_obj(f"Eagle_Wing_{side_name}", bm, collection, [mats["body"], mats["flight"]])


def build_primary_feathers(side_name: str, sign: float, collection, mats: dict):
    """Build Eagle_Primary_Feathers_L or _R: 10 individual 3D primaries (P1-P10) with slotted wingtips."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    _, _, wrist, hand_tip = _wing_arm_points(sign)

    # P1 (innermost at wrist) -> P10 (outermost wingtip)
    # Golden Eagles have long, broad wings with deeply slotted outer 5-6 primaries (P6-P10)
    n_primaries = 10
    for i in range(n_primaries):
        t = i / (n_primaries - 1)  # 0 (P1) -> 1 (P10)
        origin = wrist.lerp(hand_tip, t * 0.96) + Vector((0.0, 0.018, 0.002 - i * 0.0008))

        # Direction fans smoothly from backward (+Y) at P1 to outward (+X/-X) at P10!
        fan_angle = math.radians(14.0 + t * 68.0)  # 14 deg -> 82 deg outward
        fwd = Vector((sign * math.sin(fan_angle), math.cos(fan_angle), -0.02 + t * 0.03)).normalized()
        up = Vector((0.0, 0.04, 1.0)).normalized()

        # Length peaks at P7-P8 (~0.40 m), P10 slightly shorter (~0.34 m)
        length = 0.29 + 0.125 * math.sin(t * math.pi * 0.78)
        width = 0.056 - 0.012 * t
        emarginated = (i >= 4)  # P5..P10 slotted eagle fingers
        tip_lift = 0.012 + 0.036 * (t ** 1.5)  # Characteristic upward tip curl in flight

        _add_flight_feather(
            bm, uv_layer, origin, fwd, up,
            length=length,
            width=width,
            camber=0.014,
            tip_lift=tip_lift,
            emarginated=emarginated,
            mat_index=0,
            rows=7,
        )

    return _create_mesh_obj(f"Eagle_Primary_Feathers_{side_name}", bm, collection, [mats["flight"]])


def build_secondary_feathers(side_name: str, sign: float, collection, mats: dict):
    """Build Eagle_Secondary_Feathers_L or _R: 14 overlapping secondaries & tertials."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    shoulder, elbow, wrist, _ = _wing_arm_points(sign)

    n_sec = 14
    for i in range(n_sec):
        t = i / (n_sec - 1)  # 0 (innermost tertial near shoulder) -> 1 (S1 near wrist)
        if t < 0.30:
            u = t / 0.30
            origin = shoulder.lerp(elbow, 0.35 + u * 0.65)
        else:
            u = (t - 0.30) / 0.70
            origin = elbow.lerp(wrist, u * 0.95)
        origin = origin + Vector((0.0, 0.024, 0.004 - (i % 2) * 0.0012))

        fan_angle = math.radians(-6.0 + t * 18.0)
        fwd = Vector((sign * math.sin(fan_angle), math.cos(fan_angle), -0.04)).normalized()
        up = Vector((0.0, 0.05, 1.0)).normalized()

        # Broad, rounded secondaries (~0.24 - 0.29 m)
        length = 0.23 + 0.065 * math.sin(t * math.pi * 0.85)
        width = 0.058

        _add_flight_feather(
            bm, uv_layer, origin, fwd, up,
            length=length,
            width=width,
            camber=0.015,
            tip_lift=0.004,
            emarginated=False,
            mat_index=0,
            rows=6,
        )

    return _create_mesh_obj(f"Eagle_Secondary_Feathers_{side_name}", bm, collection, [mats["flight"]])


def build_tail_feathers(collection, mats: dict):
    """Build Eagle_Tail_Feathers: 12 individual overlapping rectrices fanned in a natural arch."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    tail_root = Vector((0.0, 0.225, 0.295))
    n_rectrices = 12
    for i in range(n_rectrices):
        # -1.0 (far right) -> +1.0 (far left)
        frac = (i / (n_rectrices - 1)) * 2.0 - 1.0
        yaw = math.radians(frac * 22.0)  # Moderate 44-deg fan in rest pose
        pitch = math.radians(-10.0 - abs(frac) * 2.5)
        # Central pair slightly higher so outer rectrices layer cleanly underneath
        z_layer = (1.0 - abs(frac)) * 0.008
        origin = tail_root + Vector((frac * 0.032, 0.0, z_layer))

        fwd = Vector((
            math.sin(yaw) * math.cos(pitch),
            math.cos(yaw) * math.cos(pitch),
            math.sin(pitch),
        )).normalized()
        up = Vector((-math.sin(yaw) * 0.15, 0.18, 1.0)).normalized()

        # Slightly wedge-shaped / rounded Golden Eagle tail (~0.30-0.32 m)
        length = 0.32 - abs(frac) * 0.028
        _add_flight_feather(
            bm, uv_layer, origin, fwd, up,
            length=length,
            width=0.056,
            camber=0.010,
            tip_lift=0.004,
            emarginated=False,
            mat_index=0,
            rows=6,
        )

    return _create_mesh_obj("Eagle_Tail_Feathers", bm, collection, [mats["flight"]])
