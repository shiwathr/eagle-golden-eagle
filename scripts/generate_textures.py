#!/usr/bin/env python3
"""
PBR Texture Generator for EAGLE - Golden Eagle (Aquila chrysaetos daphanea)
Generates realistic procedural-painted 2D texture maps (Albedo, Normal, Roughness)
in EAGLE_GOLDEN_EAGLE/textures/ for full GLB & Godot 4 compatibility.
"""

import os
import math
import numpy as np
from PIL import Image, ImageFilter

TEX_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def height_to_normal(height: np.ndarray, strength: float = 3.0) -> Image.Image:
    """Convert a float32 [0,1] heightmap to an RGB tangent-space normal map."""
    h = height.astype(np.float32)
    dy, dx = np.gradient(h)
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(h)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx /= norm
    ny /= norm
    nz /= norm
    rgb = np.stack([
        ((nx * 0.5 + 0.5) * 255.0),
        ((ny * 0.5 + 0.5) * 255.0),
        ((nz * 0.5 + 0.5) * 255.0),
    ], axis=-1).clip(0, 255).astype(np.uint8)
    return Image.fromarray(rgb, mode="RGB")


def fbm_noise(h: int, w: int, octaves: int = 4, seed: int = 42) -> np.ndarray:
    """Fast multi-octave value noise using numpy + PIL bicubic upsampling."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total_amp = 0.0
    for i in range(octaves):
        scale = max(4, min(h, w) // (2 ** (octaves - i + 1)))
        gh = max(2, h // scale)
        gw = max(2, w // scale)
        grid = rng.random((gh, gw), dtype=np.float32)
        img = Image.fromarray((grid * 255).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BICUBIC)
        acc += (np.asarray(img, dtype=np.float32) / 255.0) * amp
        total_amp += amp
        amp *= 0.5
    return acc / total_amp


def generate_feather_textures(
    name: str,
    size: int,
    base_rgb: tuple,
    tip_rgb: tuple,
    shaft_rgb: tuple,
    barring: bool = False,
    seed: int = 10,
):
    """Generate Albedo, Normal, and Roughness maps for feather plumage."""
    h, w = size, size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = x / (w - 1)  # 0..1 across width (0.5 = rachis/shaft)
    v = y / (h - 1)  # 0..1 base to tip (0=top/tip or base depending on UV; v=0 base, v=1 tip)

    noise_fine = fbm_noise(h, w, octaves=5, seed=seed)
    noise_coarse = fbm_noise(h, w, octaves=3, seed=seed + 100)

    # Diagonal barbule angle from central rachis (u=0.5)
    dist_from_shaft = np.abs(u - 0.5) * 2.0
    barb_coord = (v * 90.0 - dist_from_shaft * 28.0) + noise_fine * 2.2
    barbs = 0.5 + 0.5 * np.sin(barb_coord * math.pi * 2.0)
    barbs = barbs * 0.6 + 0.4 * (0.5 + 0.5 * np.sin(barb_coord * math.pi * 4.0 + noise_fine * 3.0))

    # Central rachis (shaft) mask
    shaft_width = 0.035 * (1.0 - 0.65 * v)
    shaft_mask = np.clip(1.0 - dist_from_shaft / (shaft_width + 1e-5), 0.0, 1.0)

    # Color gradient base -> tip + organic mottling
    t = np.clip(v * 0.85 + (noise_coarse - 0.5) * 0.35, 0.0, 1.0)
    albedo = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        albedo[:, :, c] = base_rgb[c] * (1.0 - t) + tip_rgb[c] * t

    # Subtle paler/darker barring for flight & tail feathers
    if barring:
        bar_wave = 0.5 + 0.5 * np.sin((v * 14.0 + noise_coarse * 0.8) * math.pi * 2.0)
        bar_strength = (1.0 - v * 0.7) * 0.18
        bar_factor = (1.0 - bar_strength + bar_wave * bar_strength * 1.4)[:, :, None]
        albedo *= bar_factor

    # Apply barbule micro-contrast
    albedo *= (0.86 + 0.24 * barbs[:, :, None])
    albedo *= (0.90 + 0.20 * noise_fine[:, :, None])

    # Blend shaft
    for c in range(3):
        albedo[:, :, c] = albedo[:, :, c] * (1.0 - shaft_mask) + shaft_rgb[c] * shaft_mask

    albedo_img = Image.fromarray(albedo.clip(0, 255).astype(np.uint8), mode="RGB")
    albedo_img.save(os.path.join(TEX_DIR, f"{name}_albedo.png"))

    # Height for normal map: barbs + raised central rachis
    height = barbs * 0.35 + noise_fine * 0.15 + shaft_mask * 0.65
    normal_img = height_to_normal(height, strength=4.5)
    normal_img.save(os.path.join(TEX_DIR, f"{name}_normal.png"))

    # Roughness map: feathers have satin-matte sheen (0.58 - 0.78), shaft slightly glossier (0.42)
    rough = 0.68 - 0.10 * barbs + (noise_coarse - 0.5) * 0.10
    rough = rough * (1.0 - shaft_mask) + 0.42 * shaft_mask
    rough_img = Image.fromarray((rough.clip(0.25, 0.92) * 255).astype(np.uint8), mode="L")
    rough_img.save(os.path.join(TEX_DIR, f"{name}_roughness.png"))


def generate_body_plumage(size: int = 1024):
    """Dark chocolate-umber Golden Eagle body plumage with subtle golden-brown feather edging."""
    generate_feather_textures(
        name="feather_body",
        size=size,
        base_rgb=(54, 37, 25),     # Deep umber brown
        tip_rgb=(38, 25, 17),      # Dark espresso brown
        shaft_rgb=(28, 19, 13),    # Dark shaft
        barring=False,
        seed=11,
    )


def generate_nape_plumage(size: int = 1024):
    """Signature Golden Eagle golden-ochre / tawny-gold nape & crown hackle feathers."""
    generate_feather_textures(
        name="feather_nape",
        size=size,
        base_rgb=(110, 74, 34),    # Warm bronze-brown base
        tip_rgb=(214, 162, 72),    # Luminous golden-ochre tips
        shaft_rgb=(168, 120, 54),  # Golden-tan shaft
        barring=False,
        seed=22,
    )


def generate_flight_plumage(size: int = 1024):
    """Deep blackish-brown primaries, secondaries & rectrices with subtle basal barring."""
    generate_feather_textures(
        name="feather_flight",
        size=size,
        base_rgb=(62, 47, 36),     # Dark warm gray-brown base
        tip_rgb=(24, 19, 16),      # Deep slate-blackish brown tips
        shaft_rgb=(32, 25, 20),    # Dark horn shaft
        barring=True,
        seed=33,
    )


def generate_leg_scales(size: int = 1024):
    """Golden-yellow reticulated & scutellate reptilian toe scales."""
    h, w = size, size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    noise = fbm_noise(h, w, octaves=4, seed=44)

    # Scute / scale grid via Voronoi-like sine cell pattern
    sx = np.sin((x / w * 18.0 + noise * 1.2) * math.pi * 2.0)
    sy = np.sin((y / h * 26.0 + noise * 1.2) * math.pi * 2.0)
    cell = np.clip(0.5 + 0.5 * (sx * sy), 0.0, 1.0)
    cell = np.power(cell, 0.55)

    base = np.array([218, 168, 42], dtype=np.float32)   # Rich raptor yellow
    crevice = np.array([138, 96, 22], dtype=np.float32) # Darker ochre in scale grooves
    albedo = crevice[None, None, :] * (1.0 - cell[:, :, None]) + base[None, None, :] * cell[:, :, None]
    albedo *= (0.90 + 0.20 * noise[:, :, None])

    Image.fromarray(albedo.clip(0, 255).astype(np.uint8), mode="RGB").save(
        os.path.join(TEX_DIR, "leg_scales_albedo.png")
    )
    height_to_normal(cell * 0.8 + noise * 0.2, strength=6.0).save(
        os.path.join(TEX_DIR, "leg_scales_normal.png")
    )
    rough = 0.55 - 0.15 * cell + noise * 0.08
    Image.fromarray((rough.clip(0.25, 0.85) * 255).astype(np.uint8), mode="L").save(
        os.path.join(TEX_DIR, "leg_scales_roughness.png")
    )


def generate_beak_keratin(size: int = 1024):
    """Dark horn-slate beak gradient + yellow cere."""
    h, w = size, size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    v = y / (h - 1)
    noise = fbm_noise(h, w, octaves=4, seed=55)

    # Longitudinal keratin striations
    striations = fbm_noise(h // 4, w, octaves=3, seed=56)
    striations = np.asarray(
        Image.fromarray((striations * 255).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0

    # Slate-blue base -> dark charcoal-black hooked tip
    base_col = np.array([78, 82, 88], dtype=np.float32)
    tip_col = np.array([22, 22, 24], dtype=np.float32)
    t = np.clip(v * 1.15 + (noise - 0.5) * 0.15, 0.0, 1.0)
    albedo = base_col[None, None, :] * (1.0 - t[:, :, None]) + tip_col[None, None, :] * t[:, :, None]
    albedo *= (0.88 + 0.22 * striations[:, :, None])

    Image.fromarray(albedo.clip(0, 255).astype(np.uint8), mode="RGB").save(
        os.path.join(TEX_DIR, "beak_keratin_albedo.png")
    )
    rough = 0.34 + 0.14 * noise - 0.08 * t
    Image.fromarray((rough.clip(0.2, 0.65) * 255).astype(np.uint8), mode="L").save(
        os.path.join(TEX_DIR, "beak_keratin_roughness.png")
    )


def generate_talon_keratin(size: int = 512):
    """Jet-black glossy-satin keratin for eagle talons."""
    h, w = size, size
    noise = fbm_noise(h, w, octaves=4, seed=66)
    albedo = np.full((h, w, 3), 18.0, dtype=np.float32) + noise[:, :, None] * 14.0
    Image.fromarray(albedo.clip(0, 255).astype(np.uint8), mode="RGB").save(
        os.path.join(TEX_DIR, "talon_keratin_albedo.png")
    )
    rough = 0.26 + noise * 0.14
    Image.fromarray((rough.clip(0.15, 0.5) * 255).astype(np.uint8), mode="L").save(
        os.path.join(TEX_DIR, "talon_keratin_roughness.png")
    )


def generate_eye_amber(size: int = 512):
    """Realistic Golden Eagle amber-hazel iris with radial fibers, limbal ring, and black pupil."""
    h, w = size, size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (w - 1) * 0.5, (h - 1) * 0.5
    dx = (x - cx) / (w * 0.5)
    dy = (y - cy) / (h * 0.5)
    r = np.sqrt(dx * dx + dy * dy)
    theta = np.arctan2(dy, dx)

    noise = fbm_noise(h, w, octaves=4, seed=77)
    radial = 0.5 + 0.5 * np.sin(theta * 42.0 + noise * 4.0)

    # Pupil (r < 0.34), Amber iris (0.34..0.82), Dark limbal ring (0.82..1.0)
    iris_inner = np.array([218, 148, 28], dtype=np.float32)  # Bright golden-amber
    iris_outer = np.array([128, 72, 16], dtype=np.float32)   # Deep hazel-brown outer ring
    t_iris = np.clip((r - 0.34) / 0.48, 0.0, 1.0)
    col = iris_inner[None, None, :] * (1.0 - t_iris[:, :, None]) + iris_outer[None, None, :] * t_iris[:, :, None]
    col *= (0.78 + 0.38 * radial[:, :, None])

    # Pupil mask
    pupil_mask = np.clip((0.35 - r) * 35.0, 0.0, 1.0)
    col *= (1.0 - pupil_mask[:, :, None])

    # Dark limbal ring
    limbal_mask = np.clip((r - 0.80) * 15.0, 0.0, 1.0)
    col = col * (1.0 - limbal_mask[:, :, None]) + np.array([15, 10, 8], dtype=np.float32) * limbal_mask[:, :, None]

    Image.fromarray(col.clip(0, 255).astype(np.uint8), mode="RGB").save(
        os.path.join(TEX_DIR, "eye_amber_albedo.png")
    )


def main():
    print("Generating Golden Eagle PBR textures in:", TEX_DIR)
    generate_body_plumage(1024)
    generate_nape_plumage(1024)
    generate_flight_plumage(1024)
    generate_leg_scales(1024)
    generate_beak_keratin(1024)
    generate_talon_keratin(512)
    generate_eye_amber(512)
    print("Generated textures:", sorted(os.listdir(TEX_DIR)))


if __name__ == "__main__":
    main()
