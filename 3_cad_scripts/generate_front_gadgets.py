#!/usr/bin/env python3
"""
Modular Snap-On Front Gadgets Generator (8 Face-Down Flush Inlay Badges)
Designed for the 14-track 4.50 mm horizontal groove Kisko Desktop Nameplate Stand.

Verified Fit Tolerance : Standard (delta = 0.00 mm)
Print Orientation      : FACE-DOWN on Z=0 PEI plate with upward-pointing snap railings
                         (rigid 180° Y-rotation, det = +1 -> ZERO mirroring, max overhang = 34.2°)
Flush Inlay Depth      : Equal 0.80 mm (4 layers @ 0.20 mm) for ALL colors + 0.44 mm solid backing

Gadgets:
  01. Focus Mode / Do Not Disturb status badge  (74.0 x 17.4 mm, 4 tracks, 2-color: Red + White)
  02. Canadian Flag                             (30.0 x 17.4 mm, 4 tracks, 2-color: Red + White)
  03. Red Poppy (Remembrance Day)               (22.0 x 22.0 mm, 5 tracks, 3-color: Red + Black + Green)
  04. Ukrainian Flag                            (30.0 x 17.4 mm, 4 tracks, 2-color: Blue + Yellow)
  05. Jamaica Flag                              (30.0 x 17.4 mm, 4 tracks, 3-color: Green + Yellow + Black)
  06. Brazil Flag                               (30.0 x 17.4 mm, 4 tracks, 4-color: Green + Yellow + Blue + White)
  07. Mexico Flag                               (30.0 x 17.4 mm, 4 tracks, 4-color: Green + White + Red + Gold)
  08. Belgium Flag                              (30.0 x 17.4 mm, 4 tracks, 3-color: Black + Yellow + Red)
"""

import argparse
import os
import time

import manifold3d as m3d
import numpy as np
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

import generate_modular_nameplate as mod
import generate_nameplate as base_cad
from kobra_x_profiles import project_settings as kobra_x_project_settings
from orca_3mf import export_orca_project_3mf

SNAP_DELTA_MM = 0.00  # Confirmed best fit from physical snap-test coupon!
FLAG_W = 30.0
FLAG_H = 17.4  # Fits cleanly inside 4 * 4.50 = 18.00 mm tracks
FLAG_R = 1.4


def _rounded_rect_shp(w: float, h: float, r: float) -> Polygon:
    """Centered rounded rectangle polygon in local coords [-w/2, +w/2] x [-h/2, +h/2]."""
    return box(-w * 0.5 + r, -h * 0.5 + r, w * 0.5 - r, h * 0.5 - r).buffer(r, resolution=16)


def _star_polygon(cx: float, cy: float, r_outer: float, r_inner: float = None, points: int = 5) -> Polygon:
    if r_inner is None:
        r_inner = r_outer * 0.42
    pts = []
    for i in range(points * 2):
        ang = np.pi * 0.5 + i * np.pi / points
        rad = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + rad * np.cos(ang), cy + rad * np.sin(ang)))
    return Polygon(pts)


def _text_shapely(text: str, cap_h_mm: float, target_w_mm: float, letter_spacing_em: float = 0.04, bold_offset: float = 0.08):
    cs = base_cad.text_to_cross_section(
        text,
        base_cad.FONT_PATH,
        target_height_mm=cap_h_mm,
        target_width_mm=target_w_mm,
        letter_spacing_em=letter_spacing_em,
        bold_offset_mm=bold_offset,
    )
    geom = mod.cs_to_shapely(cs)
    bx0, by0, bx1, by1 = geom.bounds
    return translate(geom, xoff=-0.5 * (bx0 + bx1), yoff=-0.5 * (by0 + by1))


# =============================================================================
# 2D Vector Designs for All 7 Snap-On Front Gadgets (centered at local 0, 0)
# =============================================================================
def design_01_status_focus_dnd():
    w, h, r = 74.0, 17.4, 2.0
    outer = _rounded_rect_shp(w, h, r)

    # Outer crisp white inner frame (0.85 mm wide inset 0.90 mm from edge)
    frame = outer.buffer(-0.90).difference(outer.buffer(-1.75))

    # Classic Do-Not-Disturb icon on left (centered at x = -26.5)
    ic_x = -26.5
    ring = Point(ic_x, 0.0).buffer(5.35, resolution=32).difference(Point(ic_x, 0.0).buffer(3.60, resolution=32))
    bar = _rounded_rect_shp(6.4, 2.1, 0.75)
    bar = translate(bar, xoff=ic_x, yoff=0.0)
    # Subtle diagonal slash option omitted for crisp unmistakable DND "no entry" stop symbol
    icon_white = unary_union([ring, bar])

    # Stacked bold white text on right zone (x from -17.5 to +32.0 -> width ~49.5 mm)
    tx_c = 7.2
    t_top = translate(_text_shapely("FOCUS MODE", cap_h_mm=4.9, target_w_mm=45.5, bold_offset=0.10), xoff=tx_c, yoff=3.05)
    t_bot = translate(_text_shapely("DO NOT DISTURB", cap_h_mm=3.4, target_w_mm=45.5, bold_offset=0.09), xoff=tx_c, yoff=-3.25)

    # Thin white divider rule centered with generous red breathing room
    rule = box(tx_c - 22.8, -0.52, tx_c + 22.8, -0.02)

    white = unary_union([frame, icon_white, t_top, t_bot, rule]).intersection(outer.buffer(-0.65)).buffer(0)
    return {
        "slug": "gadget_01_status_focus_mode_dnd_2color",
        "title": "Status: Focus Mode / Do Not Disturb (2-Color)",
        "tracks": 4,
        "w": w,
        "h": h,
        "snap_rows_local": (1, 2),
        "snap_x_windows": lambda u0, u1: [(u0 + 5.0, u0 + 18.0), (u1 - 18.0, u1 - 5.0)],
        "outer": outer,
        "colors": [
            ("red", "#D92626", "Slot1_Red_Base_And_Upward_Snap_Rails", None),
            ("white", "#F7F7F7", "Slot2_White_Frame_DND_Icon_Text", white),
        ],
    }


def design_02_flag_canada():
    w, h, r = FLAG_W, FLAG_H, FLAG_R
    outer = _rounded_rect_shp(w, h, r)

    # Authentic 1:2:1 Canadian pale geometry (7.5 mm | 15.0 mm | 7.5 mm)
    white_center = box(-7.5, -h * 0.5 - 1.0, +7.5, +h * 0.5 + 1.0).intersection(outer)

    # Crisp symmetric 11-point Canadian Maple Leaf (11.8 mm tall x 11.2 mm wide, stem >= 1.1 mm wide!)
    half_right = [
        (0.00, 5.75),     # center top apex
        (1.10, 3.65),     # top right inner notch
        (2.35, 4.05),     # upper right side tip
        (1.85, 0.70),     # upper inner valley
        (3.45, 2.35),     # mid right upper point
        (4.15, 1.50),     # mid right notch
        (5.65, 1.95),     # far right wing tip
        (5.15, 0.45),     # mid outer valley
        (5.75, -0.35),    # lower right lobe tip
        (2.75, -2.15),    # lower right valley
        (3.15, -3.10),    # bottom right spur
        (0.55, -2.75),    # top of stem (right)
        (0.62, -5.85),    # bottom of stem (right) -> 1.24 mm wide stem!
        (0.00, -5.85),
    ]
    full_leaf = half_right + [(-x, y) for x, y in reversed(half_right[1:-1])]
    leaf = Polygon(full_leaf).buffer(0.06, join_style=2).buffer(-0.02)
    leaf = translate(leaf, xoff=0.0, yoff=0.15)

    white = white_center.difference(leaf).buffer(0)
    return {
        "slug": "gadget_02_flag_canada_2color",
        "title": "Canadian Flag (2-Color Flush Inlay)",
        "tracks": 4,
        "w": w,
        "h": h,
        "snap_rows_local": (1, 2),
        "snap_x_windows": lambda u0, u1: [(u0 + 3.0, u0 + 11.5), (u1 - 11.5, u1 - 3.0)],
        "outer": outer,
        "colors": [
            ("red", "#D92626", "Slot1_Red_Pales_MapleLeaf_SnapRails", None),
            ("white", "#F7F7F7", "Slot2_White_Center_Field", white),
        ],
    }


def design_03_poppy_remembrance():
    # Die-cut organic 4-petal Remembrance Day Poppy (fits cleanly inside 5 tracks = 22.50 mm!)
    petal_centers = [
        (-4.5, +4.1, 6.2, 5.4, 28),   # top-left
        (+4.4, +4.1, 6.2, 5.4, -28),  # top-right
        (-4.6, -3.8, 6.3, 5.5, -26),  # bottom-left
        (+4.3, -3.9, 6.2, 5.4, 24),   # bottom-right
    ]
    petals = []
    for px, py, rx, ry, ang in petal_centers:
        p = Point(0, 0).buffer(1.0, resolution=32)
        p = scale(p, xfact=rx, yfact=ry)
        p = rotate(p, ang)
        p = translate(p, xoff=px, yoff=py)
        petals.append(p)
    flower = unary_union(petals).buffer(0.35).buffer(-0.20)

    # Small sculpted green leaf peeking cleanly out at lower-right like a classic Legion poppy pin
    leaf_base = Point(0, 0).buffer(1.0, resolution=24)
    leaf_base = scale(leaf_base, xfact=4.8, yfact=2.55)
    leaf_base = rotate(leaf_base, -34)
    leaf = translate(leaf_base, xoff=6.6, yoff=-6.6)
    # Trim leaf point subtly so outer total height stays exactly <= 22.0 mm
    outer = unary_union([flower, leaf]).buffer(0)
    ob = outer.bounds
    sc = 22.0 / max(ob[2] - ob[0], ob[3] - ob[1])
    cx_o, cy_o = 0.5 * (ob[0] + ob[2]), 0.5 * (ob[1] + ob[3])
    norm = lambda g: scale(translate(g, xoff=-cx_o, yoff=-cy_o), xfact=sc, yfact=sc, origin=(0, 0))

    outer = norm(outer)
    flower_n = norm(flower)
    green_leaf_n = norm(leaf).difference(flower_n.buffer(-0.45))

    # Iconic Canadian Legion Remembrance Poppy: solid velvet 4-petal red flower,
    # smooth circular matte-black center button, tiny green center pin, and green leaf!
    black_n = norm(Point(0.0, 0.2).buffer(3.25, resolution=36)).intersection(flower_n.buffer(-1.0)).buffer(0)
    green_pip = norm(Point(0.0, 0.2).buffer(1.10, resolution=28))
    green_n = unary_union([green_leaf_n, green_pip]).buffer(0)
    black_n = black_n.difference(green_n).buffer(0)

    ob2 = outer.bounds
    w, h = ob2[2] - ob2[0], ob2[3] - ob2[1]
    return {
        "slug": "gadget_03_poppy_remembrance_day_3color",
        "title": "Red Poppy - Remembrance Day (3-Color Die-Cut)",
        "tracks": 5,
        "w": w,
        "h": h,
        "snap_rows_local": (1, 3),
        "snap_x_windows": lambda u0, u1: [(u0 + 4.0, u0 + 9.8), (u1 - 9.8, u1 - 4.0)],
        "outer": outer,
        "colors": [
            ("red", "#D92626", "Slot1_Red_Poppy_Petals_And_SnapRails", None),
            ("black", "#1F242B", "Slot2_Black_Center_And_Petal_Creases", black_n),
            ("green", "#3AB54A", "Slot3_Green_Leaf_And_Center_Pip", green_n),
        ],
    }


def design_04_flag_ukraine():
    w, h, r = FLAG_W, FLAG_H, FLAG_R
    outer = _rounded_rect_shp(w, h, r)
    yellow_bottom = box(-w * 0.5 - 1.0, -h * 0.5 - 1.0, +w * 0.5 + 1.0, 0.0).intersection(outer)
    return {
        "slug": "gadget_04_flag_ukraine_2color",
        "title": "Ukrainian Flag (2-Color Flush Inlay)",
        "tracks": 4,
        "w": w,
        "h": h,
        "snap_rows_local": (1, 2),
        "snap_x_windows": lambda u0, u1: [(u0 + 3.0, u0 + 11.5), (u1 - 11.5, u1 - 3.0)],
        "outer": outer,
        "colors": [
            ("blue", "#0057B7", "Slot1_Blue_Top_Band_And_SnapRails", None),
            ("yellow", "#FFD700", "Slot2_Yellow_Bottom_Band", yellow_bottom),
        ],
    }


def design_05_flag_jamaica():
    w, h, r = FLAG_W, FLAG_H, FLAG_R
    outer = _rounded_rect_shp(w, h, r)

    # Diagonal gold saltire cross (3.2 mm bold band corner-to-corner)
    d1 = LineString([(-w * 0.5 - 2.0, -h * 0.5 - 1.16), (+w * 0.5 + 2.0, +h * 0.5 + 1.16)]).buffer(1.62, cap_style=2)
    d2 = LineString([(-w * 0.5 - 2.0, +h * 0.5 + 1.16), (+w * 0.5 + 2.0, -h * 0.5 - 1.16)]).buffer(1.62, cap_style=2)
    gold = unary_union([d1, d2]).intersection(outer).buffer(0)

    # Left and right black triangles (clipped cleanly outside gold saltire)
    tri_l = Polygon([(-w * 0.5 - 1.0, -h * 0.5 - 1.0), (0.0, 0.0), (-w * 0.5 - 1.0, +h * 0.5 + 1.0)])
    tri_r = Polygon([(+w * 0.5 + 1.0, -h * 0.5 - 1.0), (0.0, 0.0), (+w * 0.5 + 1.0, +h * 0.5 + 1.0)])
    black = unary_union([tri_l, tri_r]).intersection(outer).difference(gold).buffer(0)

    return {
        "slug": "gadget_05_flag_jamaica_3color",
        "title": "Jamaica Flag (3-Color Flush Inlay)",
        "tracks": 4,
        "w": w,
        "h": h,
        "snap_rows_local": (1, 2),
        "snap_x_windows": lambda u0, u1: [(u0 + 3.0, u0 + 11.5), (u1 - 11.5, u1 - 3.0)],
        "outer": outer,
        "colors": [
            ("green", "#009B3A", "Slot1_Green_TopBottom_And_SnapRails", None),
            ("yellow", "#FED100", "Slot2_Yellow_Diagonal_Saltire", gold),
            ("black", "#1F242B", "Slot3_Black_Side_Triangles", black),
        ],
    }


def design_06_flag_brazil():
    w, h, r = FLAG_W, FLAG_H, FLAG_R
    outer = _rounded_rect_shp(w, h, r)

    # Authentic central diamond (24.6 x 13.0 mm)
    diamond = Polygon([(0.0, 6.5), (12.3, 0.0), (0.0, -6.5), (-12.3, 0.0)])
    # Central celestial globe (Ø 9.2 mm -> r = 4.6 mm)
    globe = Point(0.0, 0.0).buffer(4.6, resolution=36)

    # Sweeping curved equatorial banner band (1.28 mm wide across the globe, drooping cleanly rightwards)
    arc_pts = []
    for t in np.linspace(-1.0, 1.0, 32):
        # Smooth upward arch sloping slightly down to the right
        bx = t * 5.2
        by = 1.05 - 0.55 * t - 0.95 * (t ** 2)
        arc_pts.append((bx, by))
    banner = LineString(arc_pts).buffer(0.64, cap_style=2).intersection(globe)

    # 5 crisp printable white stars (Ø 0.96 mm -> r_out = 0.48 mm: Spica above + Southern Cross below)
    stars = [
        _star_polygon(1.65, 2.05, 0.55, 0.25),    # Spica (above band)
        _star_polygon(0.0, -1.35, 0.55, 0.25),    # Southern Cross top
        _star_polygon(0.0, -3.25, 0.55, 0.25),    # Southern Cross bottom
        _star_polygon(-1.35, -2.15, 0.52, 0.24),  # Southern Cross left
        _star_polygon(1.35, -2.00, 0.52, 0.24),   # Southern Cross right
    ]
    white = unary_union([banner] + stars).intersection(globe.buffer(-0.15)).buffer(0)
    blue = globe.difference(white).buffer(0)
    yellow = diamond.difference(globe).buffer(0)

    return {
        "slug": "gadget_06_flag_brazil_4color",
        "title": "Brazil Flag (4-Color Flush Inlay)",
        "tracks": 4,
        "w": w,
        "h": h,
        "snap_rows_local": (1, 2),
        "snap_x_windows": lambda u0, u1: [(u0 + 3.0, u0 + 11.5), (u1 - 11.5, u1 - 3.0)],
        "outer": outer,
        "colors": [
            ("green", "#009C3B", "Slot1_Green_Field_And_SnapRails", None),
            ("yellow", "#FFDF00", "Slot2_Yellow_Diamond", yellow),
            ("blue", "#002776", "Slot3_Blue_Celestial_Globe", blue),
            ("white", "#F7F7F7", "Slot4_White_Banner_And_Stars", white),
        ],
    }


def design_07_flag_mexico():
    w, h, r = FLAG_W, FLAG_H, FLAG_R
    outer = _rounded_rect_shp(w, h, r)

    # Exact 1:1:1 vertical tricolor bands (10.0 mm | 10.0 mm | 10.0 mm)
    white_band = box(-5.0, -h * 0.5 - 1.0, +5.0, +h * 0.5 + 1.0).intersection(outer)
    red_band = box(+5.0, -h * 0.5 - 1.0, +w * 0.5 + 1.0, +h * 0.5 + 1.0).intersection(outer)

    # Stylized crisp Mexican Coat of Arms (~8.2 mm wide x 7.6 mm tall) — bold feathered silhouette
    wing_l = Polygon([
        (-0.55, 0.45), (-1.15, 2.15), (-2.35, 3.45), (-3.15, 2.95),
        (-3.95, 2.65), (-3.75, 1.85), (-4.05, 1.25), (-3.45, 0.65),
        (-3.55, 0.05), (-2.45, -0.55), (-1.20, -0.55),
    ])
    wing_r = Polygon([
        (0.55, 0.45), (1.15, 2.25), (2.35, 3.55), (3.15, 3.05),
        (3.95, 2.70), (3.75, 1.90), (4.05, 1.25), (3.45, 0.60),
        (3.55, 0.00), (2.45, -0.55), (1.20, -0.55),
    ])
    body = scale(Point(0.0, 0.25).buffer(1.0, resolution=20), xfact=1.05, yfact=1.85)
    neck = Polygon([(-0.55, 1.4), (-1.25, 2.75), (-0.45, 3.25), (0.35, 2.55), (0.35, 1.4)])
    head = Point(-0.65, 2.95).buffer(0.75, resolution=18)
    beak = Polygon([(-1.25, 3.10), (-2.15, 2.70), (-1.25, 2.45)])
    tail = Polygon([(-0.85, -1.05), (0.85, -1.05), (1.25, -2.05), (-1.25, -2.05)])
    serpent = LineString([(-2.05, 2.55), (-2.75, 1.80), (-2.15, 0.90), (-1.25, 0.50)]).buffer(0.32, cap_style=1)
    # Clean notch between left wing and head/neck so the eagle profile reads immediately!
    head_gap = Point(-1.55, 3.35).buffer(0.55, resolution=16)
    gold_eagle = unary_union([wing_l, wing_r, body, neck, head, beak, tail, serpent]).difference(head_gap.difference(unary_union([head, beak])))
    # Re-add clean sharp head/beak/serpent so wing gap separates cleanly
    gold_eagle = gold_eagle.buffer(0.08).buffer(-0.04)

    # B) Lower green oak/laurel wreath + central cactus pad perched under eagle
    wreath_pts = [
        (3.75 * np.cos(a), -0.45 + 3.65 * np.sin(a))
        for a in np.linspace(np.deg2rad(-164), np.deg2rad(-16), 30)
    ]
    wreath = LineString(wreath_pts).buffer(0.52, cap_style=1)
    cactus = unary_union([
        scale(Point(0.0, -2.65).buffer(1.0, resolution=16), xfact=1.10, yfact=0.70),
        scale(Point(-1.30, -2.25).buffer(1.0, resolution=14), xfact=0.58, yfact=0.48),
        scale(Point(1.30, -2.25).buffer(1.0, resolution=14), xfact=0.58, yfact=0.48),
    ])
    crest_green = unary_union([wreath, cactus]).difference(gold_eagle).buffer(0)

    # Subtract crest from white band (left band + crest_green are both Slot 1 Green)
    white = white_band.difference(unary_union([gold_eagle, crest_green])).buffer(0)

    return {
        "slug": "gadget_07_flag_mexico_4color",
        "title": "Mexico Flag (4-Color Flush Inlay)",
        "tracks": 4,
        "w": w,
        "h": h,
        "snap_rows_local": (1, 2),
        "snap_x_windows": lambda u0, u1: [(u0 + 3.0, u0 + 11.5), (u1 - 11.5, u1 - 3.0)],
        "outer": outer,
        "colors": [
            ("green", "#006847", "Slot1_Green_Band_Wreath_SnapRails", crest_green),
            ("white", "#F7F7F7", "Slot2_White_Center_Band", white),
            ("red", "#CE1126", "Slot3_Red_Right_Band", red_band),
            ("gold", "#C4842D", "Slot4_Gold_Eagle_CoatOfArms", gold_eagle),
        ],
    }


def design_08_flag_belgium():
    w, h, r = FLAG_W, FLAG_H, FLAG_R
    outer = _rounded_rect_shp(w, h, r)
    # Equal vertical tricolor: Black (left) | Yellow (center) | Red (right)
    third = w / 3.0
    yellow_mid = box(-0.5 * third, -h * 0.5 - 1.0, +0.5 * third, +h * 0.5 + 1.0).intersection(outer)
    red_right = box(+0.5 * third, -h * 0.5 - 1.0, +w * 0.5 + 1.0, +h * 0.5 + 1.0).intersection(outer)
    return {
        "slug": "gadget_08_flag_belgium_3color",
        "title": "Belgium Flag (3-Color Flush Inlay)",
        "tracks": 4,
        "w": w,
        "h": h,
        "snap_rows_local": (1, 2),
        "snap_x_windows": lambda u0, u1: [(u0 + 3.0, u0 + 11.5), (u1 - 11.5, u1 - 3.0)],
        "outer": outer,
        "colors": [
            ("black", "#1F242B", "Slot1_Black_Left_Band_And_SnapRails", None),
            ("yellow", "#FDDA24", "Slot2_Yellow_Center_Band", yellow_mid),
            ("red", "#EF3340", "Slot3_Red_Right_Band", red_right),
        ],
    }


ALL_DESIGNS = [
    design_01_status_focus_dnd,
    design_02_flag_canada,
    design_03_poppy_remembrance,
    design_04_flag_ukraine,
    design_05_flag_jamaica,
    design_06_flag_brazil,
    design_07_flag_mexico,
    design_08_flag_belgium,
]


def save_2d_check(designs, out_png: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    def add_geom(ax, geom, facecolor):
        if geom is None or geom.is_empty:
            return
        geoms = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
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

    fig, axes = plt.subplots(2, 4, figsize=(16, 7.2), dpi=140, facecolor="#E2E8F0")
    for ax in axes.flat:
        ax.set_facecolor("#CBD5E1")
        ax.set_aspect("equal")
        ax.axis("off")

    for ax, d in zip(axes.flat, designs):
        outer = d["outer"]
        base_key, base_hex, _, base_extra = d["colors"][0]
        others = [g for _, _, _, g in d["colors"][1:] if g is not None and not g.is_empty]
        # Draw base color on outer minus all non-base layers (so preview shows exact final flush pixels)
        base_fill = outer
        for _, _, _, g in d["colors"][1:]:
            if g is not None and not g.is_empty:
                base_fill = base_fill.difference(g)
        add_geom(ax, base_fill, base_hex)
        for _, hex_col, _, g in d["colors"][1:]:
            add_geom(ax, g, hex_col)
        if base_extra is not None and not base_extra.is_empty:
            add_geom(ax, base_extra, base_hex)
        b = outer.bounds
        pad = 2.5
        ax.set_xlim(b[0] - pad, b[2] + pad)
        ax.set_ylim(b[1] - pad, b[3] + pad)
        ax.set_title(f"{d['title']}\n{d['w']:.1f} x {d['h']:.1f} mm ({d['tracks']} tracks)", fontsize=9.2, fontweight="bold", color="#0F172A")

    if len(designs) < len(axes.flat):
        axes.flat[-1].text(0.5, 0.5, "Standard 0.00 mm\nSnap Tolerance\n\nFace-Down Flush Inlay\n0.80 mm (4 Layers)\nRailings UP\nMax Overhang 34.2°",
                           ha="center", va="center", fontsize=11, fontweight="bold", color="#1E293B", transform=axes.flat[-1].transAxes)
    plt.tight_layout(pad=1.2)
    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    plt.savefig(out_png, dpi=140, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved 2D vector check -> {out_png}")


def build_facedown_badge(spec: dict, stand_m, mat_face, info: dict, install_u_center: float, install_row0: int, delta: float = SNAP_DELTA_MM):
    """Build one complete face-down flush-inlay badge with upward snap railings & strict collision verification."""
    n_tracks = spec["tracks"]
    band_h = n_tracks * mod.GROOVE_PITCH_MM
    v_center = info["v_grid_base"] + (install_row0 + 0.5 * n_tracks) * mod.GROOVE_PITCH_MM

    # Shift local centered polygons to faceplate (u, v) frame
    shift_geom = lambda g: None if g is None else translate(g, xoff=install_u_center, yoff=v_center)
    outer_f = shift_geom(spec["outer"])
    cs_outer = base_cad.shapely_to_cross_section(outer_f)

    u0, v0, u1, v1 = cs_outer.bounds()
    grooves = info["groove_vcs"][install_row0 : install_row0 + n_tracks]
    snap_rows = {grooves[r] for r in spec["snap_rows_local"]}
    snap_wins = spec["snap_x_windows"](u0, u1)

    rib_parts = []
    snap_clips = 0
    for vc in grooves:
        r_m, n_s = mod.add_back_snap_ribs(
            cs_outer,
            [vc],
            delta=delta,
            snap_x_windows=(snap_wins if vc in snap_rows else []),
            min_snap_len=3.0,
        )
        if r_m.volume() > 1e-4:
            rib_parts.append(r_m)
        snap_clips += n_s
    assert snap_clips >= 4, f"{spec['slug']}: expected >= 4 snap clips, got {snap_clips}"

    m_ribs = m3d.Manifold.batch_boolean(rib_parts, m3d.OpType.Add)
    m_backing = cs_outer.extrude(mod.INLAY_BACKING_MM).translate([0.0, 0.0, mod.W_BODY_START])

    # Build flush 0.80 mm color inlays (entry 0 is base/backing color)
    base_key, base_hex, base_label, base_extra = spec["colors"][0]
    other_cs = []
    other_manifolds = {}
    for key, hex_col, label, g in spec["colors"][1:]:
        cs_k = base_cad.shapely_to_cross_section(shift_geom(g))
        other_cs.append(cs_k)
        other_manifolds[key] = cs_k.extrude(mod.INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, mod.W_INLAY_START])

    cs_base_extra = base_cad.shapely_to_cross_section(shift_geom(base_extra)) if base_extra is not None else m3d.CrossSection()
    # Subtract all other colors from cs_outer, then union any explicit base_extra (e.g. Mexico green wreath)
    cs_base_inlay = cs_outer
    for c in other_cs:
        cs_base_inlay = cs_base_inlay - c
    if base_extra is not None:
        cs_base_inlay = cs_base_inlay + cs_base_extra
    m_base_inlay = cs_base_inlay.extrude(mod.INLAY_COLOR_DEPTH_MM).translate([0.0, 0.0, mod.W_INLAY_START])

    # Strict sequential boolean disjointness (base owns backing + upward snap rails!)
    face_parts = {}
    accum = m_ribs + m_backing + m_base_inlay
    face_parts[base_key] = accum
    for key, _, _, _ in spec["colors"][1:]:
        m_clean = other_manifolds[key] - accum
        face_parts[key] = m_clean
        accum = accum + m_clean

    # Verify zero overlap across all pairs + zero collision against 49° grooved stand!
    keys = [k for k, _, _, _ in spec["colors"]]
    max_ov = 0.0
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            max_ov = max(max_ov, (face_parts[keys[i]] ^ face_parts[keys[j]]).volume())
    stand_coll = (stand_m ^ accum.transform(mat_face)).volume()
    assert max_ov < 1e-4, f"{spec['slug']}: color overlap {max_ov:.5f} mm^3"
    assert stand_coll < 0.05, f"{spec['slug']}: stand collision {stand_coll:.5f} mm^3"

    # Rigid 180° Y-rotation -> face-down on Z=0, snap railings pointing UPWARD (+Z), ZERO mirroring!
    print_parts = {
        k: mod.face_to_facedown_bed(v, install_u_center, v_center, mod.W_FRONT_FLUSH)
        for k, v in face_parts.items()
    }
    return print_parts, face_parts, snap_clips, max_ov, stand_coll


def main():
    parser = argparse.ArgumentParser(description="Generate 7 Face-Down Flush Snap-On Front Gadgets")
    parser.add_argument("--outdir", default="/home/antigravity/modular_nameplate/front_gadgets", help="Output directory")
    parser.add_argument("--snap-delta", type=float, default=SNAP_DELTA_MM, help="Snap delta mm (default 0.00 verified Standard)")
    parser.add_argument("--check-png", default=None, help="Path for 2D vector check PNG")
    parser.add_argument("--check-only", action="store_true", help="Only render 2D vector check PNG")
    args = parser.parse_args()

    t0 = time.time()
    designs = [fn() for fn in ALL_DESIGNS]
    if args.check_png or args.check_only:
        save_2d_check(designs, args.check_png or "front_gadgets_2d_check.png")
    if args.check_only:
        return

    parts_dir = os.path.join(args.outdir, "parts")
    ref_dir = "/home/antigravity/modular_nameplate/assembled_preview_ref"
    os.makedirs(parts_dir, exist_ok=True)
    os.makedirs(ref_dir, exist_ok=True)

    stand_m, _, _, mat_face, info = mod.build_grooved_stand_and_drawer()

    # Non-overlapping showcase mount positions on the 14-track 185.2 mm stand faceplate!
    mount_plan = {
        "gadget_01_status_focus_mode_dnd_2color": (-52.0, 9),   # Top-left 4 tracks (k=9..12)
        "gadget_02_flag_canada_2color":           (+12.0, 9),   # Top-mid 4 tracks
        "gadget_03_poppy_remembrance_day_3color": (+66.0, 8),   # Top-right 5 tracks (k=8..12)
        "gadget_04_flag_ukraine_2color":          (-68.0, 1),   # Bottom row 4 tracks (k=1..4)
        "gadget_05_flag_jamaica_3color":          (-24.0, 1),   # Bottom row 4 tracks
        "gadget_06_flag_brazil_4color":           (+20.0, 1),   # Bottom row 4 tracks
        "gadget_07_flag_mexico_4color":           (+64.0, 1),   # Bottom row 4 tracks
        "gadget_08_flag_belgium_3color":          (-24.0, 5),   # Middle row 4 tracks (k=5..8)
    }

    print(f"Building all {len(designs)} face-down flush snap-on front gadgets (Standard delta={args.snap_delta:.2f} mm)...")
    for spec in designs:
        u_c, r0 = mount_plan[spec["slug"]]
        pr_parts, face_parts, snaps, max_ov, coll = build_facedown_badge(
            spec, stand_m, mat_face, info, u_c, r0, delta=args.snap_delta
        )

        # Audit union & export per-color STLs + installed preview refs
        union_m = None
        mf_parts = []
        cols = []
        for idx_c, (key, hex_col, label, _) in enumerate(spec["colors"], 1):
            tm_p = base_cad.manifold_to_trimesh(pr_parts[key])
            assert tm_p.is_watertight and tm_p.is_volume, f"{spec['slug']} part {key} not watertight!"
            stl_p = os.path.join(parts_dir, f"{spec['slug']}_slot{idx_c}_{key}.stl")
            tm_p.export(stl_p)
            base_cad.manifold_to_trimesh(face_parts[key].transform(mat_face)).export(
                os.path.join(ref_dir, f"{spec['slug']}_installed_{key}.stl")
            )
            union_m = pr_parts[key] if union_m is None else (union_m + pr_parts[key])
            mf_parts.append({"name": label, "mesh": tm_p, "extruder": idx_c})
            cols.append(hex_col)

        tm_u = base_cad.manifold_to_trimesh(union_m)
        assert tm_u.is_watertight and tm_u.is_volume
        normals = tm_u.face_normals
        areas = tm_u.area_faces
        cents = tm_u.triangles_center
        air = (cents[:, 2] > 0.15) & (normals[:, 2] < -1e-4)
        max_ang = np.rad2deg(np.arcsin(np.clip(-normals[air, 2], 0.0, 1.0))).max() if np.any(air) else 0.0
        gt45 = areas[air][np.rad2deg(np.arcsin(np.clip(-normals[air, 2], 0.0, 1.0))) > 45.5].sum() if np.any(air) else 0.0
        assert gt45 < 1e-3, f"{spec['slug']} overhang > 45.5 deg: {gt45:.3f} mm^2"

        p_3mf = os.path.join(args.outdir, f"{spec['slug']}.3mf")
        export_orca_project_3mf(
            [{"name": spec["slug"], "parts": mf_parts}],
            cols,
            p_3mf,
            title=spec["title"],
            project_settings=kobra_x_project_settings(cols),
        )
        bmin, bmax = tm_u.bounds
        dims = bmax - bmin
        print(
            f"  [OK] {spec['slug']}.3mf | {dims[0]:.1f}x{dims[1]:.1f}x{dims[2]:.2f} mm | "
            f"{len(cols)} colors | snaps={snaps} | ov={max_ov:.5f} | coll={coll:.5f} | "
            f"max_ovh={max_ang:.1f}° (gt45={gt45:.2f})"
        )

    print(f"\nAll {len(designs)} front gadgets built & verified in {time.time() - t0:.2f}s -> {args.outdir}")


if __name__ == "__main__":
    main()
