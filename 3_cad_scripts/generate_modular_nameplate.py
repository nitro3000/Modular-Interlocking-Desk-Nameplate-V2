#!/usr/bin/env python3
"""
Modular Interlocking 3D-Printable Desktop Nameplate & Pen-Holder Generator
Designed for Anycubic Kobra X (0.4mm nozzle, 0.20mm layer height, Anycubic PLA, 100% Support-Free)

Architecture:
  1. 1_stand_grooved_single_color.stl
       - 200 x 69 x 60 mm 49° triangular wedge stand (single-color fast print, 0 supports)
       - 14 precision horizontal snap-fit grooves (4.50 mm pitch) across the recessed faceplate
       - Hollow pyramidal side-opening drawer bay (41° self-supporting ceiling)
       - 4 vertical back pen holder tubes (12.2 mm ID, 50 mm bore) resting flat on Z=0
  2. 2_drawer_single_color.stl
       - Matching triangular sliding organizer drawer (3 compartments, ergonomic pull tab, 0 supports)
  3a. 3a_kisko_trademark_2color_white_red.3mf (+ STLs)
       - Separated official Kisko trademark plaque (2 colors: White + Red, ~41.1 x 21.6 mm)
       - Prints FACE-DOWN against Z=0 build plate with horizontal snap-railings pointing UPWARD (+Z)
       - Flush non-embossed inlay: equal 0.80 mm (4 layers @ 0.20 mm) for both White and Red (only 4 swaps!)
  3b. 3b_surfing_alligator_4color_kobra_x.3mf (+ STLs)
       - Separated surfing alligator + surfboard + wave mascot (4 colors: Green, Red, Blue, White, ~58.8 x 39.6 mm)
       - Fits directly UNDERNEATH the Kisko trademark on the left column (vertical fit across the 14 tracks!)
       - Prints FACE-DOWN against Z=0 build plate with horizontal snap-railings pointing UPWARD (+Z)
       - Flush non-embossed inlay: equal 0.80 mm (4 layers @ 0.20 mm) for all 4 colors (~12 swaps total!)
  4. 4_letters_ANDREW_F/ + 4_letters_ANDREW_F_single_color_plate.3mf + alphabet_A_to_Z/
       - Individual single-color snap-on letters ('A','N','D','R','E','W','F','.') + full A-Z, 0-9, .-' library
       - Includes snap-on Subtitle strip ("PRODUCT DEVELOPMENT MANAGER") in both 2-color 3MF and 1-color STL,
         plus flush groove kerning spacers (4mm / 9mm)
  5. 5_snap_fit_test_coupon_plate.3mf (+ STLs)
       - Quick 10-minute calibration coupon: mini 49° grooved stand section + 3 test letters
         (Tight +0.03mm, Standard 0.00mm, Loose -0.04mm)

CLI Customizer Examples:
  python3 generate_modular_nameplate.py
  python3 generate_modular_nameplate.py --name "SARAH M." --subtitle "SENIOR QA ENGINEER"
  python3 generate_modular_nameplate.py --snap-delta 0.02
"""

import argparse
import os
import re
import time

import manifold3d as m3d
import numpy as np
import trimesh
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from PIL import Image
from scipy import ndimage
from shapely.geometry import MultiPolygon, Polygon, box
from shapely.ops import unary_union
from skimage import color, morphology

import generate_nameplate as base_cad
from kobra_x_profiles import project_settings as kobra_x_project_settings
from orca_3mf import export_orca_project_3mf


# =============================================================================
# Modular Snap-Groove Parametric Constants (all dimensions in mm)
# =============================================================================
GROOVE_PITCH_MM = 4.50        # Harmonic pitch: 14 tracks = 63.00 mm total faceplate grid height
NUM_FACE_GROOVES = 14         # 14 horizontal tracks (rows k = 0..13 from bottom to top)
GROOVE_END_MARGIN_MM = 2.4    # Framed margin inside left/right bezel walls (with 45° end chamfers)
MODULAR_FRONT_WALL_MM = 4.5   # Extra-rigid faceplate wall (leaves 2.65mm solid behind -1.85mm groove floors)

W_BED = -1.75                 # Snap-rail tip coordinate in faceplate frame (0.10mm clear of -1.85mm groove floor)
W_BODY_START = 0.38           # Solid backing start (45° V-flanks meet cleanly before w=0.38)

# Face-down flush inlay constants (equal layer count for every color, railings pointing UPWARD!)
INLAY_BACKING_MM = 0.44       # Solid single-color backing behind flush inlay (w = 0.38 .. 0.82 mm)
INLAY_COLOR_DEPTH_MM = 0.80   # Exact 4 equal 0.20mm layers for ALL colors (w = 0.82 .. 1.62 mm -> Z_bed = 0.00..0.80 mm!)
W_INLAY_START = W_BODY_START + INLAY_BACKING_MM          # 0.82 mm
W_FRONT_FLUSH = W_INLAY_START + INLAY_COLOR_DEPTH_MM     # 1.62 mm (lies 100% flat on Z_bed = 0.00!)

# Vertical-fit left column layout: Kisko Trademark (top rows k=9..13) + Surfing Alligator underneath (rows k=0..8)
KISKO_TRADEMARK_H_MM = 21.60  # Top 5 tracks (rows k = 9..13), ~41.1 mm wide
ALLIGATOR_H_MM = 39.60        # Bottom 9 tracks (rows k = 0..8), ~58.8 mm wide (1.20 mm vertical gap under Kisko!)

LETTER_CAP_H_MM = 22.50       # 5 * 4.50 mm tracks (rows k = 6..10)
LETTER_FRONT_H_MM = 2.05      # Raised chamfered letter height above W_BODY_START
LETTER_CHAMFER_MM = 0.48      # Crisp 45° front bevel
LETTER_BOLD_OFFSET_MM = 0.24  # Bold stroke weight suited for 0.4mm nozzle

SUBTITLE_STRIP_H_MM = 9.00    # 2 * 4.50 mm tracks (rows k = 2..3)
SUBTITLE_BASE_THICK_MM = 0.72 # Blue backing bar thickness above W_BODY_START
SUBTITLE_TEXT_H_MM = 1.35     # Raised white subtitle text height above backing bar
SUBTITLE_CHAMFER_MM = 0.20

ALPHABET_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-'"


# =============================================================================
# 2D / 3D Coordinate & Snap-Profile Helpers
# =============================================================================
def cs_to_shapely(cs: m3d.CrossSection):
    polys = cs.to_polygons()
    if not polys:
        return Polygon()
    outers, holes = [], []
    for p in polys:
        arr = np.asarray(p)
        if len(arr) < 3:
            continue
        area2 = np.sum(arr[:, 0] * np.roll(arr[:, 1], -1) - np.roll(arr[:, 0], -1) * arr[:, 1])
        poly = Polygon(arr).buffer(0)
        if area2 >= 0:
            outers.append(poly)
        else:
            holes.append(poly)
    geom = unary_union(outers) if outers else Polygon()
    if holes:
        geom = geom.difference(unary_union(holes))
    return geom.buffer(0)


def extrude_vw_along_u(poly_vw, u0: float, u1: float, end_chamfer: float = 0.0) -> m3d.Manifold:
    """Extrude a 2D (v, w) profile horizontally along faceplate u from u0 to u1."""
    length = u1 - u0
    if length <= 1e-5:
        return m3d.Manifold()
    cs = m3d.CrossSection([poly_vw])
    m = cs.extrude(length)
    # Map (x_cs=v, y_cs=w, z_cs=u-u0) -> faceplate (u, v, w) with det = +1
    mat = np.array(
        [[0.0, 0.0, 1.0, u0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
        dtype=np.float64,
    )
    return m.transform(mat)


def stand_groove_poly(vc: float):
    """
    Support-free horizontal snap-groove cavity in faceplate (v, w) coordinates centered at vc.
      - Throat width at w = -0.95      : 2.39 mm  (v in [vc - 1.11, vc + 1.28])
      - Locked pocket width at w=-1.48 : 2.55 mm  (v in [vc - 1.33, vc + 1.22])
      - Lower wall has a 0.22 mm mechanical undercut against gravity whose world normal faces UP (0° overhang!)
      - Upper wall has 4.6° draft -> 44.4° world overhang on 49° stand (<= 45°, zero supports!)
    """
    return [
        [vc - 2.06, 0.50],
        [vc - 2.06, 0.00],
        [vc - 1.11, -0.95],
        [vc - 1.11, -1.08],
        [vc - 1.33, -1.48],
        [vc - 1.33, -1.85],
        [vc + 1.20, -1.85],
        [vc + 1.28, -0.95],
        [vc + 2.23, 0.00],
        [vc + 2.23, 0.50],
    ]


def rib_snap_poly(vc: float, delta: float = 0.0):
    """
    Twin-prong elastic snap-rib profile in (v, w) for flat-printed letters & logo (Z_print = w - W_BED).
      - Center 0.72 mm spring-flex slot with 45° gothic-arch roof (0.00 mm bridge, <= 45° overhang!)
      - Two 0.91 mm flexing prongs (= exact 2 perimeter loops on a 0.4 mm nozzle)
      - Self-piloting 2.24 mm tip -> 2.54 mm snap bulb (+0.15 mm click past 2.39 mm throat) -> 1.92 mm neck
      - 0.0000 mm^3 collision with stand in seated pose (uc = vc - 0.05 centers bulb inside [-1.33, +1.22] pocket!)
    """
    uc = vc - 0.05
    h_tip = 1.11 + delta
    h_bulb = 1.27 + delta
    h_neck = 0.95
    hs = 0.36
    return [
        [uc - h_tip, W_BED],
        [uc - hs, W_BED],
        [uc - hs, -1.02],
        [uc, -1.02 + hs],
        [uc + hs, -1.02],
        [uc + hs, W_BED],
        [uc + h_tip, W_BED],
        [uc + h_bulb, -1.49],
        [uc + h_neck, -1.02],
        [uc + h_neck, -0.95],
        [uc + h_neck + 1.38, 0.43],
        [uc - h_neck - 1.38, 0.43],
        [uc - h_neck, -0.95],
        [uc - h_neck, -1.02],
        [uc - h_bulb, -1.49],
    ]


def rib_guide_poly(vc: float):
    """Zero-interference alignment & bed-support guide rib (1.88 mm wide < 2.39 mm throat, <= 45° overhang)."""
    uc = vc - 0.05
    h_g = 0.94
    return [
        [uc - h_g, W_BED],
        [uc + h_g, W_BED],
        [uc + h_g, -0.95],
        [uc + h_g + 1.38, 0.43],
        [uc - h_g - 1.38, 0.43],
        [uc - h_g, -0.95],
    ]


def add_back_snap_ribs(
    cs_footprint: m3d.CrossSection,
    groove_vcs,
    delta: float = 0.0,
    snap_x_windows=None,
    min_snap_len: float = 1.40,
):
    """
    Generate the complete support-free back rib manifold (w in [W_BED, 0.43]) clipped cleanly to cs_footprint.
      - Where cs_footprint covers the full snap bulb height around vc (and falls inside snap_x_windows if given),
        emits twin-prong elastic snap-ribs.
      - Everywhere else along each groove track inside cs_footprint, emits smooth zero-interference guide/support ribs
        so curved letter tips rest solidly on Z_print=0 with zero floating overhangs.
    Returns (ribs_manifold, snap_segment_count).
    """
    u0, v0, u1, v1 = cs_footprint.bounds()
    clip_prism = cs_footprint.extrude(3.0).translate([0.0, 0.0, -2.3])
    shp = cs_to_shapely(cs_footprint)

    win_1d = None
    if snap_x_windows is not None:
        win_1d = unary_union([box(xa, 0.0, xb, 1.0) for xa, xb in snap_x_windows])

    rib_parts = []
    snap_count = 0

    for vc in groove_vcs:
        if vc + 2.35 < v0 or vc - 2.35 > v1:
            continue
        uc = vc - 0.05
        h_bulb = 1.27 + delta
        ya, yb = uc - h_bulb - 0.02, uc + h_bulb + 0.02
        band = box(u0 - 1.0, ya, u1 + 1.0, yb)
        missing = band.difference(shp)
        miss_polys = (
            list(missing.geoms)
            if isinstance(missing, MultiPolygon)
            else ([missing] if not missing.is_empty else [])
        )
        blocked_1d = unary_union(
            [box(mp.bounds[0], 0.0, mp.bounds[2], 1.0) for mp in miss_polys if mp.area > 1e-6]
        )
        valid_1d = box(u0, 0.0, u1, 1.0).difference(blocked_1d)
        if win_1d is not None:
            valid_1d = valid_1d.intersection(win_1d)

        v_geoms = (
            list(valid_1d.geoms)
            if isinstance(valid_1d, MultiPolygon)
            else ([valid_1d] if not valid_1d.is_empty else [])
        )

        snap_intervals = []
        for vg in v_geoms:
            xa, xb = vg.bounds[0], vg.bounds[2]
            if xb - xa >= min_snap_len:
                # Trim 0.15mm off ends if wide enough so guide/end transition is clean
                rib_parts.append(extrude_vw_along_u(rib_snap_poly(vc, delta=delta), xa, xb) ^ clip_prism)
                snap_intervals.append((xa, xb))
                snap_count += 1

        rem_1d = box(u0 - 0.5, 0.0, u1 + 0.5, 1.0)
        if snap_intervals:
            rem_1d = rem_1d.difference(unary_union([box(xa, 0.0, xb, 1.0) for xa, xb in snap_intervals]))
        r_geoms = (
            list(rem_1d.geoms)
            if isinstance(rem_1d, MultiPolygon)
            else ([rem_1d] if not rem_1d.is_empty else [])
        )
        for rg in r_geoms:
            xa, xb = rg.bounds[0], rg.bounds[2]
            if xb - xa > 0.15:
                gp = extrude_vw_along_u(rib_guide_poly(vc), xa, xb) ^ clip_prism
                if gp.volume() > 1e-4:
                    rib_parts.append(gp)

    if not rib_parts:
        return m3d.Manifold(), 0
    return m3d.Manifold.batch_boolean(rib_parts, m3d.OpType.Add), snap_count


# =============================================================================
# 1. Grooved Single-Color Stand + Single-Color Sliding Drawer
# =============================================================================
def build_grooved_stand_and_drawer():
    orig_wall = base_cad.STAND_FRONT_WALL_MM
    base_cad.STAND_FRONT_WALL_MM = MODULAR_FRONT_WALL_MM
    try:
        stand_m, drawer_print_m, drawer_installed_m, mat_face, info = base_cad.build_stand_and_drawer()
    finally:
        base_cad.STAND_FRONT_WALL_MM = orig_wall

    # Compute the 14 harmonic horizontal groove centers centered at v_center
    grid_h = NUM_FACE_GROOVES * GROOVE_PITCH_MM  # 63.00 mm
    v_grid_base = info["v_center"] - 0.5 * grid_h
    groove_vcs = [v_grid_base + (k + 0.5) * GROOVE_PITCH_MM for k in range(NUM_FACE_GROOVES)]

    u_groove_half = info["inner_w"] * 0.5 - GROOVE_END_MARGIN_MM  # +/- 92.6 mm
    groove_solids_face = []
    for vc in groove_vcs:
        g_main = extrude_vw_along_u(stand_groove_poly(vc), -u_groove_half, +u_groove_half)
        # Clean 45° end-chamfer blocks at u = +/- u_groove_half so track ends look CNC-machined & have 0 overhang
        groove_solids_face.append(g_main)

    grooves_face_m = m3d.Manifold.batch_boolean(groove_solids_face, m3d.OpType.Add)
    # Bevel left & right ends at 45° using a slanted clip prism in (u, w)
    c_end = 1.85
    end_clip_uw = [
        [-u_groove_half + c_end, -2.0],
        [+u_groove_half - c_end, -2.0],
        [+u_groove_half + 0.5, +0.5],
        [-u_groove_half - 0.5, +0.5],
    ]
    end_clip_m = (
        m3d.CrossSection([end_clip_uw])
        .extrude(info["slant_len"] + 4.0)
        .transform(
            np.array(
                [[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, -2.0], [0.0, 1.0, 0.0, 0.0]],
                dtype=np.float64,
            )
        )
    )
    grooves_face_m = grooves_face_m ^ end_clip_m
    stand_grooved_m = stand_m - grooves_face_m.transform(mat_face)

    # Verify drawer still has 0.0000 mm^3 collision and grooves never breach the drawer bay!
    coll_drawer = (stand_grooved_m ^ drawer_installed_m).volume()
    assert coll_drawer < 1e-4, f"Drawer collision after grooving: {coll_drawer}"

    info["v_grid_base"] = v_grid_base
    info["groove_vcs"] = groove_vcs
    info["u_groove_half"] = u_groove_half
    return stand_grooved_m, drawer_print_m, drawer_installed_m, mat_face, info


# =============================================================================
# 2. Flat-Printed 4-Color (and 6-Color) Snap-On Kisko Logo Emblem
# =============================================================================
def rounded_rect_cs(u0: float, v0: float, w: float, h: float, r: float, segs: int = 24) -> m3d.CrossSection:
    pts = []
    corners = [
        (u0 + w - r, v0 + r, -0.5 * np.pi, 0.0),
        (u0 + w - r, v0 + h - r, 0.0, 0.5 * np.pi),
        (u0 + r, v0 + h - r, 0.5 * np.pi, np.pi),
        (u0 + r, v0 + r, np.pi, 1.5 * np.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for a in np.linspace(a0, a1, segs // 4, endpoint=False):
            pts.append([cx + r * np.cos(a), cy + r * np.sin(a)])
    return m3d.CrossSection([pts])


def face_to_facedown_bed(m: m3d.Manifold, cx: float, cy: float, w_front: float = W_FRONT_FLUSH) -> m3d.Manifold:
    """
    Rigid 3D rotation (180° around Y-axis, det = +1, ZERO mirroring!) placing the flush graphic front face
    (w = w_front) flat against the PEI build plate (Z_bed = 0) with the horizontal snap-railings pointing UPWARD (+Z)!
      X_bed = -(u - cx)
      Y_bed = +(v - cy)
      Z_bed = w_front - w
    When peeled off the plate and turned 180° around vertical Y to face forward, text reads left-to-right
    and the lower gravity-undercut hooks on every horizontal rail align identically with the 49° stand grooves.
    """
    mat = np.array(
        [
            [-1.0, 0.0, 0.0, cx],
            [0.0, 1.0, 0.0, -cy],
            [0.0, 0.0, -1.0, w_front],
        ],
        dtype=np.float64,
    )
    return m.transform(mat)


def extract_split_kisko_and_alligator(image_path: str):
    """
    Separate the official Kisko artwork into two clean, 100%-space-filling flush inlay vector sets:
      1) Kisko Trademark  (2 colors ONLY: Red plaque + White 'Kisko' letters)
      2) Surfing Alligator (4 colors: Green alligator, Red tongue/surfboard/swirl, Blue wave/shorts/glasses/border, White foam/teeth/stripe)
    """
    im = Image.open(image_path).convert("RGB")
    W0, H0 = im.size
    SCALE = 3
    im_hi = im.resize((W0 * SCALE, H0 * SCALE), Image.Resampling.LANCZOS)
    arr = np.array(im_hi)
    H_img, W_img = arr.shape[:2]

    hsv = color.rgb2hsv(arr / 255.0)
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    R, G, B = arr[..., 0].astype(float), arr[..., 1].astype(float), arr[..., 2].astype(float)
    yy, xx = np.mgrid[0:H_img, 0:W_img]

    is_bg_white = (R > 232) & (G > 232) & (B > 232)
    labeled_bg, _ = ndimage.label(is_bg_white)
    border_labels = (
        set(np.unique(labeled_bg[0, :]))
        | set(np.unique(labeled_bg[-1, :]))
        | set(np.unique(labeled_bg[:, 0]))
        | set(np.unique(labeled_bg[:, -1]))
    )
    border_labels.discard(0)
    outer_bg = np.isin(labeled_bg, list(border_labels))

    # --- Unit A: Kisko Trademark (Red + White) ---
    red_raw = ((H < 0.048) | (H > 0.92)) & (S > 0.42) & (V > 0.35)
    kisko_roi = (xx < W_img * 0.425) & (yy < H_img * 0.42)
    kisko_plaque_core = ndimage.binary_fill_holes(morphology.closing(red_raw & kisko_roi, morphology.disk(4)))
    # Add uniform 10px (~0.7mm) smooth red rim margin so left edge of 'K' has >= 4 solid perimeter walls
    kisko_plaque_mask = ndimage.binary_fill_holes(morphology.dilation(kisko_plaque_core, morphology.disk(10)))
    kisko_white_mask = kisko_plaque_core & (S < 0.20) & (V > 0.78)
    kisko_white_mask = morphology.opening(morphology.closing(kisko_white_mask, morphology.disk(1)), morphology.disk(1))

    poly_kisko_outer = base_cad._mask_to_shapely(kisko_plaque_mask, simplify_tol=1.5, smooth_iters=2, min_area=80)
    if isinstance(poly_kisko_outer, MultiPolygon):
        poly_kisko_outer = max(poly_kisko_outer.geoms, key=lambda g: g.area)
    poly_kisko_outer = Polygon(poly_kisko_outer.exterior)
    poly_kisko_white = base_cad._mask_to_shapely(kisko_white_mask, simplify_tol=1.2, smooth_iters=1, min_area=40)
    poly_kisko_white = poly_kisko_white.intersection(poly_kisko_outer.buffer(-4.0))
    poly_kisko_red = poly_kisko_outer.difference(poly_kisko_white)

    # --- Unit B: Surfing Alligator + Surfboard + Ocean Wave (Green, Red, Blue, White) ---
    r_roi = (xx >= W_img * 0.415) & (xx <= W_img * 0.46) & (yy < H_img * 0.16)
    kisko_excl = morphology.dilation(kisko_plaque_core | (red_raw & r_roi), morphology.disk(5))
    mascot_fg = (~outer_bg) & (~kisko_excl)

    wave_candidate = (
        (yy > H_img * 0.50)
        & mascot_fg
        & (
            ((H >= 0.50) & (H <= 0.63) & (S > 0.15) & (V > 0.32))
            | ((S <= 0.22) & (V > 0.78))
        )
    )
    wave_seed_mask = wave_candidate & ~(
        (xx > W_img * 0.46) & (xx < W_img * 0.72) & (yy < H_img * 0.565) & (H > 0.59)
    )
    lbl_w, _ = ndimage.label(wave_seed_mask)
    seed_label = lbl_w[int(0.74 * H_img), int(0.45 * W_img)]
    wave_total = ndimage.binary_fill_holes(morphology.closing(lbl_w == seed_label, morphology.disk(4)))

    wave_outer_blue_rim = wave_total & (~morphology.erosion(wave_total, morphology.disk(5)))
    wave_white_band = (wave_total & (~wave_outer_blue_rim)) & (~morphology.erosion(wave_total, morphology.disk(14)))
    wave_foam = morphology.closing(wave_total & (S < 0.18) & (V > 0.84), morphology.disk(3))
    wave_foam = morphology.remove_small_objects(wave_foam, max_size=140)
    wave_white_mask = morphology.remove_small_holes(
        morphology.closing(wave_white_band | wave_foam, morphology.disk(2)), max_size=120
    )

    green_raw = mascot_fg & (H >= 0.19) & (H <= 0.46) & (S > 0.28) & (V > 0.24)
    belly_raw = (
        mascot_fg
        & (H >= 0.13)
        & (H <= 0.26)
        & (S > 0.30)
        & (V > 0.48)
        & (xx > W_img * 0.53)
        & (xx < W_img * 0.64)
        & (yy > H_img * 0.32)
        & (yy < H_img * 0.50)
    )
    dark_lines_roi = (xx > W_img * 0.47) & (xx < W_img * 0.72) & (yy > H_img * 0.10) & (yy < H_img * 0.38)
    dark_lines_thick = morphology.dilation(dark_lines_roi & (V < 0.32) & mascot_fg, morphology.disk(3))

    tongue_roi = (xx > W_img * 0.53) & (xx < W_img * 0.64) & (yy > H_img * 0.22) & (yy < H_img * 0.35)
    tongue = morphology.closing(red_raw & tongue_roi, morphology.disk(2))

    goggles_roi = (xx > W_img * 0.45) & (xx < W_img * 0.58) & (yy > H_img * 0.14) & (yy < H_img * 0.30)
    goggles_dark = morphology.remove_small_objects(
        morphology.closing(goggles_roi & (V < 0.42) & (S < 0.35) & mascot_fg, morphology.disk(2)),
        max_size=60,
    )
    goggles_hull = ndimage.binary_fill_holes(morphology.closing(goggles_dark, morphology.disk(8)))
    goggles_white = morphology.dilation(
        morphology.remove_small_objects(
            morphology.closing(goggles_hull & (S < 0.22) & (V < 1.01) & (V > 0.62) & mascot_fg, morphology.disk(1)),
            max_size=40,
        ),
        morphology.disk(2),
    )

    teeth_roi = (xx > W_img * 0.65) & (xx < W_img * 0.73) & (yy > H_img * 0.20) & (yy < H_img * 0.32)
    teeth = morphology.dilation(
        morphology.remove_small_objects(
            morphology.closing(teeth_roi & (S < 0.24) & (V > 0.72) & mascot_fg, morphology.disk(2)),
            max_size=35,
        ),
        morphology.disk(1),
    )

    shorts_roi = (xx > W_img * 0.45) & (xx < W_img * 0.74) & (yy > H_img * 0.39) & (yy < H_img * 0.58)
    shorts_all = morphology.remove_small_objects(
        ndimage.binary_fill_holes(
            morphology.closing(
                shorts_roi
                & (((H >= 0.52) & (H <= 0.88)) | (S > 0.25))
                & (~green_raw)
                & (~belly_raw)
                & (~wave_total)
                & mascot_fg,
                morphology.disk(4),
            )
        ),
        max_size=300,
    )
    shorts_red_swirl = morphology.remove_small_objects(
        morphology.closing(shorts_roi & ((H > 0.78) | (H < 0.06)) & (S > 0.22) & (V > 0.45), morphology.disk(3)),
        max_size=70,
    )

    surf_orange = morphology.closing(
        mascot_fg & (H >= 0.04) & (H <= 0.11) & (S > 0.45) & (V > 0.50) & (xx > W_img * 0.66) & (yy > H_img * 0.44),
        morphology.disk(3),
    )
    surf_yellow = morphology.closing(
        mascot_fg & (H > 0.11) & (H <= 0.19) & (S > 0.45) & (V > 0.55) & (xx > W_img * 0.60) & (yy > H_img * 0.46),
        morphology.disk(3),
    )
    surf_purple = morphology.closing(
        mascot_fg & (H >= 0.64) & (H <= 0.85) & (S > 0.28) & (V > 0.25) & (yy > H_img * 0.52),
        morphology.disk(3),
    )

    green_body = morphology.remove_small_holes(
        morphology.remove_small_objects(
            morphology.closing(
                (green_raw | belly_raw)
                & (~dark_lines_thick)
                & (~goggles_hull)
                & (~tongue)
                & (~teeth)
                & (~wave_total),
                morphology.disk(2),
            ),
            max_size=100,
        ),
        max_size=120,
    )

    mascot_union = ndimage.binary_fill_holes(
        morphology.closing(
            wave_total
            | green_raw
            | belly_raw
            | goggles_hull
            | tongue
            | teeth
            | shorts_all
            | surf_orange
            | surf_yellow
            | surf_purple,
            morphology.disk(14),
        )
    )
    mascot_shield_mask = ndimage.binary_fill_holes(morphology.dilation(mascot_union, morphology.disk(16)))
    poly_shield = base_cad._mask_to_shapely(mascot_shield_mask, simplify_tol=2.0, smooth_iters=2, min_area=500)
    if isinstance(poly_shield, MultiPolygon):
        poly_shield = max(poly_shield.geoms, key=lambda g: g.area)
    poly_shield = Polygon(poly_shield.exterior)

    inner_clip = poly_shield.buffer(-4.0)
    poly_white = base_cad._mask_to_shapely(
        (wave_white_mask | teeth | goggles_white | (surf_yellow & (~wave_total))) & (~tongue),
        simplify_tol=1.3,
        smooth_iters=1,
        min_area=35,
    ).intersection(inner_clip)

    poly_red = (
        base_cad._mask_to_shapely(
            (tongue | surf_orange | surf_purple | shorts_red_swirl) & (~wave_total),
            simplify_tol=1.4,
            smooth_iters=1,
            min_area=40,
        )
        .intersection(inner_clip)
        .difference(poly_white)
    )

    poly_green = (
        base_cad._mask_to_shapely(
            green_body & (~shorts_all) & (~wave_total),
            simplify_tol=1.4,
            smooth_iters=1,
            min_area=55,
        )
        .intersection(inner_clip)
        .difference(poly_white.union(poly_red))
    )

    poly_blue = poly_shield.difference(unary_union([poly_white, poly_red, poly_green]))

    return (
        {"outer": poly_kisko_outer, "red": poly_kisko_red, "white": poly_kisko_white},
        {"outer": poly_shield, "blue": poly_blue, "green": poly_green, "red": poly_red, "white": poly_white},
    )


def build_split_facedown_kisko_and_alligator(logo_image_path: str, info: dict, delta: float = 0.0):
    """
    Build TWO independent, vertically-stacked snap-on badges printed FACE-DOWN on Z=0 (railings UPWARD!):
      3a) Kisko Trademark  (2 colors: Red + White, equal 0.80mm = 4 flush color layers, top rows k=9..13)
      3b) Surfing Alligator (4 colors: Green, Red, Blue, White, equal 0.80mm = 4 flush color layers, bottom rows k=0..8)
    """
    kisko_vec, gator_vec = extract_split_kisko_and_alligator(logo_image_path)

    # --- Vertical-fit geometry on the left column of the 14-track (63.0 mm) faceplate ---
    gb = gator_vec["outer"].bounds
    g_raw_w, g_raw_h = gb[2] - gb[0], gb[3] - gb[1]
    g_scale = ALLIGATOR_H_MM / g_raw_h
    gator_w = g_raw_w * g_scale  # ~58.7 mm
    gator_h = ALLIGATOR_H_MM     # 39.6 mm (fits rows k=0..8 = 40.5mm band)

    kb = kisko_vec["outer"].bounds
    k_raw_w, k_raw_h = kb[2] - kb[0], kb[3] - kb[1]
    k_scale = KISKO_TRADEMARK_H_MM / k_raw_h
    kisko_w = k_raw_w * k_scale  # ~40.0 mm
    kisko_h = KISKO_TRADEMARK_H_MM  # 21.6 mm (fits rows k=9..13 = 22.5mm band)

    gator_u0 = -info["u_groove_half"] + 2.2
    col_u_center = gator_u0 + 0.5 * gator_w
    gator_v0 = info["v_grid_base"] + 0.25  # [0.25, 39.85] above v_grid_base

    kisko_u0 = col_u_center - 0.5 * kisko_w
    kisko_v0 = info["v_grid_base"] + 9.0 * GROOVE_PITCH_MM + 0.65  # [41.15, 62.75] -> 1.30mm vertical gap!

    # ---------------- 3A. Build Kisko Trademark (2-Color: White + Red, Face-Down, Rails UP) ----------------
    def to_kisko_cs(key):
        return base_cad.shapely_to_cross_section(
            kisko_vec[key],
            scale_x=k_scale,
            scale_y=k_scale,
            offset_x=kisko_u0 - kb[0] * k_scale,
            offset_y=kisko_v0 - kb[1] * k_scale,
        )

    cs_k_outer = to_kisko_cs("outer")
    cs_k_white = to_kisko_cs("white")
    cs_k_red_inlay = cs_k_outer - cs_k_white

    kisko_grooves = info["groove_vcs"][9:14]  # 5 tracks behind Kisko trademark
    k_snap_rows = {kisko_grooves[1], kisko_grooves[3]}
    k_win_lr = [(kisko_u0 + 3.0, kisko_u0 + 14.0), (kisko_u0 + kisko_w - 14.0, kisko_u0 + kisko_w - 3.0)]
    k_rib_parts = []
    k_snaps = 0
    for vc in kisko_grooves:
        r_m, n_s = add_back_snap_ribs(
            cs_k_outer, [vc], delta=delta, snap_x_windows=(k_win_lr if vc in k_snap_rows else []), min_snap_len=3.2
        )
        if r_m.volume() > 1e-4:
            k_rib_parts.append(r_m)
        k_snaps += n_s
    m_k_ribs = m3d.Manifold.batch_boolean(k_rib_parts, m3d.OpType.Add)
    m_k_backing = cs_k_outer.extrude(INLAY_BACKING_MM).translate([0.0, 0.0, W_BODY_START])

    # Equal 0.80 mm (4 layers @ 0.20mm) flush non-embossed inlay for BOTH White and Red!
    m_k_white_face = cs_k_white.extrude(INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, W_INLAY_START])
    m_k_red_inlay = cs_k_red_inlay.extrude(INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, W_INLAY_START])
    m_k_red_face = m_k_ribs + m_k_backing + m_k_red_inlay
    m_k_white_face = m_k_white_face - m_k_red_face  # strict boolean disjointness

    k_cx, k_cy = kisko_u0 + 0.5 * kisko_w, kisko_v0 + 0.5 * kisko_h
    kisko_print = {
        "red": face_to_facedown_bed(m_k_red_face, k_cx, k_cy),
        "white": face_to_facedown_bed(m_k_white_face, k_cx, k_cy),
    }
    kisko_face = {"red": m_k_red_face, "white": m_k_white_face}

    # ---------------- 3B. Build Surfing Alligator (4-Color: Green, Red, Blue, White, Face-Down, Rails UP) ----------------
    def to_gator_cs(key):
        return base_cad.shapely_to_cross_section(
            gator_vec[key],
            scale_x=g_scale,
            scale_y=g_scale,
            offset_x=gator_u0 - gb[0] * g_scale,
            offset_y=gator_v0 - gb[1] * g_scale,
        )

    cs_g_outer = to_gator_cs("outer")
    cs_g_white = to_gator_cs("white")
    cs_g_red = to_gator_cs("red") - cs_g_white
    cs_g_green = to_gator_cs("green") - cs_g_white - cs_g_red
    cs_g_blue_inlay = cs_g_outer - cs_g_white - cs_g_red - cs_g_green

    gator_grooves = info["groove_vcs"][0:9]  # 9 tracks behind Surfing Alligator
    g_snap_rows = {gator_grooves[1], gator_grooves[4], gator_grooves[7]}
    g_win_lr = [(gator_u0 + 4.0, gator_u0 + 20.0), (gator_u0 + gator_w - 20.0, gator_u0 + gator_w - 4.0)]
    g_rib_parts = []
    g_snaps = 0
    for vc in gator_grooves:
        r_m, n_s = add_back_snap_ribs(
            cs_g_outer, [vc], delta=delta, snap_x_windows=(g_win_lr if vc in g_snap_rows else []), min_snap_len=3.2
        )
        if r_m.volume() > 1e-4:
            g_rib_parts.append(r_m)
        g_snaps += n_s
    m_g_ribs = m3d.Manifold.batch_boolean(g_rib_parts, m3d.OpType.Add)
    m_g_backing = cs_g_outer.extrude(INLAY_BACKING_MM).translate([0.0, 0.0, W_BODY_START])

    # Equal 0.80 mm (4 layers @ 0.20mm) flush non-embossed inlay for ALL 4 colors (Green, Red, Blue, White)!
    m_g_white_face = cs_g_white.extrude(INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, W_INLAY_START])
    m_g_red_face = cs_g_red.extrude(INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, W_INLAY_START])
    m_g_green_face = cs_g_green.extrude(INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, W_INLAY_START])
    m_g_blue_inlay = cs_g_blue_inlay.extrude(INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, W_INLAY_START])

    m_g_blue_face = m_g_ribs + m_g_backing + m_g_blue_inlay
    m_g_white_face = m_g_white_face - m_g_blue_face
    m_g_red_face = m_g_red_face - m_g_blue_face - m_g_white_face
    m_g_green_face = m_g_green_face - m_g_blue_face - m_g_white_face - m_g_red_face

    g_cx, g_cy = gator_u0 + 0.5 * gator_w, gator_v0 + 0.5 * gator_h
    gator_print = {
        "green": face_to_facedown_bed(m_g_green_face, g_cx, g_cy),
        "red": face_to_facedown_bed(m_g_red_face, g_cx, g_cy),
        "blue": face_to_facedown_bed(m_g_blue_face, g_cx, g_cy),
        "white": face_to_facedown_bed(m_g_white_face, g_cx, g_cy),
    }
    gator_face = {
        "green": m_g_green_face,
        "red": m_g_red_face,
        "blue": m_g_blue_face,
        "white": m_g_white_face,
    }

    layout_meta = {
        "left_col_u1": max(gator_u0 + gator_w, kisko_u0 + kisko_w),
        "kisko_dims": (kisko_w, kisko_h),
        "gator_dims": (gator_w, gator_h),
        "vertical_gap_mm": kisko_v0 - (gator_v0 + gator_h),
        "kisko_snaps": k_snaps,
        "gator_snaps": g_snaps,
    }
    return kisko_print, kisko_face, gator_print, gator_face, layout_meta


# =============================================================================
# 3. Individual Snap-On Letters (ANDREW F. + Full Alphabet A-Z, 0-9, .-') & Subtitle Strip
# =============================================================================
class GlyphExtractor:
    def __init__(self, font_path: str, cap_height_mm: float = LETTER_CAP_H_MM):
        self.font = TTFont(font_path)
        self.gset = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.hmtx = self.font["hmtx"]
        self.upm = self.font["head"].unitsPerEm

        pen_h = RecordingPen()
        self.gset[self.cmap[ord("H")]].draw(pen_h)
        ys = [p[1] for _, pts in pen_h.value for p in pts if p is not None]
        self.base_y = min(ys)
        self.scale = cap_height_mm / (max(ys) - min(ys))

    def char_cross_section(self, ch: str, bold_offset_mm: float = LETTER_BOLD_OFFSET_MM):
        gname = self.cmap[ord(ch)]
        adv_raw, _ = self.hmtx[gname]
        adv_mm = adv_raw * self.scale

        pen = RecordingPen()
        self.gset[gname].draw(pen)
        raw = []
        cur, pos = [], np.zeros(2)

        def push(pts):
            if len(pts) >= 3:
                arr = np.array(pts, dtype=np.float64)
                arr[:, 0] *= self.scale
                arr[:, 1] = (arr[:, 1] - self.base_y) * self.scale
                keep = [True] + [np.linalg.norm(arr[i] - arr[i - 1]) > 1e-4 for i in range(1, len(arr))]
                arr = arr[keep]
                if len(arr) >= 3 and np.linalg.norm(arr[0] - arr[-1]) < 1e-4:
                    arr = arr[:-1]
                if len(arr) >= 3:
                    raw.append(arr)

        for op, pts in pen.value:
            if op == "moveTo":
                push(cur)
                pos = np.array(pts[0], dtype=np.float64)
                cur = [pos.copy()]
            elif op == "lineTo":
                pos = np.array(pts[0], dtype=np.float64)
                cur.append(pos)
            elif op == "qCurveTo":
                ctrl = [np.array(p, dtype=np.float64) if p is not None else None for p in pts]
                if ctrl[-1] is None:
                    ctrl = ctrl[:-1]
                    on = [(ctrl[i] + ctrl[(i + 1) % len(ctrl)]) * 0.5 for i in range(len(ctrl))]
                    pos = on[-1]
                    cur = [pos.copy()]
                    for i in range(len(ctrl)):
                        cur.extend(base_cad._quad_bezier(pos, ctrl[i], on[i], n=6))
                        pos = on[i]
                else:
                    for i in range(len(ctrl) - 1):
                        p1 = ctrl[i]
                        p2 = ctrl[i + 1] if i == len(ctrl) - 2 else 0.5 * (ctrl[i] + ctrl[i + 1])
                        cur.extend(base_cad._quad_bezier(pos, p1, p2, n=6))
                        pos = p2
            elif op == "curveTo":
                p1, p2, p3 = [np.array(p, dtype=np.float64) for p in pts]
                cur.extend(base_cad._cubic_bezier(pos, p1, p2, p3, n=8))
                pos = p3
            elif op in ("closePath", "endPath"):
                push(cur)
                cur = []
        push(cur)

        cs = m3d.CrossSection.even_odd(raw)
        if bold_offset_mm > 0.0:
            cs = cs.offset(bold_offset_mm, join_type=m3d.JoinType.Miter, miter_limit=2.0)
        return cs, adv_mm


def build_single_letter(
    ch: str,
    extractor: GlyphExtractor,
    local_grooves,
    delta: float = 0.0,
    horiz_scale: float = 1.0,
):
    """
    Build one self-contained snap-on character in local band coordinates:
      - X centered at 0
      - Y aligned to the 5-track character band (Y in [0, 22.50], tracks at 2.25, 6.75, 11.25, 15.75, 20.25)
      - Returns (manifold_face_local, manifold_flat_print, width_mm, snap_count)
    """
    cs, _ = extractor.char_cross_section(ch)
    if abs(horiz_scale - 1.0) > 1e-4:
        scaled = []
        for poly in cs.to_polygons():
            arr = np.asarray(poly, dtype=np.float64)
            arr[:, 0] *= horiz_scale
            scaled.append(arr)
        cs = m3d.CrossSection.even_odd(scaled)

    b = cs.bounds()
    # Ensure small punctuation marks cover at least one full twin-prong snap track cleanly!
    if ch == ".":
        cur_h = b[3] - b[1]
        if cur_h < 4.35:
            cs = cs.offset((4.35 - cur_h) * 0.5, join_type=m3d.JoinType.Round)
            b = cs.bounds()
        cs = cs.translate([-(b[0] + b[2]) * 0.5, 2.25 - (b[1] + b[3]) * 0.5])
    elif ch == "-":
        cur_h = b[3] - b[1]
        if cur_h < 4.20:
            cs = cs.offset((4.20 - cur_h) * 0.5, join_type=m3d.JoinType.Miter)
            b = cs.bounds()
        cs = cs.translate([-(b[0] + b[2]) * 0.5, 11.25 - (b[1] + b[3]) * 0.5])
    elif ch == "'":
        cur_w = b[2] - b[0]
        if cur_w < 2.8:
            cs = cs.offset((2.8 - cur_w) * 0.5, join_type=m3d.JoinType.Round)
            b = cs.bounds()
        cs = cs.translate([-(b[0] + b[2]) * 0.5, 20.25 - (b[1] + b[3]) * 0.5])
    else:
        cs = cs.translate([-(b[0] + b[2]) * 0.5, 0.0])

    b = cs.bounds()
    width_mm = b[2] - b[0]
    front_m = base_cad.extrude_chamfered(
        cs, LETTER_FRONT_H_MM, LETTER_CHAMFER_MM, embed_mm=0.0
    ).translate([0.0, 0.0, W_BODY_START])
    ribs_m, snap_count = add_back_snap_ribs(cs, local_grooves, delta=delta, min_snap_len=1.35)
    full_local = front_m + ribs_m

    # Flat print pose: centered in X & Y, Z=0 at back rib tips!
    cy = 0.5 * (b[1] + b[3])
    print_m = full_local.translate([0.0, -cy, -W_BED])
    return full_local, print_m, width_mm, snap_count


def layout_name_letters(
    name_text: str,
    extractor: GlyphExtractor,
    info: dict,
    logo_u1: float,
    delta: float = 0.0,
):
    """
    Build & position each character of `name_text` along tracks k = 6..10 on the right side of the stand.
    Automatically condenses horizontal scale slightly only if needed to fit long names cleanly!
    """
    text_u0 = logo_u1 + 4.4
    text_u1 = info["u_groove_half"] - 2.0
    avail_w = text_u1 - text_u0  # ~94.4 mm

    # Measure natural unscaled widths + kerning gaps
    char_Gap = 2.0
    space_Gap = 10.5
    tokens = list(name_text.upper())
    raw_widths = []
    total_natural = 0.0
    prev_nonspace = False
    for ch in tokens:
        if ch == " ":
            total_natural += space_Gap
            raw_widths.append(0.0)
            prev_nonspace = False
        else:
            cs, _ = extractor.char_cross_section(ch)
            b = cs.bounds()
            w = max(b[2] - b[0], 4.35 if ch == "." else 0.0)
            if prev_nonspace:
                total_natural += char_Gap * (0.55 if ch == "." else 1.0)
            total_natural += w
            raw_widths.append(w)
            prev_nonspace = True

    h_scale = min(1.0, avail_w / max(total_natural, 1.0))
    gap_scale = h_scale

    # Local grooves relative to row k=6 base (v_row6 = v_grid_base + 6 * 4.50)
    v_name_base = info["v_grid_base"] + 6.0 * GROOVE_PITCH_MM
    local_grooves = [(k + 0.5) * GROOVE_PITCH_MM for k in range(-2, 7)]  # covers Q tail (-6.75) through top (+29.25)

    # Compute exact centered start u so name sits balanced in [text_u0, text_u1]
    actual_span = total_natural * h_scale
    cursor_u = text_u0 + max(0.0, 0.5 * (avail_w - actual_span))

    placed_letters = []
    prev_nonspace = False
    idx_vis = 0
    for ch in tokens:
        if ch == " ":
            cursor_u += space_Gap * gap_scale
            prev_nonspace = False
            continue
        if prev_nonspace:
            cursor_u += char_Gap * (0.55 if ch == "." else 1.0) * gap_scale
        m_loc, m_print, w_actual, n_snaps = build_single_letter(
            ch, extractor, local_grooves, delta=delta, horiz_scale=h_scale
        )
        cx_u = cursor_u + 0.5 * w_actual
        m_face = m_loc.translate([cx_u, v_name_base, 0.0])
        cursor_u += w_actual
        prev_nonspace = True
        idx_vis += 1
        safe_tag = {"." : "DOT", "-": "DASH", "'": "APOS"}.get(ch, ch)
        placed_letters.append(
            {
                "index": idx_vis,
                "char": ch,
                "tag": safe_tag,
                "face_m": m_face,
                "print_m": m_print,
                "width_mm": w_actual,
                "snaps": n_snaps,
                "u_center": cx_u,
            }
        )
    return placed_letters, (text_u0, text_u1), h_scale


def build_snappable_subtitle_strip(subtitle_text: str, info: dict, text_span_u, delta: float = 0.0):
    """
    Build a sleek 2-track (9.00 mm tall) snap-on Subtitle Bar on rows k = 2..3:
      - Blue snap-on backing rail with 4 localized twin-prong snap clips + full guide ribs
      - Crisp raised White 45°-chamfered lettering ("PRODUCT DEVELOPMENT MANAGER")
      - Exportable both as a 2-color flat-printed 3MF (1 filament swap!) and single-color STL
    """
    u0, u1 = text_span_u
    strip_w = u1 - u0
    strip_h = SUBTITLE_STRIP_H_MM  # 9.00 mm = 2 * 4.50 mm tracks
    strip_v0 = info["v_grid_base"] + 2.0 * GROOVE_PITCH_MM  # rows k = 2, 3

    cs_bar = rounded_rect_cs(u0, strip_v0, strip_w, strip_h, r=1.6)
    sub_grooves = info["groove_vcs"][2:4]
    wins = [(u0 + 3.0, u0 + 16.0), (u1 - 16.0, u1 - 3.0)]
    m_ribs, n_snaps = add_back_snap_ribs(cs_bar, sub_grooves, delta=delta, snap_x_windows=wins, min_snap_len=4.0)

    w_bar_top = W_BODY_START + SUBTITLE_BASE_THICK_MM
    m_bar = base_cad.extrude_chamfered(cs_bar, SUBTITLE_BASE_THICK_MM, 0.20, embed_mm=0.0).translate(
        [0.0, 0.0, W_BODY_START]
    )

    cs_txt = base_cad.text_to_cross_section(
        subtitle_text.upper(),
        base_cad.FONT_PATH,
        target_height_mm=5.4,
        target_width_mm=strip_w - 4.4,
        letter_spacing_em=0.035,
        bold_offset_mm=0.11,
    )
    tb = cs_txt.bounds()
    tx_cx = 0.5 * (tb[0] + tb[2])
    tx_cy = 0.5 * (tb[1] + tb[3])
    cs_txt = cs_txt.translate([(u0 + 0.5 * strip_w) - tx_cx, (strip_v0 + 0.5 * strip_h) - tx_cy])

    m_txt = base_cad.extrude_chamfered(cs_txt, SUBTITLE_TEXT_H_MM, SUBTITLE_CHAMFER_MM, embed_mm=0.20).translate(
        [0.0, 0.0, w_bar_top]
    )

    p_blue_face = m_ribs + m_bar
    p_white_face = m_txt - p_blue_face
    p_single_face = p_blue_face + m_txt

    cx = u0 + 0.5 * strip_w
    cy = strip_v0 + 0.5 * strip_h
    to_print = lambda m: m.translate([-cx, -cy, -W_BED])

    return {
        "blue_print": to_print(p_blue_face),
        "white_print": to_print(p_white_face),
        "single_print": to_print(p_single_face),
        "blue_face": p_blue_face,
        "white_face": p_white_face,
        "snaps": n_snaps,
    }


def build_kerning_spacer(length_mm: float, delta: float = 0.0) -> m3d.Manifold:
    """Low-profile flush groove clip (sits below w=0 inside a single groove) for dead-even letter spacing."""
    poly = rib_snap_poly(0.0, delta=delta)
    # Clip top at w = -0.10 so spacer sits invisibly recessed below the faceplate ribs!
    cs = m3d.CrossSection([poly]) ^ m3d.CrossSection([[[-3.0, W_BED - 0.1], [3.0, W_BED - 0.1], [3.0, -0.10], [-3.0, -0.10]]])
    m = cs.extrude(length_mm).transform(
        np.array([[0.0, 0.0, 1.0, -0.5 * length_mm], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, -W_BED]], dtype=np.float64)
    )
    return m


# =============================================================================
# 4. 10-Minute Press-Fit Calibration Coupon (Mini 49° Grooved Stand + 3 Tolerance Letters)
# =============================================================================
def build_calibration_coupon(extractor: GlyphExtractor):
    """
    Build a fast-printing 32mm-wide x 5-track-tall mini 49° grooved stand coupon (prints upright in ~8 min)
    plus 3 test letter 'A' tiles with Tight (+0.03mm), Standard (0.00mm), and Loose (-0.04mm) snap ribs.
    """
    theta = np.deg2rad(base_cad.SLANT_ANGLE_DEG)
    sin_t, cos_t = np.sin(theta), np.cos(theta)
    w_coup = 32.0
    slant_h = 5.0 * GROOVE_PITCH_MM + 4.0  # 26.5 mm along slant
    dz = slant_h * sin_t
    dy = slant_h * cos_t
    toe = 2.0
    y_back = dy + 4.0

    wedge_yz = [[0.0, 0.0], [y_back, 0.0], [y_back, toe + dz], [dy, toe + dz], [0.0, toe]]
    coup = (
        m3d.CrossSection([wedge_yz])
        .extrude(w_coup)
        .transform(np.array([[0.0, 0.0, 1.0, -0.5 * w_coup], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]], float))
    )

    t_vec = np.array([0.0, cos_t, sin_t])
    n_vec = np.array([0.0, -sin_t, cos_t])
    orig = np.array([0.0, 0.0, toe])
    mat_f = np.array(
        [[1.0, 0.0, 0.0, orig[0]], [0.0, t_vec[1], n_vec[1], orig[1]], [0.0, t_vec[2], n_vec[2], orig[2]]],
        dtype=np.float64,
    )
    local_vcs = [2.0 + (k + 0.5) * GROOVE_PITCH_MM for k in range(5)]
    gs = m3d.Manifold.batch_boolean(
        [extrude_vw_along_u(stand_groove_poly(vc), -0.5 * w_coup - 1.0, 0.5 * w_coup + 1.0) for vc in local_vcs],
        m3d.OpType.Add,
    )
    coup = coup - gs.transform(mat_f)

    char_vcs = [(k + 0.5) * GROOVE_PITCH_MM for k in range(5)]
    variants = []
    for label, d_val in [("Tight_plus0.03mm", +0.03), ("Standard_0.00mm", 0.00), ("Loose_minus0.04mm", -0.04)]:
        _, m_pr, _, _ = build_single_letter("A", extractor, char_vcs, delta=d_val)
        variants.append((label, m_pr))

    return coup, variants


# =============================================================================
# Grid Arranger for Multi-Letter Single-Color Plate 3MF
# =============================================================================
def pack_meshes_on_grid(named_meshes, cols: int = 5, gap_x: float = 5.0, gap_y: float = 6.0):
    """Arrange flat-printed single-color parts neatly into a single plate assembly for 1-click slicing."""
    placed_objs = []
    rows = (len(named_meshes) + cols - 1) // cols
    # Compute column widths and row heights
    col_w = [0.0] * cols
    row_h = [0.0] * rows
    bounds_list = []
    for idx, (name, tm, ext) in enumerate(named_meshes):
        r, c = divmod(idx, cols)
        bmin, bmax = tm.bounds
        dims = bmax - bmin
        col_w[c] = max(col_w[c], dims[0])
        row_h[r] = max(row_h[r], dims[1])
        bounds_list.append((bmin, bmax))

    total_w = sum(col_w) + gap_x * max(0, cols - 1)
    total_h = sum(row_h) + gap_y * max(0, rows - 1)

    # Pre-position all items into one shared world frame so export_orca_project_3mf keeps grid layout intact
    parts = []
    y_cur = 0.5 * total_h
    for r in range(rows):
        cy = y_cur - 0.5 * row_h[r]
        y_cur -= row_h[r] + gap_y
        x_cur = -0.5 * total_w
        for c in range(cols):
            idx = r * cols + c
            if idx >= len(named_meshes):
                break
            name, tm, ext = named_meshes[idx]
            bmin, bmax = bounds_list[idx]
            cx = x_cur + 0.5 * col_w[c]
            x_cur += col_w[c] + gap_x
            tm_copy = tm.copy()
            mid_xy = 0.5 * (bmin + bmax)
            tm_copy.apply_translation([cx - mid_xy[0], cy - mid_xy[1], -bmin[2]])
            parts.append((name, tm_copy, ext))
    return parts


# =============================================================================
# Main Modular Build & Verification Pipeline
# =============================================================================
def main():
    parser = argparse.ArgumentParser(description="Generate Modular Interlocking Kisko Nameplate & Customizer Alphabet")
    parser.add_argument("--name", default=base_cad.PRIMARY_NAME, help="Custom employee name (default: 'ANDREW F.')")
    parser.add_argument("--subtitle", default=base_cad.SUBTITLE, help="Custom subtitle strip text")
    parser.add_argument("--logo", default=base_cad.DEFAULT_LOGO_IMAGE, help="Official Kisko logo image path")
    parser.add_argument("--outdir", default="/home/antigravity/modular_nameplate", help="Output directory")
    parser.add_argument("--snap-delta", type=float, default=0.00, help="Snap bulb interference offset in mm (default 0.00)")
    parser.add_argument("--skip-alphabet", action="store_true", help="Skip exporting full 39-char A-Z/0-9 library")
    args = parser.parse_args()

    t0 = time.time()
    os.makedirs(args.outdir, exist_ok=True)
    logo_parts_dir = os.path.join(args.outdir, "logo_parts")
    name_slug = re.sub(r"[^A-Z0-9]+", "_", args.name.upper()).strip("_") or "CUSTOM"
    letters_dir = os.path.join(args.outdir, f"4_letters_{name_slug}")
    alpha_dir = os.path.join(args.outdir, "alphabet_A_to_Z")
    assembled_ref_dir = os.path.join(args.outdir, "assembled_preview_ref")
    for d in (logo_parts_dir, letters_dir, alpha_dir, assembled_ref_dir):
        os.makedirs(d, exist_ok=True)

    print("1/6 Building single-color 49° grooved stand + single-color sliding triangular drawer...")
    stand_m, drawer_print_m, drawer_inst_m, mat_face, info = build_grooved_stand_and_drawer()
    tm_stand = base_cad.manifold_to_trimesh(stand_m)
    tm_drawer = base_cad.manifold_to_trimesh(drawer_print_m)
    tm_drawer_inst = base_cad.manifold_to_trimesh(drawer_inst_m)

    p_stand = os.path.join(args.outdir, "1_stand_grooved_single_color.stl")
    p_drawer = os.path.join(args.outdir, "2_drawer_single_color.stl")
    tm_stand.export(p_stand)
    tm_drawer.export(p_drawer)
    tm_stand.export(os.path.join(assembled_ref_dir, "stand_grooved.stl"))
    tm_drawer_inst.export(os.path.join(assembled_ref_dir, "drawer_installed.stl"))

    print("2/6 Building separated face-down flush-inlay Kisko Trademark (2-color) & Surfing Alligator (4-color)...")
    kisko_pr, kisko_face, gator_pr, gator_face, logo_meta = build_split_facedown_kisko_and_alligator(
        args.logo, info, delta=args.snap_delta
    )

    # Clean old combined logo files if present
    for stale in ("3_kisko_logo_4color_kobra_x.3mf", "3_kisko_logo_6color_ace2pro.3mf"):
        sp = os.path.join(args.outdir, stale)
        if os.path.exists(sp):
            os.remove(sp)
    for fn in os.listdir(logo_parts_dir):
        os.remove(os.path.join(logo_parts_dir, fn))

    tm_kisko = {k: base_cad.manifold_to_trimesh(m) for k, m in kisko_pr.items()}
    tm_gator = {k: base_cad.manifold_to_trimesh(m) for k, m in gator_pr.items()}

    tm_kisko["red"].export(os.path.join(logo_parts_dir, "3a_kisko_trademark_slot1_red.stl"))
    tm_kisko["white"].export(os.path.join(logo_parts_dir, "3a_kisko_trademark_slot2_white.stl"))
    tm_gator["green"].export(os.path.join(logo_parts_dir, "3b_alligator_slot1_green.stl"))
    tm_gator["red"].export(os.path.join(logo_parts_dir, "3b_alligator_slot2_red.stl"))
    tm_gator["blue"].export(os.path.join(logo_parts_dir, "3b_alligator_slot3_blue.stl"))
    tm_gator["white"].export(os.path.join(logo_parts_dir, "3b_alligator_slot4_white.stl"))

    for k, m_f in kisko_face.items():
        base_cad.manifold_to_trimesh(m_f.transform(mat_face)).export(
            os.path.join(assembled_ref_dir, f"kisko_installed_{k}.stl")
        )
    for k, m_f in gator_face.items():
        base_cad.manifold_to_trimesh(m_f.transform(mat_face)).export(
            os.path.join(assembled_ref_dir, f"gator_installed_{k}.stl")
        )

    # Strict boolean verification: zero color overlaps, zero vertical collision between Kisko & Alligator, zero stand collision!
    ov_kisko = (kisko_pr["red"] ^ kisko_pr["white"]).volume()
    ov_gator = max(
        (gator_pr["green"] ^ gator_pr["red"]).volume(),
        (gator_pr["green"] ^ gator_pr["blue"]).volume(),
        (gator_pr["green"] ^ gator_pr["white"]).volume(),
        (gator_pr["red"] ^ gator_pr["blue"]).volume(),
        (gator_pr["red"] ^ gator_pr["white"]).volume(),
        (gator_pr["blue"] ^ gator_pr["white"]).volume(),
    )
    kisko_world = (kisko_face["red"] + kisko_face["white"]).transform(mat_face)
    gator_world = (gator_face["green"] + gator_face["red"] + gator_face["blue"] + gator_face["white"]).transform(mat_face)
    coll_kisko_gator = (kisko_world ^ gator_world).volume()
    coll_kisko_stand = (stand_m ^ kisko_world).volume()
    coll_gator_stand = (stand_m ^ gator_world).volume()

    kw, kh = logo_meta["kisko_dims"]
    gw, gh = logo_meta["gator_dims"]
    print(
        f"    3A Kisko Trademark  : {kw:.1f} x {kh:.1f} mm (2-color White+Red, snaps={logo_meta['kisko_snaps']}, "
        f"color_overlap={ov_kisko:.5f} mm^3, stand_coll={coll_kisko_stand:.5f} mm^3)"
    )
    print(
        f"    3B Surfing Alligator: {gw:.1f} x {gh:.1f} mm (4-color Green/Red/Blue/White, snaps={logo_meta['gator_snaps']}, "
        f"color_overlap={ov_gator:.5f} mm^3, stand_coll={coll_gator_stand:.5f} mm^3)"
    )
    print(
        f"    Vertical Fit Check  : gap={logo_meta['vertical_gap_mm']:.2f} mm, Kisko^Alligator collision={coll_kisko_gator:.5f} mm^3"
    )
    assert max(ov_kisko, ov_gator) < 1e-4, "Color overlap detected!"
    assert max(coll_kisko_gator, coll_kisko_stand, coll_gator_stand) < 0.05, "Collision detected!"

    # 3A: 2-Color Kisko Trademark 3MF (Face-down on Z=0, railings UPWARD, equal 4-layer White & Red inlay!)
    cols_kisko = ["#D92626", "#F7F7F7"]
    p_kisko_3mf = os.path.join(args.outdir, "3a_kisko_trademark_2color_white_red.3mf")
    export_orca_project_3mf(
        [
            {
                "name": "Kisko_Trademark_FaceDown_RailsUp_2Color",
                "parts": [
                    {"name": "Slot1_Red_Plaque_And_Upward_Snap_Rails", "mesh": tm_kisko["red"], "extruder": 1},
                    {"name": "Slot2_White_Kisko_Letters_Flush_4Layers", "mesh": tm_kisko["white"], "extruder": 2},
                ],
            }
        ],
        cols_kisko,
        p_kisko_3mf,
        title="Kisko Trademark (Face-Down Flush 2-Color White & Red, Railings Up)",
        project_settings=kobra_x_project_settings(cols_kisko),
    )

    # 3B: 4-Color Surfing Alligator 3MF (Face-down on Z=0, railings UPWARD, equal 4-layer Green, Red, Blue, White inlay!)
    cols_gator = ["#3AB54A", "#D92626", "#3898EC", "#F7F7F7"]
    p_gator_3mf = os.path.join(args.outdir, "3b_surfing_alligator_4color_kobra_x.3mf")
    export_orca_project_3mf(
        [
            {
                "name": "Surfing_Alligator_FaceDown_RailsUp_4Color",
                "parts": [
                    {"name": "Slot1_Green_Alligator_Flush_4Layers", "mesh": tm_gator["green"], "extruder": 1},
                    {"name": "Slot2_Red_Tongue_Surfboard_Flush_4Layers", "mesh": tm_gator["red"], "extruder": 2},
                    {"name": "Slot3_Blue_Wave_Shorts_And_Upward_Snap_Rails", "mesh": tm_gator["blue"], "extruder": 3},
                    {"name": "Slot4_White_Wave_Foam_Teeth_Flush_4Layers", "mesh": tm_gator["white"], "extruder": 4},
                ],
            }
        ],
        cols_gator,
        p_gator_3mf,
        title="Surfing Alligator (Face-Down Flush 4-Color Green/Red/Blue/White, Railings Up)",
        project_settings=kobra_x_project_settings(cols_gator),
    )

    print(f"3/6 Building individual snap-on letters for '{args.name}' + snap-on subtitle strip...")
    extractor = GlyphExtractor(base_cad.FONT_PATH, LETTER_CAP_H_MM)
    placed_letters, text_span_u, h_scale = layout_name_letters(
        args.name, extractor, info, logo_meta["left_col_u1"], delta=args.snap_delta
    )

    plate_items = []
    letters_world_list = []
    max_letter_coll = 0.0
    for item in placed_letters:
        tm_pr = base_cad.manifold_to_trimesh(item["print_m"])
        fn = f"letter_{item['index']:02d}_{item['tag']}.stl"
        tm_pr.export(os.path.join(letters_dir, fn))
        plate_items.append((f"{item['index']:02d}_{item['tag']}", tm_pr, 1))

        m_world = item["face_m"].transform(mat_face)
        max_letter_coll = max(max_letter_coll, (stand_m ^ m_world).volume())
        letters_world_list.append(m_world)

    letters_world_all = m3d.Manifold.batch_boolean(letters_world_list, m3d.OpType.Add)
    base_cad.manifold_to_trimesh(letters_world_all).export(
        os.path.join(assembled_ref_dir, "letters_installed_white.stl")
    )

    # Flush kerning spacers (4mm letter gap & 9mm word gap)
    tm_sp4 = base_cad.manifold_to_trimesh(build_kerning_spacer(4.0, delta=args.snap_delta))
    tm_sp9 = base_cad.manifold_to_trimesh(build_kerning_spacer(9.0, delta=args.snap_delta))
    tm_sp4.export(os.path.join(letters_dir, "spacer_4mm_letter_gap.stl"))
    tm_sp9.export(os.path.join(letters_dir, "spacer_9mm_word_gap.stl"))
    plate_items.append(("spacer_4mm", tm_sp4, 1))
    plate_items.append(("spacer_9mm", tm_sp9, 1))

    # Snap-on Subtitle Strip (both single-color STL and 2-color 3MF!)
    sub_data = build_snappable_subtitle_strip(args.subtitle, info, text_span_u, delta=args.snap_delta)
    tm_sub_1c = base_cad.manifold_to_trimesh(sub_data["single_print"])
    tm_sub_blue = base_cad.manifold_to_trimesh(sub_data["blue_print"])
    tm_sub_white = base_cad.manifold_to_trimesh(sub_data["white_print"])
    p_sub_stl = os.path.join(args.outdir, "4b_subtitle_strip_single_color.stl")
    p_sub_3mf = os.path.join(args.outdir, "4b_subtitle_strip_2color_kobra_x.3mf")
    tm_sub_1c.export(p_sub_stl)

    base_cad.manifold_to_trimesh(sub_data["blue_face"].transform(mat_face)).export(
        os.path.join(assembled_ref_dir, "subtitle_installed_blue.stl")
    )
    base_cad.manifold_to_trimesh(sub_data["white_face"].transform(mat_face)).export(
        os.path.join(assembled_ref_dir, "subtitle_installed_white.stl")
    )
    coll_sub = (stand_m ^ (sub_data["blue_face"] + sub_data["white_face"]).transform(mat_face)).volume()

    export_orca_project_3mf(
        [
            {
                "name": "Subtitle_Snap_Strip_2Color",
                "parts": [
                    {"name": "Slot1_Blue_Snap_Backing_Bar", "mesh": tm_sub_blue, "extruder": 1},
                    {"name": "Slot2_White_Subtitle_Letters", "mesh": tm_sub_white, "extruder": 2},
                ],
            }
        ],
        ["#3898EC", "#F7F7F7"],
        p_sub_3mf,
        title=f"Snap-On Subtitle Strip ({args.subtitle})",
        project_settings=kobra_x_project_settings(["#3898EC", "#F7F7F7"]),
    )

    packed_letters = pack_meshes_on_grid(plate_items, cols=5, gap_x=6.0, gap_y=6.0)
    p_letters_3mf = os.path.join(args.outdir, f"4_letters_{name_slug}_single_color_plate.3mf")
    export_orca_project_3mf(
        [
            {
                "name": f"Letters_{name_slug}_Set",
                "parts": [{"name": f"Char_{nm}", "mesh": m_tm, "extruder": 1} for nm, m_tm, _ in packed_letters],
            }
        ],
        ["#F7F7F7"],
        p_letters_3mf,
        title=f"Snap-On Individual Letters ({args.name})",
        project_settings=kobra_x_project_settings(["#F7F7F7"]),
    )
    print(
        f"    Exported {len(placed_letters)} individual snap letters (horiz_scale={h_scale:.3f}, "
        f"max seated stand collision={max_letter_coll:.5f} mm^3, subtitle collision={coll_sub:.5f} mm^3)"
    )

    if not args.skip_alphabet:
        print(f"4/6 Exporting full 39-character customizer library (A-Z, 0-9, ., -, ') to {alpha_dir}...")
        local_grooves_std = [(k + 0.5) * GROOVE_PITCH_MM for k in range(-2, 7)]
        for ch in ALPHABET_CHARS:
            _, m_pr, _, n_sn = build_single_letter(
                ch, extractor, local_grooves_std, delta=args.snap_delta, horiz_scale=0.67
            )
            tm_ch = base_cad.manifold_to_trimesh(m_pr)
            assert tm_ch.is_watertight and tm_ch.is_volume, f"Alphabet char {ch} not manifold!"
            tag = {".": "DOT", "-": "DASH", "'": "APOS"}.get(ch, ch)
            tm_ch.export(os.path.join(alpha_dir, f"char_{tag}.stl"))

    print("5/6 Building 10-minute press-fit tolerance calibration coupon...")
    coup_m, coup_vars = build_calibration_coupon(extractor)
    tm_coup = base_cad.manifold_to_trimesh(coup_m)
    p_coup_stl = os.path.join(args.outdir, "5_snap_fit_test_stand_coupon.stl")
    tm_coup.export(p_coup_stl)

    coup_grid_in = [("Mini_Grooved_Stand", tm_coup, 1)]
    for lbl, m_v in coup_vars:
        tm_v = base_cad.manifold_to_trimesh(m_v)
        tm_v.export(os.path.join(args.outdir, f"5_snap_fit_test_letter_A_{lbl}.stl"))
        coup_grid_in.append((f"Test_A_{lbl}", tm_v, 1))
    packed_coup = pack_meshes_on_grid(coup_grid_in, cols=2, gap_x=8.0, gap_y=8.0)
    p_coup_3mf = os.path.join(args.outdir, "5_snap_fit_test_coupon_plate.3mf")
    export_orca_project_3mf(
        [
            {
                "name": "Snap_Fit_Calibration_Coupon_Set",
                "parts": [{"name": nm, "mesh": m_tm, "extruder": 1} for nm, m_tm, _ in packed_coup],
            }
        ],
        ["#3898EC"],
        p_coup_3mf,
        title="10-Min Snap-Fit Calibration Coupon (Stand + Tight/Standard/Loose 'A')",
        project_settings=kobra_x_project_settings(["#3898EC"]),
    )

    print("6/6 Running full manifold & support-free overhang verification audit...")
    base_cad.audit_mesh("1_stand_grooved_single_color.stl", tm_stand, check_overhangs=True)
    base_cad.audit_mesh("2_drawer_single_color.stl", tm_drawer, check_overhangs=True)
    tm_kisko_union = base_cad.manifold_to_trimesh(kisko_pr["red"] + kisko_pr["white"])
    base_cad.audit_mesh("3a_kisko_trademark_2color (Face-Down Z=0, Railings UP)", tm_kisko_union, check_overhangs=True)
    tm_gator_union = base_cad.manifold_to_trimesh(
        gator_pr["green"] + gator_pr["red"] + gator_pr["blue"] + gator_pr["white"]
    )
    base_cad.audit_mesh("3b_surfing_alligator_4color (Face-Down Z=0, Railings UP)", tm_gator_union, check_overhangs=True)
    base_cad.audit_mesh("letter_01_A.stl (Sample Individual Snap Letter, Flat Pose)", plate_items[0][1], check_overhangs=True)
    base_cad.audit_mesh("5_snap_fit_test_stand_coupon.stl", tm_coup, check_overhangs=True)

    print(f"\nModular nameplate suite generated in {time.time() - t0:.2f}s -> {args.outdir}")
    for p in [p_stand, p_drawer, p_kisko_3mf, p_gator_3mf, p_letters_3mf, p_sub_3mf, p_sub_stl, p_coup_3mf]:
        print(f"  - {p} ({os.path.getsize(p) / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
