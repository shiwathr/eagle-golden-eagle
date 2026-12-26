"""
Anatomical Mesh Builder for EAGLE - Golden Eagle (Aquila chrysaetos daphanea)
Builds:
  - Eagle_Body (keeled chest, back, rump, feathered thighs + layered contour plumage)
  - Eagle_Head (raptor skull, supraorbital brow ridges, neck, golden-brown nape hackles)
  - Eagle_Beak (hooked upper maxilla, lower mandible, fleshy yellow cere with nostrils)
  - Eagle_Eyes (amber iris/pupil eyeballs + upper/lower eyelids)
  - Eagle_Leg_L / Eagle_Leg_R (feathered tibiotarsus & booted tarsus + 4 yellow scaled toes)
  - Eagle_Talon_L/R_{Hallux,Inner,Middle,Outer} (8 individual curved black talons)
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


def _loft_rings(bm: bmesh.types.BMesh, rings: list, cap_start: bool = True, cap_end: bool = True, uv_layer=None):
    """Loft a list of vertex coordinate rings [(x,y,z), ...] with identical ring_size."""
    n_rings = len(rings)
    n_pts = len(rings[0])
    bm_rings = []
    for r in rings:
        bm_rings.append([bm.verts.new(Vector(p)) for p in r])

    for i in range(n_rings - 1):
        v_lo = i / max(1, n_rings - 1)
        v_hi = (i + 1) / max(1, n_rings - 1)
        for j in range(n_pts):
            jn = (j + 1) % n_pts
            v1 = bm_rings[i][j]
            v2 = bm_rings[i][jn]
            v3 = bm_rings[i + 1][jn]
            v4 = bm_rings[i + 1][j]
            try:
                f = bm.faces.new((v1, v2, v3, v4))
                if uv_layer is not None:
                    u0 = j / n_pts
                    u1 = (j + 1) / n_pts
                    f.loops[0][uv_layer].uv = (u0, v_lo)
                    f.loops[1][uv_layer].uv = (u1, v_lo)
                    f.loops[2][uv_layer].uv = (u1, v_hi)
                    f.loops[3][uv_layer].uv = (u0, v_hi)
            except ValueError:
                pass

    if cap_start and len(bm_rings[0]) >= 3:
        try:
            f = bm.faces.new(list(reversed(bm_rings[0])))
            if uv_layer is not None:
                for k, loop in enumerate(f.loops):
                    ang = 2.0 * math.pi * k / len(f.loops)
                    loop[uv_layer].uv = (0.5 + 0.1 * math.cos(ang), 0.0)
        except ValueError:
            pass
    if cap_end and len(bm_rings[-1]) >= 3:
        try:
            f = bm.faces.new(bm_rings[-1])
            if uv_layer is not None:
                for k, loop in enumerate(f.loops):
                    ang = 2.0 * math.pi * k / len(f.loops)
                    loop[uv_layer].uv = (0.5 + 0.1 * math.cos(ang), 1.0)
        except ValueError:
            pass
    return bm_rings


def _add_feather_card(
    bm: bmesh.types.BMesh,
    uv_layer,
    origin: Vector,
    forward_dir: Vector,
    up_dir: Vector,
    length: float,
    width: float,
    arch: float = 0.012,
    mat_index: int = 0,
):
    """Add a lightweight curved 3D contour/hackle feather card."""
    fwd = forward_dir.normalized()
    up = up_dir.normalized()
    right = fwd.cross(up).normalized()
    up = right.cross(fwd).normalized()

    rows = 4
    cols = 3  # left, center-rachis, right
    grid = []
    for r in range(rows):
        t = r / (rows - 1)
        # Lanceolate / rounded-tip width profile
        w_scale = math.sin(math.pow(t, 0.55) * math.pi * 0.92 + 0.15) * (1.0 - 0.18 * t)
        w = width * 0.5 * max(0.18, w_scale)
        z_arch = math.sin(t * math.pi) * arch
        center = origin + fwd * (t * length) + up * z_arch
        row_verts = []
        for c in range(cols):
            u = (c / (cols - 1)) * 2.0 - 1.0  # -1, 0, +1
            camber = -abs(u) * width * 0.08
            pos = center + right * (u * w) + up * camber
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


def build_body(collection, mats: dict):
    """Build Eagle_Body with anatomical keel chest, back, rump, and layered contour plumage."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Cross-sections from tail-base (+Y) to neck-base (-Y)
    # (y, z_center, rx_width, rz_top, rz_bottom_keel)
    profile = [
        (0.24, 0.295, 0.038, 0.028, 0.026),  # Tail base / uropygial
        (0.19, 0.308, 0.056, 0.042, 0.038),  # Rump
        (0.13, 0.328, 0.082, 0.058, 0.058),  # Lower back / abdomen
        (0.06, 0.352, 0.106, 0.070, 0.082),  # Mid torso / thigh attachment
        (-0.01, 0.376, 0.118, 0.076, 0.102), # Deep keel / pectoralis
        (-0.08, 0.398, 0.115, 0.074, 0.104), # Max breast depth
        (-0.14, 0.420, 0.096, 0.064, 0.082), # Upper chest / shoulder
        (-0.18, 0.440, 0.068, 0.052, 0.056), # Neck base / furcula
    ]

    n_seg = 24
    rings = []
    for (y, zc, rx, rzt, rzb) in profile:
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            ca = math.cos(ang)
            sa = math.sin(ang)
            # Slightly narrower, deeper keel at bottom (sa < 0)
            if sa >= 0:
                z = zc + sa * rzt
                x = ca * rx
            else:
                keel_pinch = 1.0 - 0.16 * abs(sa)
                z = zc + sa * rzb
                x = ca * rx * keel_pinch
            ring.append((x, y, z))
        rings.append(ring)

    _loft_rings(bm, rings, cap_start=True, cap_end=True, uv_layer=uv_layer)

    # Add layered scapular & mantle contour feathers on back and chest for rich 3D plumage silhouette
    # Mantle / upper back feathers
    for row_i, y_pos in enumerate([-0.11, -0.04, 0.03, 0.10, 0.16]):
        n_across = 5 - (row_i // 3)
        for k in range(n_across):
            frac = (k / max(1, n_across - 1)) * 2.0 - 1.0 if n_across > 1 else 0.0
            x_pos = frac * (0.075 - row_i * 0.008)
            z_pos = 0.468 - row_i * 0.034 - abs(frac) * 0.014
            fwd = Vector((frac * 0.18, 0.95, -0.26))
            up = Vector((frac * 0.25, 0.22, 0.94))
            _add_feather_card(bm, uv_layer, Vector((x_pos, y_pos, z_pos)), fwd, up, length=0.095, width=0.048, arch=0.008, mat_index=0)

    # Breast contour feathers (overlapping downward)
    for row_i, y_pos in enumerate([-0.14, -0.08, -0.02, 0.04]):
        n_across = 5
        for k in range(n_across):
            frac = (k / (n_across - 1)) * 2.0 - 1.0
            x_pos = frac * 0.072
            z_pos = 0.355 - row_i * 0.026 + abs(frac) * 0.012
            fwd = Vector((frac * 0.22, 0.72, -0.66))
            up = Vector((frac * 0.30, -0.65, -0.69))
            _add_feather_card(bm, uv_layer, Vector((x_pos, y_pos, z_pos)), fwd, up, length=0.078, width=0.044, arch=0.006, mat_index=0)

    return _create_mesh_obj("Eagle_Body", bm, collection, [mats["body"]])


def build_head(collection, mats: dict):
    """Build Eagle_Head: strong neck, golden-brown nape hackles, raptor skull & supraorbital brow ridges."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Loft from neck base (-0.17, 0.44) -> neck -> skull -> brow/forehead (-0.31, 0.545)
    # (y, zc, rx, rzt, rzb, mat_idx)
    profile = [
        (-0.170, 0.438, 0.066, 0.052, 0.054),  # Neck base
        (-0.195, 0.470, 0.058, 0.048, 0.048),  # Lower neck
        (-0.218, 0.502, 0.052, 0.045, 0.044),  # Mid neck
        (-0.236, 0.532, 0.048, 0.044, 0.040),  # Upper neck / nape
        (-0.256, 0.550, 0.046, 0.042, 0.038),  # Occiput / back skull
        (-0.282, 0.554, 0.042, 0.036, 0.034),  # Eye / brow section
        (-0.306, 0.548, 0.030, 0.024, 0.024),  # Lore / cere junction
        (-0.318, 0.544, 0.020, 0.017, 0.017),  # Base of cere
    ]

    n_seg = 24
    rings = []
    for idx, (y, zc, rx, rzt, rzb) in enumerate(profile):
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            ca = math.cos(ang)
            sa = math.sin(ang)
            x = ca * rx
            z = zc + (sa * rzt if sa >= 0 else sa * rzb)
            # Sculpt fierce supraorbital brow ridge at idx == 5 (above eyes)
            if idx == 5 and abs(ca) > 0.55 and 0.10 < sa < 0.75:
                x *= 1.14
                z += 0.005
            # Slight socket recess below brow for eyes
            if idx == 5 and abs(ca) > 0.65 and -0.30 < sa <= 0.10:
                x *= 0.88
            ring.append((x, y, z))
        rings.append(ring)

    bm_rings = _loft_rings(bm, rings, cap_start=True, cap_end=True, uv_layer=uv_layer)

    # Assign material index 1 (nape golden-brown) ONLY to crown & back/sides of neck (keep throat/face dark brown)
    for f in bm.faces:
        c = f.calc_center_median()
        if c.z > 0.538 and c.y > -0.295:
            f.material_index = 1  # golden crown
        elif c.y > -0.245 and c.z > 0.455 and c.y > (-0.255 + (0.545 - c.z) * 0.45):
            f.material_index = 1  # golden nape/back of neck
        else:
            f.material_index = 0  # dark brown throat/face

    # Add signature Golden Eagle lanceolate golden-ochre nape hackle feathers lying sleekly against neck
    for row_i, z_row in enumerate([0.548, 0.522, 0.494, 0.466]):
        n_hackles = 7 - (row_i // 2)
        for k in range(n_hackles):
            frac = (k / (n_hackles - 1)) * 2.0 - 1.0  # -1..+1 around back of neck
            ang = frac * 1.15
            rad = 0.044 + row_i * 0.004
            y_pos = -0.242 + math.cos(ang) * rad * 0.85 + row_i * 0.015
            x_pos = math.sin(ang) * rad
            fwd = Vector((math.sin(ang) * 0.18, 0.48, -0.86)).normalized()
            up = Vector((math.sin(ang) * 0.85, 0.50, 0.15)).normalized()
            _add_feather_card(
                bm, uv_layer,
                Vector((x_pos, y_pos, z_row)),
                fwd, up,
                length=0.048 + row_i * 0.005,
                width=0.019,
                arch=0.004,
                mat_index=1,
            )

    return _create_mesh_obj("Eagle_Head", bm, collection, [mats["body"], mats["nape"]])


def build_beak(collection, mats: dict):
    """Build Eagle_Beak: hooked upper maxilla, lower mandible, and yellow cere with sculpted nostrils."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Cere (fleshy yellow base of upper beak)
    cere_profile = [
        (-0.308, 0.544, 0.022, 0.020, 0.012),
        (-0.320, 0.542, 0.019, 0.018, 0.010),
        (-0.332, 0.538, 0.016, 0.015, 0.008),
    ]
    n_seg = 16
    cere_rings = []
    for (y, zc, rx, rzt, rzb) in cere_profile:
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            ca, sa = math.cos(ang), math.sin(ang)
            x = ca * rx
            z = zc + (sa * rzt if sa >= 0 else sa * rzb)
            # Subtle nostril indent on mid cere
            if y < -0.315 and abs(ca) > 0.72 and 0.05 < sa < 0.55:
                x *= 0.86
            ring.append((x, y, z))
        cere_rings.append(ring)
    _loft_rings(bm, cere_rings, cap_start=True, cap_end=True, uv_layer=uv_layer)
    for f in bm.faces:
        f.material_index = 1  # Mat_Eagle_Cere

    # 2. Upper Hooked Maxilla (dark keratin)
    beak_profile = [
        (-0.328, 0.539, 0.016, 0.016, 0.007),
        (-0.344, 0.535, 0.013, 0.014, 0.006),
        (-0.360, 0.528, 0.0095, 0.011, 0.005),
        (-0.374, 0.517, 0.006, 0.008, 0.004),
        (-0.382, 0.503, 0.0028, 0.0045, 0.0025),
        (-0.380, 0.492, 0.0008, 0.0012, 0.0010),  # Sharp hooked tip
    ]
    beak_rings = []
    for (y, zc, rx, rzt, rzb) in beak_profile:
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            ca, sa = math.cos(ang), math.sin(ang)
            x = ca * rx
            z = zc + (sa * rzt if sa >= 0 else sa * rzb)
            ring.append((x, y, z))
        beak_rings.append(ring)
    _loft_rings(bm, beak_rings, cap_start=True, cap_end=True, uv_layer=uv_layer)

    # 3. Lower Mandible (slightly narrower & shorter, nestled inside upper beak)
    jaw_profile = [
        (-0.308, 0.530, 0.016, 0.007, 0.010),
        (-0.330, 0.528, 0.012, 0.006, 0.008),
        (-0.352, 0.523, 0.008, 0.005, 0.006),
        (-0.368, 0.516, 0.004, 0.003, 0.004),
    ]
    jaw_rings = []
    for (y, zc, rx, rzt, rzb) in jaw_profile:
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            ca, sa = math.cos(ang), math.sin(ang)
            ring.append((ca * rx, y, zc + (sa * rzt if sa >= 0 else sa * rzb)))
        jaw_rings.append(ring)
    _loft_rings(bm, jaw_rings, cap_start=True, cap_end=True, uv_layer=uv_layer)

    # Assign beak keratin material index 0 to non-cere faces
    for f in bm.faces:
        if f.material_index != 1:
            f.material_index = 0

    return _create_mesh_obj("Eagle_Beak", bm, collection, [mats["beak"], mats["cere"]])


def build_eyes(collection, mats: dict):
    """Build Eagle_Eyes: Left & Right amber eyeballs with UV-mapped iris/pupil + upper/lower eyelids."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    eye_r = 0.0105
    for side in (1.0, -1.0):
        center = Vector((side * 0.032, -0.283, 0.551))
        # Eyeball sphere oriented toward forward-lateral gaze
        rot = Matrix.Rotation(side * math.radians(58.0), 4, 'Z') @ Matrix.Rotation(math.radians(8.0), 4, 'X')
        ret = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=eye_r)
        eye_verts = ret["verts"]
        for v in eye_verts:
            # Local +Y or -Y? UV sphere poles are Z; rotate so pole faces -Y (front of eye)
            p = Matrix.Rotation(math.radians(90.0), 4, 'X') @ v.co
            p = rot @ p
            v.co = p + center

        # Planar-spherical UV projection for iris/pupil texture on front of eyeball
        eye_faces = set()
        for v in eye_verts:
            for f in v.link_faces:
                eye_faces.add(f)
        for f in eye_faces:
            f.material_index = 0  # Mat_Eagle_Eye_Amber
            for loop in f.loops:
                local = rot.inverted() @ (loop.vert.co - center)
                # Forward axis is -Y
                u = 0.5 + (local.x / (eye_r * 1.15)) * 0.5
                v_uv = 0.5 + (local.z / (eye_r * 1.15)) * 0.5
                loop[uv_layer].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v_uv)))

        # Sculpted open orbital eyelid ring around the eye socket (does not cover front iris/pupil)
        n_ring = 20
        n_tube = 8
        major_r = eye_r * 1.02
        minor_r = eye_r * 0.16
        lid_rings = []
        for i in range(n_ring):
            ang = 2.0 * math.pi * i / n_ring
            cx = math.cos(ang) * major_r
            cz = math.sin(ang) * major_r
            rad_dir = Vector((math.cos(ang), 0.0, math.sin(ang)))
            tube = []
            for j in range(n_tube):
                tang = 2.0 * math.pi * j / n_tube
                p = Vector((cx, -eye_r * 0.28, cz)) + rad_dir * (math.cos(tang) * minor_r) + Vector((0.0, math.sin(tang) * minor_r, 0.0))
                p = (rot @ p) + center
                tube.append((p.x, p.y, p.z))
            lid_rings.append(tube)
        bm_lid = _loft_rings(bm, lid_rings + [lid_rings[0]], cap_start=False, cap_end=False, uv_layer=uv_layer)
        for ring in bm_lid:
            for v in ring:
                for f in v.link_faces:
                    f.material_index = 1  # Mat_Eagle_Eyelid

    return _create_mesh_obj("Eagle_Eyes", bm, collection, [mats["eye_iris"], mats["eyelid"]])


def build_leg_and_foot(side_name: str, sign: float, collection, mats: dict):
    """
    Build Eagle_Leg_L or Eagle_Leg_R:
      - Booted Golden Eagle leg: feathered tibiotarsus & feathered tarsometatarsus
      - 4 yellow scaled toes (Hallux, Inner, Middle, Outer) with dorsal scute plates
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Feathered Thigh -> Shin (Tibiotarsus) -> Booted Tarsus -> Foot ankle
    # (x, y, z, rx, ry)
    leg_profile = [
        (sign * 0.068, 0.025, 0.340, 0.052, 0.062),  # Hip / upper thigh
        (sign * 0.075, -0.015, 0.255, 0.044, 0.050), # Knee / mid thigh
        (sign * 0.082, 0.028, 0.195, 0.032, 0.034),  # Tibiotarsus
        (sign * 0.085, 0.062, 0.145, 0.023, 0.024),  # Ankle (intertarsal joint)
        (sign * 0.085, 0.035, 0.082, 0.019, 0.020),  # Booted tarsus mid
        (sign * 0.085, 0.012, 0.032, 0.016, 0.017),  # Lower tarsus (feathered to toes)
    ]
    n_seg = 16
    rings = []
    for (x, y, z, rx, ry) in leg_profile:
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            ring.append((x + math.cos(ang) * rx, y + math.sin(ang) * ry, z))
        rings.append(ring)
    _loft_rings(bm, rings, cap_start=True, cap_end=True, uv_layer=uv_layer)
    for f in bm.faces:
        f.material_index = 0  # Mat_Eagle_Body (feathered leg)

    # 2. Yellow Scaled Foot Pad + 4 Toes
    foot_center = Vector((sign * 0.085, 0.010, 0.022))

    # Toe definitions: (name, yaw_deg from -Y forward, length, radius, curl_z)
    toes = [
        ("Hallux", 180.0, 0.052, 0.0105, -0.008),  # Rearward toe
        ("Inner",  -28.0 * sign, 0.056, 0.0100, -0.007),
        ("Middle",   0.0, 0.070, 0.0105, -0.007),
        ("Outer",   32.0 * sign, 0.054, 0.0092, -0.007),
    ]

    toe_tip_transforms = {}
    for toe_name, yaw_deg, t_len, t_rad, curl_z in toes:
        yaw = math.radians(yaw_deg)
        dir_vec = Vector((math.sin(yaw), -math.cos(yaw), 0.0)).normalized()
        side_vec = Vector((-dir_vec.y, dir_vec.x, 0.0)).normalized()

        toe_rings = []
        segs = 5
        for s in range(segs):
            u = s / (segs - 1)
            r_scale = 1.0 - 0.35 * u
            z_off = math.sin(u * math.pi) * 0.006 + u * curl_z
            c_pos = foot_center + dir_vec * (0.010 + u * t_len) + Vector((0, 0, z_off))
            ring = []
            for j in range(12):
                ang = 2.0 * math.pi * j / 12
                ca, sa = math.cos(ang), math.sin(ang)
                # Slightly flattened ventral pad
                rz = t_rad * r_scale * (1.0 if sa >= 0 else 0.72)
                rx = t_rad * r_scale
                p = c_pos + side_vec * (ca * rx) + Vector((0, 0, sa * rz))
                ring.append((p.x, p.y, p.z))
            toe_rings.append(ring)

        bm_toe_rings = _loft_rings(bm, toe_rings, cap_start=True, cap_end=True, uv_layer=uv_layer)
        for ring in bm_toe_rings:
            for v in ring:
                for f in v.link_faces:
                    f.material_index = 1  # Mat_Eagle_Leg_Scales

        tip_pos = foot_center + dir_vec * (0.010 + t_len) + Vector((0, 0, curl_z))
        toe_tip_transforms[toe_name] = (tip_pos, dir_vec, t_rad * 0.65)

    obj = _create_mesh_obj(f"Eagle_Leg_{side_name}", bm, collection, [mats["body"], mats["scales"]])
    return obj, toe_tip_transforms


def build_individual_talon(
    name: str,
    tip_pos: Vector,
    dir_vec: Vector,
    base_radius: float,
    talon_length: float,
    collection,
    mats: dict,
):
    """Build an individual curved, sharp black keratin talon object."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    fwd = dir_vec.normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = Vector((0, 0, 1))

    n_steps = 8
    n_seg = 12
    rings = []
    for i in range(n_steps):
        t = i / (n_steps - 1)
        # Quadratic downward hook curve
        arc_fwd = math.sin(t * math.pi * 0.62) * talon_length
        arc_down = -(t ** 1.65) * talon_length * 0.88
        center = tip_pos + fwd * arc_fwd + up * arc_down
        # Tangent-aligned frame
        tan = (fwd * math.cos(t * math.pi * 0.62) * 0.62 - up * 1.65 * (t ** 0.65) * 0.88).normalized()
        t_up = right.cross(tan).normalized()

        r = base_radius * (1.0 - t * 0.92)
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            ca, sa = math.cos(ang), math.sin(ang)
            # Laterally compressed sharp raptor talon cross-section
            p = center + right * (ca * r * 0.72) + t_up * (sa * r * 1.12)
            ring.append((p.x, p.y, p.z))
        rings.append(ring)

    _loft_rings(bm, rings, cap_start=True, cap_end=True, uv_layer=uv_layer)
    return _create_mesh_obj(name, bm, collection, [mats["talons"]])
