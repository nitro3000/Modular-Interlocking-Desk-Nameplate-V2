#!/usr/bin/env python3
"""
3D-Printable Desktop Nameplate Generator ("ANDREW F. - PRODUCT DEVELOPMENT MANAGER")
Precision v2 with:
  - Official non-AI Kisko logo & surfing crocodile mascot (multi-level 3D relief)
  - Sleek photo-accurate 49° A-frame wedge geometry (200 x 69 x 60 mm, 100% support-free)
  - Functional internal triangular sliding drawer utilizing the hollow pyramidal interior
  - 4 tightly integrated vertical pen holder tubes resting directly on Z=0 with 45° chamfers
  - Native 4-color Anycubic Kobra X (.3mf) + extended 6-color Kobra X + ACE 2 Pro (.3mf)

Outputs:
  - nameplate_andrew_f.stl                         : Unified single-body stand STL (with drawer bay)
  - nameplate_andrew_f_drawer.stl                  : Matching support-free sliding triangular drawer STL
  - nameplate_andrew_f_kobra_x_4color.3mf          : Native 4-color Anycubic Kobra X multi-part 3MF
  - nameplate_andrew_f_kobra_x_6color_ace2pro.3mf  : Extended 6-color Kobra X + ACE 2 Pro 3MF
  - parts/*.stl                                    : Individually watertight, Boolean-disjoint color STLs
"""

import argparse
import os
import time
import zipfile
from xml.etree import ElementTree as ET

import manifold3d as m3d
import numpy as np
import trimesh
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from PIL import Image
from scipy import ndimage
from shapely.geometry import MultiPolygon, Point, Polygon
from shapely.ops import unary_union
from skimage import color, measure, morphology

from kobra_x_profiles import project_settings as kobra_x_project_settings
from orca_3mf import export_orca_project_3mf


# =============================================================================
# Parametric Design Configuration (all dimensions in millimeters)
# =============================================================================
WIDTH_MM = 200.0            # Total nameplate width (X)
HEIGHT_MM = 60.0            # Total nameplate height (Z)
DEPTH_MM = 69.0             # Total depth from front toe to back of pen tubes (~70mm spec, Y)
SLANT_ANGLE_DEG = 49.0      # Sleek photo-accurate slant (45°–50° spec; 41° hollow drawer ceiling!)
FRONT_TOE_MM = 2.2          # Crisp slim front toe matching reference photo (prevents bed warping)
TOP_RIDGE_MM = 2.75         # Sleek top flat ridge behind front slant

# Recessed Front Faceplate Bezel (slim crisp frame matching reference photo; 45° chamfer -> 4° top wall)
BEZEL_WIDTH_MM = 3.2        # Outer bezel border width
BEZEL_DEPTH_MM = 1.8        # Recess depth perpendicular to slanted face

# Internal Triangular Sliding Drawer Bay & Drawer Mechanical Tolerances
STAND_FLOOR_MM = 3.2        # Flat bottom base plate thickness (Z=0..3.2mm)
STAND_BACK_WALL_MM = 4.0    # Vertical rear wall thickness behind drawer bay
STAND_FRONT_WALL_MM = 3.6   # Structural wall behind recessed faceplate (w=0 to tunnel ceiling)
STAND_RIGHT_WALL_MM = 4.0   # Solid right end-cap acting as drawer backstop
DRAWER_CLEARANCE_MM = 0.40  # Smooth FDM sliding clearance on Anycubic Kobra X PLA
DRAWER_WALL_MM = 2.0        # Drawer tray walls, bottom floor & internal dividers
DRAWER_TRAY_HEIGHT_MM = 22.0 # Usable open-top tray wall height inside the triangular space
DRAWER_CAP_THICK_MM = 2.8   # Front triangular end-cap thickness (with recessed finger pull)
DRAWER_DIVIDERS = 2         # 2 internal dividers -> 3 organized desk storage compartments

# Integrated Back-Side Pen Holder Tubes (4 tightly-grouped vertical tubes resting on Z=0)
NUM_PEN_TUBES = 4
PEN_ID_MM = 12.2            # Modeled internal diameter (~12.0mm printed ID in PLA, fits pens & Sharpies)
PEN_WALL_MM = 2.5           # Robust 6-perimeter wall thickness -> 17.2mm OD
PEN_FLOOR_MM = 6.5          # Solid bottom base touching build plate directly (Z=0..6.5mm)
PEN_BORE_DEPTH_MM = 50.0    # Exact 50.0mm internal bore depth (Z=6.5..56.5mm)
PEN_PITCH_MM = 21.5         # Tight grouping matching reference photo (4.3mm gap between cylinders)
PEN_TOP_CHAMFER_MM = 1.0    # 45° funnel lead-in chamfer at top of each bore
PEN_MERGE_CHAMFER_MM = 3.0  # 45° upward-sloping shoulder chamfer into stand back wall

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_BUNDLED_FONT = os.path.join(_SCRIPT_DIR, "assets", "LiberationSans-Bold.ttf")
_BUNDLED_LOGO = os.path.join(_SCRIPT_DIR, "assets", "Kisko-logo-v2.jpg")

# Primary & Subtitle Text
PRIMARY_NAME = "ANDREW F."
SUBTITLE = "PRODUCT DEVELOPMENT MANAGER"
FONT_PATH = (
    _BUNDLED_FONT
    if os.path.exists(_BUNDLED_FONT)
    else "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
)

# Raised Relief Heights above Recessed Faceplate (w = 0.0 is recessed flat surface)
ANDREW_HEIGHT_MM = 2.2      # ~2mm bold raised extrusion
ANDREW_CHAMFER_MM = 0.50    # Crisp 45° chamfered edges
SUBTITLE_HEIGHT_MM = 1.5    # Crisp raised subtitle
SUBTITLE_CHAMFER_MM = 0.22  # 45° chamfered edges (clean flat top for 0.4mm nozzle)

LOGO_BLUE_DETAIL_H = 0.85   # Subtle sculpted blue relief (swim shorts / sunglasses base)
LOGO_RED_HEIGHT_MM = 1.45   # Kisko red plaque, ® badge, tongue, red surfboard accents
LOGO_GREEN_HEIGHT_MM = 1.85 # Surfing crocodile body & green surfboard stripe
LOGO_YELLOW_HEIGHT_MM = 2.10 # Sculpted raised crocodile belly & surfboard nose accent
LOGO_BLACK_HEIGHT_MM = 2.00 # Sunglasses frame (black in 6-color, blue sculpted step in 4-color)
LOGO_WHITE_HEIGHT_MM = 2.45 # White Kisko letters (+1.0mm proud of red plaque!), wave curls, teeth & lens shine
LOGO_CHAMFER_MM = 0.26      # 45° chamfer on all logo relief edges

DEFAULT_LOGO_IMAGE = (
    _BUNDLED_LOGO
    if os.path.exists(_BUNDLED_LOGO)
    else "/home/antigravity/upload/fc5f5112-dd3b-45a0-876f-4ab1f65b73a0/Kisko-logo-v2_(1).jpg"
)


# =============================================================================
# Geometry Helper Functions
# =============================================================================
def manifold_to_trimesh(m: m3d.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=faces, process=False)


def shapely_to_cross_section(geom, scale_x=1.0, scale_y=1.0, offset_x=0.0, offset_y=0.0) -> m3d.CrossSection:
    if geom.is_empty:
        return m3d.CrossSection([])
    polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
    contours = []

    def add_ring(ring):
        pts = np.asarray(ring.coords[:-1], dtype=np.float64)
        if len(pts) < 3:
            return
        pts[:, 0] = pts[:, 0] * scale_x + offset_x
        pts[:, 1] = pts[:, 1] * scale_y + offset_y
        contours.append(pts)

    for p in polys:
        if p.area < 1e-6:
            continue
        add_ring(p.exterior)
        for interior in p.interiors:
            add_ring(interior)

    return m3d.CrossSection.even_odd(contours)


def extrude_chamfered(
    cs: m3d.CrossSection,
    height_mm: float,
    chamfer_mm: float,
    embed_mm: float = 0.65,
    cone_segs: int = 8,
) -> m3d.Manifold:
    """Extrude 2D CrossSection from -embed_mm to +height_mm with exact 45° Minkowski chamfered edges."""
    if cs.is_empty():
        return m3d.Manifold()

    parts = []
    cone = (
        m3d.Manifold.cylinder(chamfer_mm, chamfer_mm, 0.0, cone_segs)
        if chamfer_mm > 0.02
        else None
    )
    eps = 0.02

    for sub in cs.decompose():
        if sub.area() < 0.03:
            continue
        if cone is not None:
            sub_top = sub.offset(-chamfer_mm, join_type=m3d.JoinType.Miter, miter_limit=2.0)
            if not sub_top.is_empty() and sub_top.area() > 0.02:
                base_h = max(0.05, height_mm - chamfer_mm) + embed_mm
                base = sub.extrude(base_h).translate([0.0, 0.0, -embed_mm])
                top_part = sub_top.extrude(eps).minkowski_sum(cone).translate(
                    [0.0, 0.0, height_mm - chamfer_mm - eps]
                )
                parts.append(base + top_part)
                continue
            c_small = chamfer_mm * 0.5
            sub_top2 = sub.offset(-c_small, join_type=m3d.JoinType.Miter, miter_limit=2.0)
            if not sub_top2.is_empty() and sub_top2.area() > 0.02:
                cone2 = m3d.Manifold.cylinder(c_small, c_small, 0.0, cone_segs)
                base = sub.extrude(height_mm - c_small + embed_mm).translate([0.0, 0.0, -embed_mm])
                top_part = sub_top2.extrude(eps).minkowski_sum(cone2).translate(
                    [0.0, 0.0, height_mm - c_small - eps]
                )
                parts.append(base + top_part)
                continue

        parts.append(sub.extrude(height_mm + embed_mm).translate([0.0, 0.0, -embed_mm]))

    if not parts:
        return m3d.Manifold()
    return m3d.Manifold.batch_boolean(parts, m3d.OpType.Add)


# =============================================================================
# Official Non-AI Kisko Logo Vectorization
# =============================================================================
def _chaikin_smooth(pts: np.ndarray, iters: int = 1) -> np.ndarray:
    p = np.asarray(pts, dtype=np.float64)
    for _ in range(iters):
        q = 0.75 * p + 0.25 * np.roll(p, -1, axis=0)
        r = 0.25 * p + 0.75 * np.roll(p, -1, axis=0)
        out = np.empty((len(p) * 2, 2), dtype=p.dtype)
        out[0::2] = q
        out[1::2] = r
        p = out
    return p


def _mask_to_shapely(mask: np.ndarray, simplify_tol=1.5, smooth_iters=1, min_area=40.0):
    """Vectorize binary mask via marching squares + exact Jordan even-odd contour parity."""
    H_img, W_img = mask.shape
    padded = np.pad(mask.astype(np.float32), 4, mode="constant", constant_values=0)
    blurred = ndimage.gaussian_filter(padded, sigma=1.1)
    contours = measure.find_contours(blurred, level=0.5)

    raw_polys = []
    for c in contours:
        if len(c) < 6:
            continue
        pts = np.column_stack([c[:, 1] - 4.0, H_img - (c[:, 0] - 4.0)])
        if np.allclose(pts[0], pts[-1]):
            pts = pts[:-1]
        if len(pts) < 4:
            continue
        p = Polygon(pts).buffer(0)
        if p.is_empty or p.area < min_area:
            continue
        if isinstance(p, MultiPolygon):
            raw_polys.extend([g for g in p.geoms if g.area >= min_area])
        else:
            raw_polys.append(p)

    if not raw_polys:
        return MultiPolygon()

    raw_polys.sort(key=lambda g: g.area, reverse=True)
    depths = []
    for i, p in enumerate(raw_polys):
        pt = Point(p.exterior.coords[0])
        depth = sum(1 for j in range(i) if raw_polys[j].contains(pt))
        depths.append(depth)

    result = MultiPolygon()
    for p, depth in zip(raw_polys, depths):
        ps = p.simplify(simplify_tol, preserve_topology=True)
        if ps.is_empty or ps.area < min_area:
            continue
        geoms = list(ps.geoms) if isinstance(ps, MultiPolygon) else [ps]
        smoothed = []
        for g in geoms:
            coords = np.array(g.exterior.coords[:-1])
            if len(coords) >= 4 and smooth_iters > 0:
                coords = _chaikin_smooth(coords, iters=smooth_iters)
                g2 = Polygon(coords).buffer(0)
                if not g2.is_empty and g2.area >= min_area:
                    smoothed.append(g2)
            elif g.area >= min_area:
                smoothed.append(g)
        if not smoothed:
            continue
        u = unary_union(smoothed)
        result = result.union(u) if depth % 2 == 0 else result.difference(u)

    return result.buffer(0)


def extract_official_kisko_logo(image_path: str):
    """
    Extract razor-sharp color-separated vector layers from the official non-AI Kisko logo image.
    Returns both 4-color (native Anycubic Kobra X) and 6-color (Kobra X + ACE 2 Pro) masks.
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

    # Outer white background via flood fill from border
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

    # 1. Kisko Red Plaque + ® Badge + White Kisko Letters
    red_raw = ((H < 0.048) | (H > 0.92)) & (S > 0.42) & (V > 0.35)
    kisko_roi = (xx < W_img * 0.425) & (yy < H_img * 0.42)
    kisko_plaque = ndimage.binary_fill_holes(morphology.closing(red_raw & kisko_roi, morphology.disk(3)))
    r_roi = (xx >= W_img * 0.415) & (xx <= W_img * 0.46) & (yy < H_img * 0.16)
    r_badge = ndimage.binary_fill_holes(morphology.closing(red_raw & r_roi, morphology.disk(3)))
    kisko_white = kisko_plaque & (S < 0.18) & (V > 0.80)
    kisko_white = morphology.opening(morphology.closing(kisko_white, morphology.disk(1)), morphology.disk(1))

    # 2. Official Ocean Wave (connected component seeded cleanly inside wave)
    wave_candidate = (
        (yy > H_img * 0.50)
        & (~outer_bg)
        & (
            ((H >= 0.51) & (H <= 0.62) & (S > 0.16) & (V > 0.35))
            | ((S <= 0.22) & (V > 0.78))
        )
    )
    wave_seed_mask = wave_candidate & ~(
        (xx > W_img * 0.46) & (xx < W_img * 0.72) & (yy < H_img * 0.565) & (H > 0.59)
    )
    lbl_w, _ = ndimage.label(wave_seed_mask)
    seed_label = lbl_w[int(0.74 * H_img), int(0.45 * W_img)]
    wave_total = ndimage.binary_fill_holes(morphology.closing(lbl_w == seed_label, morphology.disk(4)))

    # Crisp FDM-printable white wave rim (>= 0.9mm wide) + sweeping foam highlight
    wave_rim = wave_total & (~morphology.erosion(wave_total, morphology.disk(13)))
    wave_foam = morphology.closing(wave_total & (S < 0.24) & (V > 0.78), morphology.disk(5))
    wave_foam = morphology.remove_small_objects(wave_foam, max_size=150)
    wave_foam = morphology.remove_small_holes(wave_foam, max_size=180)
    wave_white = morphology.closing(wave_rim | wave_foam, morphology.disk(3))
    wave_white = morphology.remove_small_holes(wave_white, max_size=150)

    # 3. Surfing Crocodile (Green body + belly + teeth + tongue + sunglasses + nostrils + shorts)
    green_raw = (H >= 0.19) & (H <= 0.46) & (S > 0.28) & (V > 0.22)
    belly_raw = (
        (H >= 0.13) & (H <= 0.26) & (S > 0.30) & (V > 0.48)
        & (xx > W_img * 0.53) & (xx < W_img * 0.64) & (yy > H_img * 0.32) & (yy < H_img * 0.50)
    )
    green_all = ndimage.binary_fill_holes(morphology.closing(green_raw | belly_raw, morphology.disk(3)))
    green_all = morphology.remove_small_objects(green_all, max_size=150)

    tongue_roi = (xx > W_img * 0.53) & (xx < W_img * 0.64) & (yy > H_img * 0.22) & (yy < H_img * 0.35)
    tongue = morphology.closing(red_raw & tongue_roi, morphology.disk(2))

    # Sunglasses (black body + crisp white vertical reflection lenses)
    goggles_roi = (xx > W_img * 0.45) & (xx < W_img * 0.58) & (yy > H_img * 0.14) & (yy < H_img * 0.30)
    goggles_dark = morphology.remove_small_objects(
        morphology.closing(goggles_roi & (V < 0.42) & (S < 0.35) & (~outer_bg), morphology.disk(2)),
        max_size=60,
    )
    goggles_hull = ndimage.binary_fill_holes(morphology.closing(goggles_dark, morphology.disk(8)))
    goggles_white = morphology.remove_small_objects(
        morphology.closing(goggles_hull & (S < 0.22) & (V > 0.62) & (~outer_bg), morphology.disk(1)),
        max_size=40,
    )
    # Slightly thicken narrow white lens shine bars for 0.4mm FDM nozzle printability
    goggles_white = morphology.dilation(goggles_white, morphology.disk(2))

    # White teeth fangs
    teeth_roi = (xx > W_img * 0.65) & (xx < W_img * 0.73) & (yy > H_img * 0.20) & (yy < H_img * 0.32)
    teeth = morphology.remove_small_objects(
        morphology.closing(teeth_roi & (S < 0.24) & (V > 0.72) & (~outer_bg), morphology.disk(2)),
        max_size=35,
    )

    # Engraved nostrils in snout
    nostril_roi = (xx > W_img * 0.64) & (xx < W_img * 0.70) & (yy > H_img * 0.11) & (yy < H_img * 0.19)
    nostrils = morphology.dilation(nostril_roi & (V < 0.38), morphology.disk(4))

    # Swim shorts silhouette (subtle raised sculpted blue step!) + swirl/dot accents
    shorts_roi = (xx > W_img * 0.45) & (xx < W_img * 0.74) & (yy > H_img * 0.39) & (yy < H_img * 0.58)
    shorts_blue = morphology.remove_small_objects(
        ndimage.binary_fill_holes(
            morphology.closing(
                shorts_roi & (H >= 0.55) & (H <= 0.72) & (S > 0.22) & (V > 0.25) & (~wave_total),
                morphology.disk(4),
            )
        ),
        max_size=300,
    )
    shorts_pink = morphology.remove_small_objects(
        morphology.closing(shorts_roi & ((H > 0.78) | (H < 0.05)) & (S > 0.22) & (V > 0.45), morphology.disk(2)),
        max_size=80,
    )
    shorts_dot = morphology.remove_small_objects(
        morphology.closing(shorts_roi & (H >= 0.14) & (H <= 0.28) & (S > 0.28) & (V > 0.48), morphology.disk(2)),
        max_size=60,
    )

    # 4. Surfboard (Orange tip + Yellow stripe + Purple tail)
    surf_orange = morphology.closing(
        (H >= 0.04) & (H <= 0.11) & (S > 0.45) & (V > 0.50) & (xx > W_img * 0.68) & (yy > H_img * 0.44),
        morphology.disk(3),
    )
    surf_yellow = morphology.closing(
        (H > 0.11) & (H <= 0.19) & (S > 0.45) & (V > 0.55) & (xx > W_img * 0.60) & (yy > H_img * 0.46),
        morphology.disk(3),
    )
    surf_purple = morphology.closing(
        (H >= 0.64) & (H <= 0.85) & (S > 0.28) & (V > 0.25) & (yy > H_img * 0.52),
        morphology.disk(3),
    )

    # Vectorize cleanly into modular semantic layers so we can compose both 4-color & 6-color assemblies!
    layers = {
        "red_base": _mask_to_shapely(
            (kisko_plaque | r_badge | tongue | surf_purple | shorts_pink) & (~wave_total),
            simplify_tol=1.6, smooth_iters=1, min_area=55,
        ),
        "surf_orange": _mask_to_shapely(surf_orange & (~wave_total), simplify_tol=1.5, smooth_iters=1, min_area=40),
        "surf_yellow": _mask_to_shapely(surf_yellow & (~wave_total), simplify_tol=1.5, smooth_iters=1, min_area=40),
        "green_croc": _mask_to_shapely(
            (green_all | shorts_dot) & (~tongue) & (~nostrils) & (~goggles_hull) & (~teeth) & (~wave_total),
            simplify_tol=1.6, smooth_iters=1, min_area=55,
        ),
        "belly": _mask_to_shapely(belly_raw & green_all, simplify_tol=1.5, smooth_iters=1, min_area=45),
        "goggles_frame": _mask_to_shapely(goggles_hull & (~goggles_white), simplify_tol=1.4, smooth_iters=1, min_area=40),
        "shorts_blue": _mask_to_shapely(shorts_blue & (~wave_total), simplify_tol=1.8, smooth_iters=1, min_area=80),
        "white": _mask_to_shapely(
            kisko_white | wave_white | teeth | goggles_white,
            simplify_tol=1.4, smooth_iters=1, min_area=35,
        ),
    }

    # Crop tight bounding box of all layers so logo fills faceplate area crisply
    all_u = unary_union([g for g in layers.values() if not g.is_empty])
    minx, miny, maxx, maxy = all_u.bounds
    return layers, (minx, miny, maxx, maxy)


# =============================================================================
# TrueType Vector Text Extraction
# =============================================================================
def _quad_bezier(p0, p1, p2, n=6):
    t = np.linspace(0, 1, n + 1)[1:]
    return ((1 - t)[:, None] ** 2) * p0 + 2 * ((1 - t) * t)[:, None] * p1 + (t**2)[:, None] * p2


def _cubic_bezier(p0, p1, p2, p3, n=8):
    t = np.linspace(0, 1, n + 1)[1:]
    return (
        ((1 - t) ** 3)[:, None] * p0
        + 3 * ((1 - t) ** 2 * t)[:, None] * p1
        + 3 * ((1 - t) * t**2)[:, None] * p2
        + (t**3)[:, None] * p3
    )


def text_to_cross_section(
    text: str,
    font_path: str,
    target_height_mm: float,
    target_width_mm: float,
    letter_spacing_em: float = 0.04,
    bold_offset_mm: float = 0.0,
) -> m3d.CrossSection:
    font = TTFont(font_path)
    glyph_set = font.getGlyphSet()
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]
    upm = font["head"].unitsPerEm

    pen_h = RecordingPen()
    glyph_set[cmap[ord("H")]].draw(pen_h)
    ys = [p[1] for _, pts in pen_h.value for p in pts if p is not None]
    cap_h = max(ys) - min(ys)
    scale_y = target_height_mm / cap_h

    cursor_x = 0.0
    raw_contours = []

    def push_contour(pts_list, cx):
        if len(pts_list) >= 3:
            arr = np.array(pts_list, dtype=np.float64)
            arr[:, 0] = arr[:, 0] + cx
            keep = [True] + [np.linalg.norm(arr[i] - arr[i - 1]) > 1e-4 for i in range(1, len(arr))]
            arr = arr[keep]
            if len(arr) >= 3 and np.linalg.norm(arr[0] - arr[-1]) < 1e-4:
                arr = arr[:-1]
            if len(arr) >= 3:
                raw_contours.append(arr)

    for ch in text:
        gname = cmap[ord(ch)]
        adv, _ = hmtx[gname]
        if ch != " ":
            pen = RecordingPen()
            glyph_set[gname].draw(pen)
            cur_pts = []
            cur_pos = np.array([0.0, 0.0])
            for op, pts in pen.value:
                if op == "moveTo":
                    push_contour(cur_pts, cursor_x)
                    cur_pos = np.array(pts[0], dtype=np.float64)
                    cur_pts = [cur_pos.copy()]
                elif op == "lineTo":
                    p1 = np.array(pts[0], dtype=np.float64)
                    cur_pts.append(p1)
                    cur_pos = p1
                elif op == "qCurveTo":
                    ctrl = [np.array(p, dtype=np.float64) if p is not None else None for p in pts]
                    if ctrl[-1] is None:
                        ctrl = ctrl[:-1]
                        on_pts = [(ctrl[i] + ctrl[(i + 1) % len(ctrl)]) * 0.5 for i in range(len(ctrl))]
                        cur_pos = on_pts[-1]
                        cur_pts = [cur_pos.copy()]
                        for i in range(len(ctrl)):
                            cur_pts.extend(_quad_bezier(cur_pos, ctrl[i], on_pts[i], n=6))
                            cur_pos = on_pts[i]
                    else:
                        for i in range(len(ctrl) - 1):
                            p1 = ctrl[i]
                            p2 = ctrl[i + 1] if i == len(ctrl) - 2 else 0.5 * (ctrl[i] + ctrl[i + 1])
                            cur_pts.extend(_quad_bezier(cur_pos, p1, p2, n=6))
                            cur_pos = p2
                elif op == "curveTo":
                    p1, p2, p3 = [np.array(p, dtype=np.float64) for p in pts]
                    cur_pts.extend(_cubic_bezier(cur_pos, p1, p2, p3, n=8))
                    cur_pos = p3
                elif op in ("closePath", "endPath"):
                    push_contour(cur_pts, cursor_x)
                    cur_pts = []
            push_contour(cur_pts, cursor_x)
        # Slightly tighter advance on '.' for crisp "ANDREW F." typography
        spacing_mult = 0.4 if ch == "." else 1.0
        cursor_x += adv + letter_spacing_em * spacing_mult * upm

    all_x = np.concatenate([c[:, 0] for c in raw_contours])
    x_min_raw, x_max_raw = all_x.min(), all_x.max()
    scale_x = target_width_mm / (x_max_raw - x_min_raw)

    scaled_contours = []
    for c in raw_contours:
        sc = np.empty_like(c)
        sc[:, 0] = (c[:, 0] - x_min_raw) * scale_x
        sc[:, 1] = c[:, 1] * scale_y
        scaled_contours.append(sc)

    cs = m3d.CrossSection.even_odd(scaled_contours)
    if bold_offset_mm > 0.0:
        cs = cs.offset(bold_offset_mm, join_type=m3d.JoinType.Miter, miter_limit=2.0)

    xmin, ymin, xmax, ymax = cs.bounds()
    cs = cs.translate([-xmin, -ymin])
    return cs


# =============================================================================
# Stand Body + Hollow Triangular Drawer Tunnel + Matching Sliding Drawer + 4 Pen Holders
# =============================================================================
def build_stand_and_drawer():
    """
    Build:
      1) Main 49° slanted triangular wedge stand with:
         - Slim 3.2mm perimeter bezel & 45°-chamfered 1.8mm recessed faceplate
         - Hollow triangular prism drawer bay opening cleanly on the LEFT end (X=-100)
           with a 41° self-supporting slanted ceiling (ZERO supports!) and 4.0mm closed right backstop
         - 4 tightly integrated vertical pen holder tubes resting flat on Z=0 with 45° merge chamfers
      2) Matching triangular sliding drawer (returned in TWO poses:
         - drawer_print_m: flat on Z=0 ready for support-free printing
         - drawer_installed_m: seated smoothly inside the stand for clearance verification & previews)
    """
    theta = np.deg2rad(SLANT_ANGLE_DEG)
    sin_t, cos_t = np.sin(theta), np.cos(theta)
    dz = HEIGHT_MM - FRONT_TOE_MM
    dy_front = dz / np.tan(theta)
    slant_len = np.hypot(dy_front, dz)

    y_back = dy_front + TOP_RIDGE_MM
    r_in = PEN_ID_MM * 0.5
    r_out = r_in + PEN_WALL_MM
    y_tube_center = DEPTH_MM - r_out
    tube_top_z = PEN_FLOOR_MM + PEN_BORE_DEPTH_MM

    assert y_tube_center - r_out < y_back, "Pen tubes must overlap solidly into stand back wall"
    assert y_tube_center - r_in > y_back + 0.5, "Pen bores must stay cleanly behind stand back wall"

    # Helper to extrude a 2D YZ polygon along X from x0 to x1
    def extrude_yz_x(poly_yz, x0, x1):
        cs = m3d.CrossSection([poly_yz])
        m = cs.extrude(x1 - x0)
        mat = np.array(
            [[0.0, 0.0, 1.0, x0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
            dtype=np.float64,
        )
        return m.transform(mat)

    # 1. Main Triangular Wedge Body (X in [-100, +100])
    wedge_yz = [
        [0.0, 0.0],
        [y_back, 0.0],
        [y_back, HEIGHT_MM],
        [dy_front, HEIGHT_MM],
        [0.0, FRONT_TOE_MM],
    ]
    stand = extrude_yz_x(wedge_yz, -WIDTH_MM * 0.5, +WIDTH_MM * 0.5)

    # 2. Front Faceplate Frame (u, v, w) -> World (X, Y, Z)
    t_vec = np.array([0.0, cos_t, sin_t])
    n_vec = np.array([0.0, -sin_t, cos_t])
    origin_outer = np.array([0.0, 0.0, FRONT_TOE_MM])
    origin_recess = origin_outer - BEZEL_DEPTH_MM * n_vec

    mat_face_to_world = np.array(
        [
            [1.0, 0.0, 0.0, origin_recess[0]],
            [0.0, t_vec[1], n_vec[1], origin_recess[1]],
            [0.0, t_vec[2], n_vec[2], origin_recess[2]],
        ],
        dtype=np.float64,
    )

    # Carve crisp 45°-chamfered recessed faceplate pocket (zero overhang!)
    outer_w = WIDTH_MM - 2.0 * BEZEL_WIDTH_MM
    outer_h = slant_len - 2.0 * BEZEL_WIDTH_MM
    inner_w = outer_w - 2.0 * BEZEL_DEPTH_MM
    inner_h = outer_h - 2.0 * BEZEL_DEPTH_MM
    v_center = slant_len * 0.5

    pad_out = 1.0
    pts_recess = [
        [-inner_w * 0.5, v_center - inner_h * 0.5, 0.0],
        [+inner_w * 0.5, v_center - inner_h * 0.5, 0.0],
        [+inner_w * 0.5, v_center + inner_h * 0.5, 0.0],
        [-inner_w * 0.5, v_center + inner_h * 0.5, 0.0],
        [-(outer_w * 0.5 + pad_out), v_center - (outer_h * 0.5 + pad_out), BEZEL_DEPTH_MM + pad_out],
        [+(outer_w * 0.5 + pad_out), v_center - (outer_h * 0.5 + pad_out), BEZEL_DEPTH_MM + pad_out],
        [+(outer_w * 0.5 + pad_out), v_center + (outer_h * 0.5 + pad_out), BEZEL_DEPTH_MM + pad_out],
        [-(outer_w * 0.5 + pad_out), v_center + (outer_h * 0.5 + pad_out), BEZEL_DEPTH_MM + pad_out],
    ]
    stand = stand - m3d.Manifold.hull_points(pts_recess).transform(mat_face_to_world)

    # 3. Hollow Triangular Prism Drawer Bay (opens cleanly on LEFT side X=-100; closed 4.0mm right end-cap)
    # Front inner ceiling runs parallel to 49° front slant -> 41° overhang from vertical (100% support-free!)
    # Perpendicular distance from outer front slant = BEZEL_DEPTH_MM + STAND_FRONT_WALL_MM
    d_front_inner = BEZEL_DEPTH_MM + STAND_FRONT_WALL_MM
    z_tun_bot = STAND_FLOOR_MM
    y_tun_back = y_back - STAND_BACK_WALL_MM

    # Helper: on the inner sloped ceiling line, y * sin_t - (z - FRONT_TOE_MM) * cos_t = d_front_inner
    def y_on_ceiling(z_val, extra_offset=0.0):
        return (d_front_inner + extra_offset + (z_val - FRONT_TOE_MM) * cos_t) / sin_t

    def z_on_ceiling(y_val, extra_offset=0.0):
        return FRONT_TOE_MM + (y_val * sin_t - (d_front_inner + extra_offset)) / cos_t

    # Give tunnel a tiny 1.5mm vertical front toe & sharp 41° triangular apex (zero flat ceiling bridge!)
    y_tun_front = y_on_ceiling(z_tun_bot + 1.5)
    z_tun_front_top = z_tun_bot + 1.5
    z_tun_apex = z_on_ceiling(y_tun_back)

    # Note: Sharp apex at (y_tun_back, z_tun_apex) has ZERO horizontal ceiling overhang!
    tunnel_yz = [
        [y_tun_front, z_tun_bot],
        [y_tun_back, z_tun_bot],
        [y_tun_back, z_tun_apex],
        [y_tun_front, z_tun_front_top],
    ]
    x_tun_start = -WIDTH_MM * 0.5 - 1.0
    x_tun_end = WIDTH_MM * 0.5 - STAND_RIGHT_WALL_MM
    stand = stand - extrude_yz_x(tunnel_yz, x_tun_start, x_tun_end)

    # Add a sleek 1.2mm 45° entry lead-in chamfer around the left drawer opening (X = -100)
    # so the flush triangular drawer end-cap seats cleanly like a precision case!
    c_entry = 1.0
    tunnel_entry_outer = m3d.CrossSection([tunnel_yz]).offset(c_entry, join_type=m3d.JoinType.Miter).to_polygons()[0]
    pts_entry = []
    for y, z in tunnel_entry_outer:
        pts_entry.append([-WIDTH_MM * 0.5 - 0.5, y, z])
        pts_entry.append([-WIDTH_MM * 0.5, y, z])
    for y, z in tunnel_yz:
        pts_entry.append([-WIDTH_MM * 0.5 + c_entry, y, z])
    stand = stand - m3d.Manifold.hull_points(pts_entry)

    # Subtle matching triangular recessed accent on the closed right end-cap (X = +100, 1.5mm deep, 41° roof)
    right_accent_yz = m3d.CrossSection([tunnel_yz]).offset(-1.5, join_type=m3d.JoinType.Miter).to_polygons()[0]
    stand = stand - extrude_yz_x(right_accent_yz, WIDTH_MM * 0.5 - 1.4, WIDTH_MM * 0.5 + 0.5)

    # 4. Build the Matching Triangular Sliding Drawer!
    # Cross-section inside tunnel with DRAWER_CLEARANCE_MM on all sides
    clr = DRAWER_CLEARANCE_MM
    y_dr_back = y_tun_back - clr
    z_dr_bot = z_tun_bot  # Rests on tunnel floor when installed; shifted to Z=0 for print STL!
    z_dr_front_top = z_dr_bot + 1.5
    y_dr_front = y_on_ceiling(z_dr_front_top, extra_offset=clr)
    z_dr_apex = z_on_ceiling(y_dr_back, extra_offset=clr)
    # Trim very sharp apex by 1.2mm flat top for clean FDM printing on the end-caps
    z_dr_top_cap = z_dr_apex - 1.2
    y_dr_top_front = y_on_ceiling(z_dr_top_cap, extra_offset=clr)

    drawer_full_yz = [
        [y_dr_front, z_dr_bot],
        [y_dr_back, z_dr_bot],
        [y_dr_back, z_dr_top_cap],
        [y_dr_top_front, z_dr_top_cap],
        [y_dr_front, z_dr_front_top],
    ]

    # X extents of the drawer when fully closed inside the stand:
    # Front end-cap sits flush at X = -WIDTH_MM/2 (+0.4mm inset look matching the photo's dark recessed side!)
    x_dr_front = -WIDTH_MM * 0.5 + 0.2
    x_dr_back = x_tun_end - 2.0  # 2.0mm backstop clearance -> ~193.8mm total drawer length!

    # a) Front full-height triangular end-cap (with sleek ergonomic recessed finger-pull!)
    dr_front_cap = extrude_yz_x(drawer_full_yz, x_dr_front, x_dr_front + DRAWER_CAP_THICK_MM)

    # Integrated flush finger-pull cutout + raised pull lip on the left outer face of the drawer end-cap
    # Placed at upper-back area of the triangle where there's plenty of room; 45° chamfered top -> ZERO overhang!
    pull_y_c = y_dr_back - 13.5
    pull_z_c = z_dr_bot + 15.0
    pull_w = 13.0   # along Y
    pull_h = 8.0    # along Z
    pull_d = 1.6    # recess depth into front cap
    # Support-free triangular/trapezoidal pocket with 45° roof sloping down as X goes inward!
    pull_pts = [
        # Outer face at X = x_dr_front - 0.5
        [x_dr_front - 0.5, pull_y_c - pull_w * 0.5, pull_z_c - pull_h * 0.5],
        [x_dr_front - 0.5, pull_y_c + pull_w * 0.5, pull_z_c - pull_h * 0.5],
        [x_dr_front - 0.5, pull_y_c + pull_w * 0.5, pull_z_c + pull_h * 0.5],
        [x_dr_front - 0.5, pull_y_c - pull_w * 0.5, pull_z_c + pull_h * 0.5],
        # Inner floor of pocket at X = x_dr_front + pull_d (roof slopes down 45° by pull_d!)
        [x_dr_front + pull_d, pull_y_c - pull_w * 0.5 + 1.0, pull_z_c - pull_h * 0.5],
        [x_dr_front + pull_d, pull_y_c + pull_w * 0.5 - 1.0, pull_z_c - pull_h * 0.5],
        [x_dr_front + pull_d, pull_y_c + pull_w * 0.5 - 0.8, pull_z_c + pull_h * 0.5 - pull_d * 1.3],
        [x_dr_front + pull_d, pull_y_c - pull_w * 0.5 + 0.8, pull_z_c + pull_h * 0.5 - pull_d * 1.3],
    ]
    # Also add a neat low-profile ergonomic pull tab (2.4mm protrusion with 38° support-free underside!)
    tab_pts = [
        # Root on outer cap face (X = x_dr_front)
        [x_dr_front + 0.5, pull_y_c - 7.0, pull_z_c - 6.8],
        [x_dr_front + 0.5, pull_y_c + 7.0, pull_z_c - 6.8],
        [x_dr_front + 0.5, pull_y_c + 7.0, pull_z_c - 1.5],
        [x_dr_front + 0.5, pull_y_c - 7.0, pull_z_c - 1.5],
        # Outer finger grip edge (X = x_dr_front - 2.4, underside slopes up steeply at ~38° -> 0 supports!)
        [x_dr_front - 2.4, pull_y_c - 6.5, pull_z_c - 3.4],
        [x_dr_front - 2.4, pull_y_c + 6.5, pull_z_c - 3.4],
        [x_dr_front - 2.4, pull_y_c + 6.5, pull_z_c - 1.5],
        [x_dr_front - 2.4, pull_y_c - 6.5, pull_z_c - 1.5],
    ]
    dr_front_cap = (dr_front_cap - m3d.Manifold.hull_points(pull_pts)) + m3d.Manifold.hull_points(tab_pts)

    # b) Rear full-height triangular stabilizer bulkhead (keeps drawer tracking rock-steady when pulled open!)
    dr_rear_cap = extrude_yz_x(drawer_full_yz, x_dr_back - DRAWER_WALL_MM, x_dr_back)

    # c) Open-top triangular-hugging storage tray body (from front cap to rear bulkhead)
    z_tray_top = z_dr_bot + DRAWER_TRAY_HEIGHT_MM
    y_tray_front_top = y_on_ceiling(z_tray_top, extra_offset=clr)
    tray_outer_yz = [
        [y_dr_front, z_dr_bot],
        [y_dr_back, z_dr_bot],
        [y_dr_back, z_tray_top],
        [y_tray_front_top, z_tray_top],
        [y_dr_front, z_dr_front_top],
    ]
    dr_tray_solid = extrude_yz_x(tray_outer_yz, x_dr_front + DRAWER_CAP_THICK_MM - 0.2, x_dr_back - DRAWER_WALL_MM + 0.2)

    # Hollow out the open-top tray interior (leaving DRAWER_WALL_MM floor, back wall, and 49° front slanted wall!)
    z_in_bot = z_dr_bot + DRAWER_WALL_MM
    y_in_back = y_dr_back - DRAWER_WALL_MM
    y_in_front_bot = y_on_ceiling(z_in_bot, extra_offset=clr + DRAWER_WALL_MM)
    y_in_front_top = y_on_ceiling(z_tray_top + 2.0, extra_offset=clr + DRAWER_WALL_MM)
    tray_cavity_yz = [
        [y_in_front_bot, z_in_bot],
        [y_in_back, z_in_bot],
        [y_in_back, z_tray_top + 2.0],
        [y_in_front_top, z_tray_top + 2.0],
    ]
    x_cav_0 = x_dr_front + DRAWER_CAP_THICK_MM
    x_cav_1 = x_dr_back - DRAWER_WALL_MM
    dr_tray = dr_tray_solid - extrude_yz_x(tray_cavity_yz, x_cav_0, x_cav_1)

    # d) Add internal organizer compartment dividers (3 neat compartments for paperclips, USBs, SD cards)
    div_solids = []
    if DRAWER_DIVIDERS > 0:
        span_x = x_cav_1 - x_cav_0
        div_h = DRAWER_TRAY_HEIGHT_MM - 2.0
        z_div_top = z_dr_bot + div_h
        y_div_front_top = y_on_ceiling(z_div_top, extra_offset=clr + 0.3)
        div_yz = [
            [y_dr_front + 0.5, z_dr_bot + 0.5],
            [y_dr_back - 0.5, z_dr_bot + 0.5],
            [y_dr_back - 0.5, z_div_top],
            [y_div_front_top, z_div_top],
        ]
        for k in range(1, DRAWER_DIVIDERS + 1):
            dx_c = x_cav_0 + span_x * (k / (DRAWER_DIVIDERS + 1))
            div_solids.append(extrude_yz_x(div_yz, dx_c - 0.9, dx_c + 0.9))

    drawer_installed = dr_front_cap + dr_rear_cap + dr_tray
    if div_solids:
        drawer_installed = drawer_installed + m3d.Manifold.batch_boolean(div_solids, m3d.OpType.Add)

    # Print-ready orientation: flat on Z = 0, centered on X = 0, Y >= 0
    db = drawer_installed.bounding_box()
    drawer_print = drawer_installed.translate([-(db[0] + db[3]) * 0.5, -db[1], -db[2]])

    # 5. Four Tightly Integrated Vertical Pen Holder Tubes on Back Side (touching Z=0 directly!)
    tube_xs = [(i - (NUM_PEN_TUBES - 1) * 0.5) * PEN_PITCH_MM for i in range(NUM_PEN_TUBES)]
    tube_solids = []
    tube_bores = []

    for cx in tube_xs:
        outer_bevel = 0.6
        cyl_main = m3d.Manifold.cylinder(
            tube_top_z - outer_bevel, r_out, r_out, 64
        ).translate([cx, y_tube_center, 0.0])
        cyl_top_bevel = m3d.Manifold.cylinder(
            outer_bevel, r_out, r_out - outer_bevel, 64
        ).translate([cx, y_tube_center, tube_top_z - outer_bevel])

        # Full-height (Z=0..tube_top_z) 45° flared saddle gusset joining tube into stand back wall
        dy_wall = y_tube_center - y_back
        flare_hw = r_out + min(3.4, dy_wall * 0.55)
        saddle_xy = [
            [cx - flare_hw, y_back - 2.0],
            [cx + flare_hw, y_back - 2.0],
            [cx + flare_hw, y_back],
            [cx + r_out * 0.96, y_tube_center],
            [cx - r_out * 0.96, y_tube_center],
            [cx - flare_hw, y_back],
        ]
        saddle = m3d.CrossSection([saddle_xy]).extrude(tube_top_z - outer_bevel)

        # 45° upward-sloping shoulder chamfer anchored to Z=0 (zero floating overhangs!)
        c_m = min(PEN_MERGE_CHAMFER_MM, HEIGHT_MM - tube_top_z - 0.4)
        if c_m > 0.5:
            ramp_yz = [
                [y_back - 2.0, 0.0],
                [y_back + c_m, 0.0],
                [y_back + c_m, tube_top_z],
                [y_back, tube_top_z + c_m],
                [y_back - 2.0, tube_top_z + c_m],
            ]
            ramp_w = r_out * 1.9
            ramp = m3d.CrossSection([ramp_yz]).extrude(ramp_w)
            mat_ramp = np.array(
                [[0.0, 0.0, 1.0, cx - ramp_w * 0.5], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
                dtype=np.float64,
            )
            ramp_world = ramp.transform(mat_ramp)
            clip_xy = (
                m3d.CrossSection.circle(r_out, 64).translate([cx, y_tube_center])
                + m3d.CrossSection([saddle_xy])
            ).extrude(HEIGHT_MM + 4.0).translate([0.0, 0.0, -1.0])
            ramp_world = ramp_world ^ clip_xy
            tube_solids.append(cyl_main + cyl_top_bevel + saddle + ramp_world)
        else:
            tube_solids.append(cyl_main + cyl_top_bevel + saddle)

        # Internal 50mm deep bore + 45° funnel lead-in + full upper clearance (zero overhangs!)
        bore_cyl = m3d.Manifold.cylinder(
            HEIGHT_MM - PEN_FLOOR_MM + 5.0, r_in, r_in, 64
        ).translate([cx, y_tube_center, PEN_FLOOR_MM])
        bore_funnel = m3d.Manifold.cylinder(
            PEN_TOP_CHAMFER_MM, r_in, r_in + PEN_TOP_CHAMFER_MM, 64
        ).translate([cx, y_tube_center, tube_top_z - PEN_TOP_CHAMFER_MM])
        bore_top_clear = m3d.Manifold.cylinder(
            HEIGHT_MM - tube_top_z + 5.0,
            r_in + PEN_TOP_CHAMFER_MM,
            r_in + PEN_TOP_CHAMFER_MM,
            64,
        ).translate([cx, y_tube_center, tube_top_z])
        tube_bores.append(bore_cyl + bore_funnel + bore_top_clear)

    stand = stand + m3d.Manifold.batch_boolean(tube_solids, m3d.OpType.Add)
    stand = stand - m3d.Manifold.batch_boolean(tube_bores, m3d.OpType.Add)

    # Verify zero collision between closed drawer and stand!
    collision_vol = (stand ^ drawer_installed).volume()
    assert collision_vol < 1e-4, f"Drawer intersects stand by {collision_vol:.4f} mm^3!"

    face_info = {
        "slant_len": slant_len,
        "inner_w": inner_w,
        "inner_h": inner_h,
        "v_center": v_center,
        "y_back": y_back,
        "y_tube_center": y_tube_center,
        "tube_top_z": tube_top_z,
        "tunnel_w": y_tun_back - y_tun_front,
        "tunnel_h": z_tun_apex - z_tun_bot,
        "drawer_len": x_dr_back - x_dr_front,
        "collision_vol": collision_vol,
    }
    return stand, drawer_print, drawer_installed, mat_face_to_world, face_info


# =============================================================================
# Multi-Color 3MF Exporter (Anycubic Slicer Next / Kobra X Compatible)
# =============================================================================
def export_multicolor_3mf(parts_spec, output_path: str, title: str):
    NS_CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    NS_MAT = "http://schemas.microsoft.com/3dmanufacturing/material/2015/02"
    ET.register_namespace("", NS_CORE)
    ET.register_namespace("m", NS_MAT)

    model = ET.Element(f"{{{NS_CORE}}}model", attrib={"unit": "millimeter", "xml:lang": "en-US"})
    ET.SubElement(model, f"{{{NS_CORE}}}metadata", {"name": "Title"}).text = title
    ET.SubElement(model, f"{{{NS_CORE}}}metadata", {"name": "Designer"}).text = "Antigravity CAD"

    resources = ET.SubElement(model, f"{{{NS_CORE}}}resources")
    basemats = ET.SubElement(resources, f"{{{NS_CORE}}}basematerials", {"id": "1"})
    for p in parts_spec:
        ET.SubElement(basemats, f"{{{NS_CORE}}}base", {"name": p["name"], "displaycolor": p["color"]})

    comp_ids = []
    for idx, p in enumerate(parts_spec):
        obj_id = str(idx + 2)
        comp_ids.append(obj_id)
        obj = ET.SubElement(
            resources,
            f"{{{NS_CORE}}}object",
            {"id": obj_id, "name": p["name"], "type": "model", "pid": "1", "pindex": str(idx)},
        )
        mesh_el = ET.SubElement(obj, f"{{{NS_CORE}}}mesh")
        verts_el = ET.SubElement(mesh_el, f"{{{NS_CORE}}}vertices")
        for v in p["mesh"].vertices:
            ET.SubElement(
                verts_el,
                f"{{{NS_CORE}}}vertex",
                {"x": f"{v[0]:.5f}", "y": f"{v[1]:.5f}", "z": f"{v[2]:.5f}"},
            )
        tris_el = ET.SubElement(mesh_el, f"{{{NS_CORE}}}triangles")
        for f in p["mesh"].faces:
            ET.SubElement(
                tris_el,
                f"{{{NS_CORE}}}triangle",
                {"v1": str(int(f[0])), "v2": str(int(f[1])), "v3": str(int(f[2]))},
            )

    assembly_id = str(len(parts_spec) + 2)
    asm_obj = ET.SubElement(
        resources,
        f"{{{NS_CORE}}}object",
        {"id": assembly_id, "name": "Kisko_Nameplate_Andrew_F", "type": "model"},
    )
    comps_el = ET.SubElement(asm_obj, f"{{{NS_CORE}}}components")
    for cid in comp_ids:
        ET.SubElement(comps_el, f"{{{NS_CORE}}}component", {"objectid": cid})

    build = ET.SubElement(model, f"{{{NS_CORE}}}build")
    ET.SubElement(build, f"{{{NS_CORE}}}item", {"objectid": assembly_id})

    model_xml = ET.tostring(model, encoding="utf-8", xml_declaration=True)
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        "</Types>\n"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        "</Relationships>\n"
    )

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", model_xml)


# =============================================================================
# Printability & Manifold Verification Audit
# =============================================================================
def audit_mesh(name: str, tm: trimesh.Trimesh, check_overhangs: bool = False):
    bmin, bmax = tm.bounds
    dims = bmax - bmin
    print(f"\n[{name}]")
    print(f"  Triangles      : {len(tm.faces):,}")
    print(f"  Watertight     : {tm.is_watertight}")
    print(f"  Valid Volume   : {tm.is_volume} ({tm.volume / 1000.0:.2f} cm^3)")
    print(
        f"  Bounding Box   : X=[{bmin[0]:.2f}, {bmax[0]:.2f}] ({dims[0]:.2f}mm), "
        f"Y=[{bmin[1]:.2f}, {bmax[1]:.2f}] ({dims[1]:.2f}mm), "
        f"Z=[{bmin[2]:.2f}, {bmax[2]:.2f}] ({dims[2]:.2f}mm)"
    )

    if check_overhangs:
        normals = tm.face_normals
        areas = tm.area_faces
        centroids = tm.triangles_center
        bed_mask = (centroids[:, 2] < 0.05) & (normals[:, 2] < -0.99)
        bed_area = areas[bed_mask].sum()
        air_down = (centroids[:, 2] > 0.15) & (normals[:, 2] < -1e-4)
        if np.any(air_down):
            overhang_deg = np.rad2deg(np.arcsin(np.clip(-normals[air_down, 2], 0.0, 1.0)))
            air_areas = areas[air_down]
            gt45 = air_areas[overhang_deg > 45.5].sum()
            gt50 = air_areas[overhang_deg > 50.5].sum()
            gt55 = air_areas[overhang_deg > 55.5].sum()
            max_ang = overhang_deg.max()
        else:
            gt45 = gt50 = gt55 = max_ang = 0.0

        print(f"  Bed Contact Z=0: {bed_area:.1f} mm^2")
        print(
            f"  Overhang Audit : max={max_ang:.1f} deg | "
            f"area >45.5 deg: {gt45:.2f} mm^2 | >50.5 deg: {gt50:.2f} mm^2 | >55.5 deg: {gt55:.2f} mm^2"
        )


# =============================================================================
# Main Build Pipeline
# =============================================================================
def main():
    parser = argparse.ArgumentParser(description="Generate Andrew F. Kisko Nameplate + Drawer STL/3MF")
    parser.add_argument("--logo", default=DEFAULT_LOGO_IMAGE, help="Path to official Kisko logo image")
    parser.add_argument("--outdir", default="/home/antigravity", help="Output directory")
    args = parser.parse_args()

    t_start = time.time()
    os.makedirs(args.outdir, exist_ok=True)
    parts_dir = os.path.join(args.outdir, "parts")
    os.makedirs(parts_dir, exist_ok=True)

    print("1/5 Building precision 49° A-frame stand, hollow drawer bay, sliding drawer & 4 pen holders...")
    stand_m, drawer_print_m, drawer_installed_m, mat_face, info = build_stand_and_drawer()
    print(
        f"    Stand: slant_len={info['slant_len']:.2f}mm, inner faceplate={info['inner_w']:.2f}x{info['inner_h']:.2f}mm, "
        f"tunnel={info['tunnel_w']:.1f}x{info['tunnel_h']:.1f}mm, drawer_len={info['drawer_len']:.1f}mm, "
        f"collision={info['collision_vol']:.4f}mm^3"
    )

    print("2/5 Vectorizing official non-AI Kisko logo & surfing crocodile mascot...")
    logo_layers, (l_minx, l_miny, l_maxx, l_maxy) = extract_official_kisko_logo(args.logo)
    logo_raw_w = l_maxx - l_minx
    logo_raw_h = l_maxy - l_miny

    # Fit official logo cleanly on the left ~44% of the recessed faceplate
    logo_target_h = 54.0
    logo_scale = logo_target_h / logo_raw_h
    logo_target_w = logo_raw_w * logo_scale  # ~83.8mm
    logo_u0 = -info["inner_w"] * 0.5 + 3.2
    logo_v0 = info["v_center"] - logo_target_h * 0.5

    def to_logo_cs(key):
        return shapely_to_cross_section(
            logo_layers[key],
            scale_x=logo_scale,
            scale_y=logo_scale,
            offset_x=logo_u0 - l_minx * logo_scale,
            offset_y=logo_v0 - l_miny * logo_scale,
        )

    cs_red_base = to_logo_cs("red_base")
    cs_surf_orange = to_logo_cs("surf_orange")
    cs_surf_yellow = to_logo_cs("surf_yellow")
    cs_green_croc = to_logo_cs("green_croc")
    cs_belly = to_logo_cs("belly")
    cs_goggles = to_logo_cs("goggles_frame")
    cs_shorts_blue = to_logo_cs("shorts_blue")
    cs_logo_white = to_logo_cs("white")

    print("3/5 Extruding 45°-chamfered 'ANDREW F.' & 'PRODUCT DEVELOPMENT MANAGER' + official logo relief...")
    text_u0 = logo_u0 + logo_target_w + 4.2
    text_u1 = info["inner_w"] * 0.5 - 3.4
    text_width = text_u1 - text_u0

    cs_andrew = text_to_cross_section(
        PRIMARY_NAME,
        FONT_PATH,
        target_height_mm=22.5,
        target_width_mm=text_width,
        letter_spacing_em=0.055,
        bold_offset_mm=0.22,
    )
    cs_andrew = cs_andrew.translate([text_u0, info["v_center"] - 2.5])

    cs_subtitle = text_to_cross_section(
        SUBTITLE,
        FONT_PATH,
        target_height_mm=6.2,
        target_width_mm=text_width,
        letter_spacing_em=0.032,
        bold_offset_mm=0.13,
    )
    cs_subtitle = cs_subtitle.translate([text_u0, info["v_center"] - 15.0])

    # Extrude every sculpted relief layer with true 45° chamfers onto slanted faceplate
    m_andrew = extrude_chamfered(cs_andrew, ANDREW_HEIGHT_MM, ANDREW_CHAMFER_MM).transform(mat_face)
    m_subtitle = extrude_chamfered(cs_subtitle, SUBTITLE_HEIGHT_MM, SUBTITLE_CHAMFER_MM).transform(mat_face)
    m_logo_white = extrude_chamfered(cs_logo_white, LOGO_WHITE_HEIGHT_MM, LOGO_CHAMFER_MM).transform(mat_face)

    m_red_base = extrude_chamfered(cs_red_base, LOGO_RED_HEIGHT_MM, LOGO_CHAMFER_MM).transform(mat_face)
    m_surf_orange = extrude_chamfered(cs_surf_orange, LOGO_RED_HEIGHT_MM, LOGO_CHAMFER_MM).transform(mat_face)
    m_surf_yellow = extrude_chamfered(cs_surf_yellow, LOGO_GREEN_HEIGHT_MM, LOGO_CHAMFER_MM).transform(mat_face)
    m_green_croc = extrude_chamfered(cs_green_croc, LOGO_GREEN_HEIGHT_MM, LOGO_CHAMFER_MM).transform(mat_face)
    m_belly = extrude_chamfered(cs_belly, LOGO_YELLOW_HEIGHT_MM, 0.22).transform(mat_face)
    m_goggles = extrude_chamfered(cs_goggles, LOGO_BLACK_HEIGHT_MM, 0.22).transform(mat_face)
    m_shorts_blue = extrude_chamfered(cs_shorts_blue, LOGO_BLUE_DETAIL_H, 0.22).transform(mat_face)

    # Sculpted blue swim shorts merge directly into the blue stand body!
    stand_with_shorts = stand_m + m_shorts_blue
    m_white_all = m_andrew + m_subtitle + m_logo_white

    print("4/5 Composing unified STL + native 4-color Kobra X & 6-color ACE 2 Pro multi-color assemblies...")
    # Unified single-body stand STL (all reliefs fused solidly into stand)
    unified_stand = (
        stand_with_shorts
        + m_red_base
        + m_surf_orange
        + m_surf_yellow
        + m_green_croc
        + m_belly
        + m_goggles
        + m_white_all
    )

    # --- Native 4-Color Anycubic Kobra X (Slot 1: Blue, Slot 2: White, Slot 3: Red, Slot 4: Green) ---
    # In 4-color mode: sunglasses frame becomes a crisp sculpted blue relief on the stand,
    # surfboard orange -> Red, surfboard yellow -> Green, belly -> raised Green step (matches concept palette!)
    p4_blue = stand_with_shorts + (m_goggles - m_white_all)
    p4_white = m_white_all - p4_blue
    p4_green = (m_green_croc + m_belly + m_surf_yellow) - p4_blue - p4_white
    p4_red = (m_red_base + m_surf_orange) - p4_blue - p4_white - p4_green

    print(
        f"    4-Color overlap check (mm^3): R^G={(p4_red ^ p4_green).volume():.4f}, "
        f"R^W={(p4_red ^ p4_white).volume():.4f}, G^W={(p4_green ^ p4_white).volume():.4f}, "
        f"B^W={(p4_blue ^ p4_white).volume():.4f}"
    )

    # --- Extended 6-Color Kobra X + ACE 2 Pro (adds Slot 5: Black Sunglasses, Slot 6: Yellow/Orange) ---
    p6_blue = stand_with_shorts
    p6_white = m_white_all - p6_blue
    p6_black = m_goggles - p6_blue - p6_white
    p6_yellow = (m_belly + m_surf_orange + m_surf_yellow) - p6_blue - p6_white - p6_black
    p6_green = m_green_croc - p6_blue - p6_white - p6_black - p6_yellow
    p6_red = m_red_base - p6_blue - p6_white - p6_black - p6_yellow - p6_green

    print("5/5 Exporting STLs, sliding drawer, and Kobra X multi-color 3MF files...")
    tm_unified = manifold_to_trimesh(unified_stand)
    tm_drawer_print = manifold_to_trimesh(drawer_print_m)
    tm_drawer_installed = manifold_to_trimesh(drawer_installed_m)

    tm_p4_blue = manifold_to_trimesh(p4_blue)
    tm_p4_white = manifold_to_trimesh(p4_white)
    tm_p4_red = manifold_to_trimesh(p4_red)
    tm_p4_green = manifold_to_trimesh(p4_green)

    # Main deliverables
    stl_stand = os.path.join(args.outdir, "nameplate_andrew_f.stl")
    stl_drawer = os.path.join(args.outdir, "nameplate_andrew_f_drawer.stl")
    tm_unified.export(stl_stand)
    tm_drawer_print.export(stl_drawer)

    # Also update legacy filename nameplate_andrew.stl to match latest build for convenience
    tm_unified.export(os.path.join(args.outdir, "nameplate_andrew.stl"))

    # Export individual color parts (4-color native Kobra X + installed drawer for preview)
    tm_p4_blue.export(os.path.join(parts_dir, "part_1_blue_stand.stl"))
    tm_p4_white.export(os.path.join(parts_dir, "part_2_white_text_and_wave.stl"))
    tm_p4_red.export(os.path.join(parts_dir, "part_3_red_kisko_and_accents.stl"))
    tm_p4_green.export(os.path.join(parts_dir, "part_4_green_crocodile.stl"))
    tm_drawer_installed.export(os.path.join(parts_dir, "part_drawer_installed_ref.stl"))

    # Native 4-Color Anycubic Kobra X project 3MF (Anycubic Slicer Next / OrcaSlicer / Bambu Studio)
    drawer_obj = {"name": "Sliding drawer", "parts": [
        {"name": "Drawer (Slot 1 blue)", "mesh": tm_drawer_print, "extruder": 1}]}
    thumb = os.path.join(args.outdir, "parts", "plate_thumbnail.png")
    thumb = thumb if os.path.exists(thumb) else None

    cols4 = ["#3898EC", "#F7F7F7", "#D92626", "#3AB54A"]
    path_3mf_4c = os.path.join(args.outdir, "nameplate_andrew_f_kobra_x_4color.3mf")
    export_orca_project_3mf(
        [{"name": "Kisko nameplate ANDREW F. (4-color)", "parts": [
            {"name": "Slot1 Blue - stand, pen holders, shorts, sunglasses", "mesh": tm_p4_blue, "extruder": 1},
            {"name": "Slot2 White - name, title, Kisko letters, wave", "mesh": tm_p4_white, "extruder": 2},
            {"name": "Slot3 Red - Kisko plaque, surfboard, accents", "mesh": tm_p4_red, "extruder": 3},
            {"name": "Slot4 Green - surfing crocodile, belly", "mesh": tm_p4_green, "extruder": 4},
        ]}, drawer_obj],
        cols4, path_3mf_4c,
        title="Andrew F. Kisko Nameplate (Anycubic Kobra X 4-Color)",
        project_settings=kobra_x_project_settings(cols4), thumbnail_png=thumb,
    )

    # Extended 6-Color Kobra X + ACE 2 Pro project 3MF
    cols6 = ["#3898EC", "#F7F7F7", "#D92626", "#3AB54A", "#1F242B", "#F5A623"]
    path_3mf_6c = os.path.join(args.outdir, "nameplate_andrew_f_kobra_x_6color_ace2pro.3mf")
    export_orca_project_3mf(
        [{"name": "Kisko nameplate ANDREW F. (6-color)", "parts": [
            {"name": "Slot1 Blue - stand, pen holders, shorts", "mesh": manifold_to_trimesh(p6_blue), "extruder": 1},
            {"name": "Slot2 White - name, title, Kisko letters, wave", "mesh": manifold_to_trimesh(p6_white), "extruder": 2},
            {"name": "Slot3 Red - Kisko plaque, accents", "mesh": manifold_to_trimesh(p6_red), "extruder": 3},
            {"name": "Slot4 Green - surfing crocodile", "mesh": manifold_to_trimesh(p6_green), "extruder": 4},
            {"name": "Slot5 Black - sunglasses", "mesh": manifold_to_trimesh(p6_black), "extruder": 5},
            {"name": "Slot6 Yellow/Orange - surfboard, belly", "mesh": manifold_to_trimesh(p6_yellow), "extruder": 6},
        ]}, drawer_obj],
        cols6, path_3mf_6c,
        title="Andrew F. Kisko Nameplate (Anycubic Kobra X + ACE 2 Pro 6-Color)",
        project_settings=kobra_x_project_settings(cols6), thumbnail_png=thumb,
    )

    # Full geometric & printability audit
    audit_mesh("nameplate_andrew_f.stl (Unified Stand w/ Drawer Bay)", tm_unified, check_overhangs=True)
    audit_mesh("nameplate_andrew_f_drawer.stl (Sliding Drawer - Print Pose)", tm_drawer_print, check_overhangs=True)
    audit_mesh("part_1_blue_stand.stl", tm_p4_blue)
    audit_mesh("part_2_white_text_and_wave.stl", tm_p4_white)
    audit_mesh("part_3_red_kisko_and_accents.stl", tm_p4_red)
    audit_mesh("part_4_green_crocodile.stl", tm_p4_green)

    print(f"\nAll files exported successfully in {time.time() - t_start:.2f}s!")
    for p in [stl_stand, stl_drawer, path_3mf_4c, path_3mf_6c]:
        print(f"  - {p} ({os.path.getsize(p) / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
