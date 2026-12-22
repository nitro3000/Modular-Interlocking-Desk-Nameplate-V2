#!/usr/bin/env python3
"""
Modular Snap-On Mr. Freeze Logo Emblem Generator (Face-Down Flush 4-Color Inlay)
Designed for the 14-track 4.50 mm horizontal groove Kisko Desktop Nameplate Stand.

Verified Fit Tolerance: Standard (delta = 0.00 mm)
Print Orientation     : FACE-DOWN on Z=0 PEI plate with upward-pointing snap railings
                        (rigid 180° Y-rotation, det = +1 -> ZERO mirroring!)
Flush Inlay Depth     : Equal 0.80 mm (4 layers @ 0.20 mm) for ALL 4 colors (non-embossed!)
  - Slot 1: Sky Blue   (#3898EC)  — frost accents, outer die-cut border, 0.44 mm backing & snap rails
  - Slot 2: Pure White (#F7F7F7)  — snow caps, wave foam, swoosh highlight
  - Slot 3: Bright Red (#D92626)  — bold "Mr. Freeze" lettering
  - Slot 4: Dark Navy  (#113C8A)  — crisp letter outlines & contrast shadow
"""

import argparse
import os
import time

import manifold3d as m3d
import numpy as np
from PIL import Image
from scipy import ndimage
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union
from skimage import color, morphology

import generate_modular_nameplate as mod
import generate_nameplate as base_cad
from kobra_x_profiles import project_settings as kobra_x_project_settings
from orca_3mf import export_orca_project_3mf

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_BUNDLED_LOGO = os.path.join(_SCRIPT_DIR, "assets", "MrFreeze.webp")
DEFAULT_MRFREEZE_IMAGE = (
    _BUNDLED_LOGO
    if os.path.exists(_BUNDLED_LOGO)
    else "/home/antigravity/upload/b86e2a69-018d-4815-aa21-0b0908dda933/MrFreeze.webp"
)

# 5-track vertical fit: 22.00 mm tall inside 5 x 4.50 = 22.50 mm (rows k = 9..13)
MR_FREEZE_H_MM = 22.00
MR_FREEZE_SNAP_DELTA = 0.00  # Confirmed best fit from real-world snap test coupon!


def extract_mr_freeze_layers(image_path: str):
    """
    Extract crisp, space-filling 4-color flush inlay vectors from MrFreeze.webp (RGBA).
    Returns dict with keys: outer, red, dark_blue, white, sky_blue.
    """
    im = Image.open(image_path).convert("RGBA")
    W0, H0 = im.size
    SCALE = 3
    im_hi = im.resize((W0 * SCALE, H0 * SCALE), Image.Resampling.LANCZOS)
    arr = np.array(im_hi)
    H_img, W_img = arr.shape[:2]

    rgb = arr[..., :3]
    alpha = arr[..., 3]
    hsv = color.rgb2hsv(rgb / 255.0)
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    yy, xx = np.mgrid[0:H_img, 0:W_img]

    # Exclude the tiny bottom-right ® mark (too fine for 0.4 mm nozzle at 22 mm badge height)
    r_excl = (xx > W_img * 0.955) & (yy > H_img * 0.525)
    fg = (alpha > 120) & (~r_excl)

    # Outer die-cut shield from alpha > 80 (solid silhouette with zero internal holes)
    shield_raw = (alpha > 80) & (~r_excl)
    shield_mask = ndimage.binary_fill_holes(morphology.closing(shield_raw, morphology.disk(10)))
    # Remove any detached specks before dilating
    shield_mask = morphology.remove_small_objects(shield_mask, max_size=500)
    shield_mask = ndimage.binary_fill_holes(morphology.dilation(shield_mask, morphology.disk(7)))

    poly_shield = base_cad._mask_to_shapely(shield_mask, simplify_tol=1.8, smooth_iters=2, min_area=500)
    if isinstance(poly_shield, MultiPolygon):
        poly_shield = max(poly_shield.geoms, key=lambda g: g.area)
    poly_shield = Polygon(poly_shield.exterior).buffer(0)

    # 1. Red ("Mr. Freeze" bold letters)
    red_mask = ((H < 0.05) | (H > 0.92)) & (S > 0.42) & (V > 0.35) & fg
    red_mask = morphology.closing(red_mask, morphology.disk(2))
    red_mask = morphology.remove_small_objects(red_mask, max_size=60)
    poly_red = base_cad._mask_to_shapely(red_mask, simplify_tol=1.2, smooth_iters=1, min_area=40)
    poly_red = poly_red.intersection(poly_shield.buffer(-3.0)).buffer(0)

    # 2. Dark Navy Blue (letter outlines — dilated slightly for >= 0.55 mm stroke on 0.4 mm nozzle)
    navy_mask = (H >= 0.54) & (H <= 0.72) & (S > 0.32) & (V <= 0.60) & fg
    navy_mask = morphology.dilation(navy_mask, morphology.disk(2))
    navy_mask = morphology.remove_small_objects(navy_mask, max_size=40)
    poly_navy = base_cad._mask_to_shapely(navy_mask, simplify_tol=1.2, smooth_iters=1, min_area=30)
    poly_navy = poly_navy.intersection(poly_shield.buffer(-1.5)).difference(poly_red).buffer(0)

    # 3. White (snow caps, wave foam, swoosh highlights)
    white_mask = (S < 0.24) & (V > 0.76) & fg
    white_mask = morphology.closing(white_mask, morphology.disk(2))
    white_mask = morphology.remove_small_objects(white_mask, max_size=45)
    white_mask = morphology.remove_small_holes(white_mask, max_size=80)
    poly_white = base_cad._mask_to_shapely(white_mask, simplify_tol=1.2, smooth_iters=1, min_area=30)
    poly_white = poly_white.intersection(poly_shield.buffer(-2.0)).difference(poly_red.union(poly_navy)).buffer(0)

    # 4. Sky Blue (fills remainder of die-cut shield + frost splashes + outer border)
    poly_sky_blue = poly_shield.difference(unary_union([poly_red, poly_navy, poly_white])).buffer(0)

    return {
        "outer": poly_shield,
        "red": poly_red,
        "dark_blue": poly_navy,
        "white": poly_white,
        "sky_blue": poly_sky_blue,
    }


def save_2d_vector_check(layers: dict, out_png: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    def add_geom(ax, geom, facecolor):
        geoms = list(geom.geoms) if isinstance(geom, MultiPolygon) else ([geom] if not geom.is_empty else [])
        for poly in geoms:
            if not isinstance(poly, Polygon) or poly.is_empty:
                continue
            verts, codes = [], []
            for ring in [poly.exterior] + list(poly.interiors):
                coords = np.asarray(ring.coords)
                if len(coords) < 3:
                    continue
                verts.extend(coords)
                codes.append(Path.MOVETO)
                codes.extend([Path.LINETO] * (len(coords) - 2))
                codes.append(Path.CLOSEPOLY)
            if verts:
                ax.add_patch(PathPatch(Path(verts, codes), facecolor=facecolor, edgecolor="none"))

    b = layers["outer"].bounds
    fig, ax = plt.subplots(1, 1, figsize=(12, 4.5), dpi=140, facecolor="#CBD5E1")
    ax.set_facecolor("#CBD5E1")
    add_geom(ax, layers["sky_blue"], "#3898EC")
    add_geom(ax, layers["dark_blue"], "#113C8A")
    add_geom(ax, layers["white"], "#F7F7F7")
    add_geom(ax, layers["red"], "#D92626")
    ax.set_xlim(b[0] - 25, b[2] + 25)
    ax.set_ylim(b[1] - 25, b[3] + 25)
    ax.set_aspect("equal")
    ax.set_title("Mr. Freeze 4-Color Flush Inlay Vector Check (Sky Blue, White, Red, Dark Navy)", fontweight="bold")
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(out_png, dpi=140, bbox_inches="tight")
    plt.close(fig)


def build_mr_freeze_element(image_path: str, info: dict, delta: float = MR_FREEZE_SNAP_DELTA):
    layers = extract_mr_freeze_layers(image_path)
    ob = layers["outer"].bounds
    raw_w, raw_h = ob[2] - ob[0], ob[3] - ob[1]
    scale = MR_FREEZE_H_MM / raw_h
    badge_w = raw_w * scale
    badge_h = MR_FREEZE_H_MM

    # Installed reference pose: top-left 5 tracks (rows k = 9..13, vertically centered inside 22.50 mm band)
    u0 = -info["u_groove_half"] + 2.2
    v0 = info["v_grid_base"] + 9.0 * mod.GROOVE_PITCH_MM + 0.25

    def to_cs(key):
        return base_cad.shapely_to_cross_section(
            layers[key],
            scale_x=scale,
            scale_y=scale,
            offset_x=u0 - ob[0] * scale,
            offset_y=v0 - ob[1] * scale,
        )

    cs_outer = to_cs("outer")
    cs_red = to_cs("red")
    cs_dark_blue = to_cs("dark_blue") - cs_red
    cs_white = to_cs("white") - cs_red - cs_dark_blue
    cs_sky_inlay = cs_outer - cs_red - cs_dark_blue - cs_white

    # Back rails on the 5 covered tracks (rows k = 9..13) with localized snap windows on rows 1 & 3 (k=10, 12)
    grooves = info["groove_vcs"][9:14]
    snap_rows = {grooves[1], grooves[3]}
    snap_wins = [
        (u0 + 12.0, u0 + 28.0),
        (u0 + badge_w - 26.0, u0 + badge_w - 10.0),
    ]
    rib_parts = []
    snap_clips = 0
    for vc in grooves:
        r_m, n_s = mod.add_back_snap_ribs(
            cs_outer,
            [vc],
            delta=delta,
            snap_x_windows=(snap_wins if vc in snap_rows else []),
            min_snap_len=3.2,
        )
        if r_m.volume() > 1e-4:
            rib_parts.append(r_m)
        snap_clips += n_s

    assert snap_clips >= 4, f"Expected >= 4 localized snap clips, got {snap_clips}"
    m_ribs = m3d.Manifold.batch_boolean(rib_parts, m3d.OpType.Add)
    m_backing = cs_outer.extrude(mod.INLAY_BACKING_MM).translate([0.0, 0.0, mod.W_BODY_START])

    # Equal 0.80 mm (4 layers @ 0.20 mm) flush non-embossed inlay for ALL 4 colors!
    m_red_inlay = cs_red.extrude(mod.INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, mod.W_INLAY_START])
    m_dark_inlay = cs_dark_blue.extrude(mod.INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, mod.W_INLAY_START])
    m_white_inlay = cs_white.extrude(mod.INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, mod.W_INLAY_START])
    m_sky_inlay = cs_sky_inlay.extrude(mod.INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, mod.W_INLAY_START])

    # Strict boolean disjointness across all 4 parts
    m_sky_face = m_ribs + m_backing + m_sky_inlay
    m_white_face = m_white_inlay - m_sky_face
    m_red_face = m_red_inlay - m_sky_face - m_white_face
    m_dark_face = m_dark_inlay - m_sky_face - m_white_face - m_red_face

    cx = u0 + 0.5 * badge_w
    cy = v0 + 0.5 * badge_h
    face_parts = {
        "sky_blue": m_sky_face,
        "white": m_white_face,
        "red": m_red_face,
        "dark_blue": m_dark_face,
    }
    print_parts = {
        k: mod.face_to_facedown_bed(v, cx, cy, mod.W_FRONT_FLUSH) for k, v in face_parts.items()
    }
    meta = {
        "badge_w": badge_w,
        "badge_h": badge_h,
        "u0": u0,
        "v0": v0,
        "snap_clips": snap_clips,
        "delta_mm": delta,
    }
    return layers, print_parts, face_parts, meta


def main():
    parser = argparse.ArgumentParser(description="Generate Snap-On Face-Down 4-Color Mr. Freeze Logo Element")
    parser.add_argument("--logo", default=DEFAULT_MRFREEZE_IMAGE, help="Path to MrFreeze.webp")
    parser.add_argument("--outdir", default="/home/antigravity/modular_nameplate", help="Output directory")
    parser.add_argument("--snap-delta", type=float, default=MR_FREEZE_SNAP_DELTA, help="Snap delta mm (default 0.00 verified Standard)")
    parser.add_argument("--check-png", default=None, help="Optional path to save 2D vector check PNG")
    parser.add_argument("--check-only", action="store_true", help="Only extract vectors and save 2D check PNG")
    args = parser.parse_args()

    t0 = time.time()
    if args.check_only:
        layers = extract_mr_freeze_layers(args.logo)
        out_png = args.check_png or "mr_freeze_inlay_check.png"
        os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
        save_2d_vector_check(layers, out_png)
        ob = layers["outer"].bounds
        w_mm = (ob[2] - ob[0]) * (MR_FREEZE_H_MM / (ob[3] - ob[1]))
        print(f"2D check saved -> {out_png} | Aspect={(ob[2]-ob[0])/(ob[3]-ob[1]):.3f} -> {w_mm:.1f} x {MR_FREEZE_H_MM:.1f} mm")
        return

    os.makedirs(args.outdir, exist_ok=True)
    logo_parts_dir = os.path.join(args.outdir, "logo_parts")
    assembled_ref_dir = os.path.join(args.outdir, "assembled_preview_ref")
    os.makedirs(logo_parts_dir, exist_ok=True)
    os.makedirs(assembled_ref_dir, exist_ok=True)

    print("1/3 Building grooved stand reference & extracting Mr. Freeze 4-color flush inlay...")
    stand_m, _, _, mat_face, info = mod.build_grooved_stand_and_drawer()
    layers, print_parts, face_parts, meta = build_mr_freeze_element(args.logo, info, delta=args.snap_delta)
    if args.check_png:
        save_2d_vector_check(layers, args.check_png)

    # Strict boolean overlap & seated collision audit
    keys = ["sky_blue", "white", "red", "dark_blue"]
    max_ov = 0.0
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            ov = (print_parts[keys[i]] ^ print_parts[keys[j]]).volume()
            max_ov = max(max_ov, ov)
    world_all = (
        face_parts["sky_blue"] + face_parts["white"] + face_parts["red"] + face_parts["dark_blue"]
    ).transform(mat_face)
    stand_coll = (stand_m ^ world_all).volume()
    print(
        f"    Mr. Freeze badge : {meta['badge_w']:.1f} x {meta['badge_h']:.1f} mm (5 tracks, delta={meta['delta_mm']:.2f} mm, "
        f"snap_clips={meta['snap_clips']}, max_color_overlap={max_ov:.5f} mm^3, stand_coll={stand_coll:.5f} mm^3)"
    )
    assert max_ov < 1e-4, f"Color overlap detected: {max_ov:.5f} mm^3"
    assert stand_coll < 0.05, f"Stand collision detected: {stand_coll:.5f} mm^3"

    print("2/3 Exporting individual color STLs, installed preview refs & Kobra X 4-color project 3MF...")
    tm_parts = {k: base_cad.manifold_to_trimesh(m) for k, m in print_parts.items()}
    for k, tm_p in tm_parts.items():
        assert tm_p.is_watertight and tm_p.is_volume, f"Part '{k}' is not watertight/valid volume!"

    stl_map = {
        "sky_blue": "3c_mr_freeze_slot1_sky_blue.stl",
        "white": "3c_mr_freeze_slot2_white.stl",
        "red": "3c_mr_freeze_slot3_red.stl",
        "dark_blue": "3c_mr_freeze_slot4_dark_blue.stl",
    }
    for k, fn in stl_map.items():
        tm_parts[k].export(os.path.join(logo_parts_dir, fn))
        base_cad.manifold_to_trimesh(face_parts[k].transform(mat_face)).export(
            os.path.join(assembled_ref_dir, f"mr_freeze_installed_{k}.stl")
        )

    cols = ["#3898EC", "#F7F7F7", "#D92626", "#113C8A"]
    p_3mf = os.path.join(args.outdir, "3c_mr_freeze_4color_kobra_x.3mf")
    export_orca_project_3mf(
        [
            {
                "name": "Mr_Freeze_FaceDown_RailsUp_4Color",
                "parts": [
                    {"name": "Slot1_SkyBlue_Frost_Border_And_Upward_Snap_Rails", "mesh": tm_parts["sky_blue"], "extruder": 1},
                    {"name": "Slot2_White_SnowCaps_Wave_Flush_4Layers", "mesh": tm_parts["white"], "extruder": 2},
                    {"name": "Slot3_Red_MrFreeze_Letters_Flush_4Layers", "mesh": tm_parts["red"], "extruder": 3},
                    {"name": "Slot4_DarkNavy_Outlines_Flush_4Layers", "mesh": tm_parts["dark_blue"], "extruder": 4},
                ],
            }
        ],
        cols,
        p_3mf,
        title="Mr. Freeze Snap-On Logo (Face-Down Flush 4-Color, Standard 0.00mm Snap, Railings Up)",
        project_settings=kobra_x_project_settings(cols),
    )

    print("3/3 Running full manifold & support-free overhang verification audit...")
    tm_union = base_cad.manifold_to_trimesh(
        print_parts["sky_blue"] + print_parts["white"] + print_parts["red"] + print_parts["dark_blue"]
    )
    base_cad.audit_mesh("3c_mr_freeze_4color (Face-Down Z=0, Railings UP)", tm_union, check_overhangs=True)
    print(f"\nExported Mr. Freeze element in {time.time() - t0:.2f}s -> {p_3mf} ({os.path.getsize(p_3mf)/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
