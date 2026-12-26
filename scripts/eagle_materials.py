"""
PBR Material Library for EAGLE - Golden Eagle (Aquila chrysaetos daphanea)
Creates Principled BSDF materials backed by image textures in textures/
for full Blender, GLB, and Godot 4 compatibility.
"""

import os
import bpy

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(BASE_DIR, "textures")


def _load_image(filename: str, colorspace: str = "sRGB"):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing texture file: {path}")
    for img in bpy.data.images:
        if os.path.abspath(img.filepath) == os.path.abspath(path):
            img.colorspace_settings.name = colorspace
            return img
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = colorspace
    return img


def _make_pbr_material(
    name: str,
    albedo_file: str = None,
    albedo_color: tuple = (0.2, 0.14, 0.1, 1.0),
    roughness_file: str = None,
    roughness_val: float = 0.65,
    normal_file: str = None,
    normal_strength: float = 0.7,
    metallic: float = 0.0,
    specular: float = 0.35,
    coat_weight: float = 0.0,
):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name=name)

    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-600, 0)

    if albedo_file:
        tex_alb = nt.nodes.new("ShaderNodeTexImage")
        tex_alb.location = (-260, 220)
        tex_alb.image = _load_image(albedo_file, "sRGB")
        nt.links.new(tex_coord.outputs["UV"], tex_alb.inputs["Vector"])
        nt.links.new(tex_alb.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = albedo_color

    if roughness_file:
        tex_rgh = nt.nodes.new("ShaderNodeTexImage")
        tex_rgh.location = (-260, -40)
        tex_rgh.image = _load_image(roughness_file, "Non-Color")
        nt.links.new(tex_coord.outputs["UV"], tex_rgh.inputs["Vector"])
        nt.links.new(tex_rgh.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = roughness_val

    if normal_file:
        tex_nrm = nt.nodes.new("ShaderNodeTexImage")
        tex_nrm.location = (-360, -320)
        tex_nrm.image = _load_image(normal_file, "Non-Color")
        nrm_map = nt.nodes.new("ShaderNodeNormalMap")
        nrm_map.location = (-40, -320)
        nrm_map.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_coord.outputs["UV"], tex_nrm.inputs["Vector"])
        nt.links.new(tex_nrm.outputs["Color"], nrm_map.inputs["Color"])
        nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_all_materials() -> dict:
    """Create and return dictionary of all Golden Eagle PBR materials."""
    mats = {}

    mats["body"] = _make_pbr_material(
        "Mat_Eagle_Body",
        albedo_file="feather_body_albedo.png",
        roughness_file="feather_body_roughness.png",
        normal_file="feather_body_normal.png",
        normal_strength=0.65,
        specular=0.28,
    )

    mats["nape"] = _make_pbr_material(
        "Mat_Eagle_Nape",
        albedo_file="feather_nape_albedo.png",
        roughness_file="feather_body_roughness.png",
        normal_file="feather_nape_normal.png",
        normal_strength=0.75,
        specular=0.35,
    )

    mats["flight"] = _make_pbr_material(
        "Mat_Eagle_Flight",
        albedo_file="feather_flight_albedo.png",
        roughness_file="feather_flight_roughness.png",
        normal_file="feather_flight_normal.png",
        normal_strength=0.80,
        specular=0.30,
    )

    mats["beak"] = _make_pbr_material(
        "Mat_Eagle_Beak",
        albedo_file="beak_keratin_albedo.png",
        roughness_file="beak_keratin_roughness.png",
        specular=0.55,
        coat_weight=0.25,
    )

    mats["cere"] = _make_pbr_material(
        "Mat_Eagle_Cere",
        albedo_color=(0.86, 0.62, 0.08, 1.0),
        roughness_val=0.45,
        specular=0.45,
    )

    mats["scales"] = _make_pbr_material(
        "Mat_Eagle_Leg_Scales",
        albedo_file="leg_scales_albedo.png",
        roughness_file="leg_scales_roughness.png",
        normal_file="leg_scales_normal.png",
        normal_strength=0.85,
        specular=0.42,
    )

    mats["talons"] = _make_pbr_material(
        "Mat_Eagle_Talons",
        albedo_file="talon_keratin_albedo.png",
        roughness_file="talon_keratin_roughness.png",
        specular=0.65,
        coat_weight=0.35,
    )

    mats["eye_iris"] = _make_pbr_material(
        "Mat_Eagle_Eye_Amber",
        albedo_file="eye_amber_albedo.png",
        roughness_val=0.06,
        specular=0.85,
        coat_weight=0.90,
    )

    mats["eyelid"] = _make_pbr_material(
        "Mat_Eagle_Eyelid",
        albedo_color=(0.14, 0.11, 0.09, 1.0),
        roughness_val=0.55,
        specular=0.30,
    )

    return mats
