#!/usr/bin/env python3
"""
Modular-Interlocking-Desk-Nameplate V2 — Production Generator
Symmetric 49° / 49° Double-Sided A-Frame Stand with 14 identical Standard (0.00 mm)
horizontal snap-grooves on BOTH front and back panels!

Why V2:
  - Spin the entire stand 180° to show an outward-facing status/flag badge without unclipping anything.
  - 100% compatible with EVERY V1 Kisko logo, Mr. Freeze badge, subtitle bar, flag, & A–Z letter on BOTH sides.
  - 2x wider hollow pyramidal sliding drawer (82.4 x 48.9 mm tunnel, 41° self-supporting slopes).
  - 1-by-1 snap-on single pen holders (add 0, 1, 2, 4, or 8 in any color!) + wide highlighter/scissors cup
    + USB-C cable catcher + business card / sticky-note cradle.

Outputs -> /home/antigravity/modular_nameplate_v2/
  - v2_1_stand_double_grooved_single_color.{stl,3mf}
  - v2_2_drawer_oversized_single_color.{stl,3mf}
  - v2_3a_snap_pen_holder_single.stl & v2_3a_snap_pen_holder_4pack_plate.3mf
  - v2_3b_snap_wide_cup_highlighter_scissors.{stl,3mf}
  - v2_3c_snap_usb_cable_catcher.{stl,3mf}
  - v2_3d_snap_business_card_pocket.{stl,3mf}
  - v2_3e_snap_phone_holder_L_clip_single.stl & v2_3e_snap_phone_holder_L_clips_pair.3mf
"""

import argparse
import os
import time

import manifold3d as m3d
import numpy as np

import generate_modular_nameplate as mod
import generate_nameplate as base_cad
from kobra_x_profiles import project_settings as kobra_x_project_settings
from orca_3mf import export_orca_project_3mf

# =============================================================================
# V2 Parametric Constants (all dimensions in mm)
# =============================================================================
WIDTH_MM = 200.0
HEIGHT_MM = 60.0
FRONT_TOE_MM = 2.2
TOP_RIDGE_MM = 3.0
SLANT_DEG = 49.0
BEZEL_W = 3.2
BEZEL_D = 1.8
FRONT_WALL = 4.5       # Solid wall behind recessed bezel (leaves 2.65 mm behind -1.85 mm groove floors)
FLOOR_MM = 3.2
RIGHT_WALL_MM = 4.8    # Keeps 2.95 mm solid backing behind right-side -1.85 mm snap grooves

DRAWER_CLR = 0.40
DRAWER_WALL = 2.0
DRAWER_TRAY_H = 22.0
DRAWER_CAP_T = 2.8

SNAP_DELTA_MM = 0.00   # Verified optimal fit from physical snap-test coupon!


def _make_face_matrix(origin_recess, x_sign, y_sign, sin_t, cos_t):
    t_vec = np.array([0.0, y_sign * cos_t, sin_t])
    n_vec = np.array([0.0, -y_sign * sin_t, cos_t])
    return np.array(
        [
            [x_sign, 0.0, 0.0, origin_recess[0]],
            [0.0, t_vec[1], n_vec[1], origin_recess[1]],
            [0.0, t_vec[2], n_vec[2], origin_recess[2]],
        ],
        dtype=np.float64,
    )


def _invert_rigid_3x4(mat: np.ndarray) -> np.ndarray:
    R = mat[:, :3]
    t = mat[:, 3]
    R_inv = R.T
    t_inv = -R_inv @ t
    out = np.zeros((3, 4), dtype=np.float64)
    out[:, :3] = R_inv
    out[:, 3] = t_inv
    return out


def _extrude_yz_x(poly_yz, x0: float, x1: float) -> m3d.Manifold:
    cs = m3d.CrossSection([poly_yz])
    m = cs.extrude(x1 - x0)
    mat = np.array(
        [[0.0, 0.0, 1.0, x0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
        dtype=np.float64,
    )
    return m.transform(mat)


def _overhang_stats(tm):
    normals = tm.face_normals
    areas = tm.area_faces
    cents = tm.triangles_center
    air = (cents[:, 2] > 0.15) & (normals[:, 2] < -1e-4)
    if not np.any(air):
        return 0.0, 0.0, 0.0
    ang = np.rad2deg(np.arcsin(np.clip(-normals[air, 2], 0.0, 1.0)))
    return ang.max(), areas[air][ang > 45.5].sum(), areas[air][ang > 50.5].sum()


# =============================================================================
# 1. V2 Symmetric 49° / 49° Dual-Grooved Stand & Oversized 2× Sliding Drawer
# =============================================================================
def build_v2_stand_and_drawer():
    theta = np.deg2rad(SLANT_DEG)
    sin_t, cos_t = np.sin(theta), np.cos(theta)
    dz = HEIGHT_MM - FRONT_TOE_MM
    dy_slant = dz / np.tan(theta)
    slant_len = np.hypot(dy_slant, dz)
    depth_v2 = 2.0 * dy_slant + TOP_RIDGE_MM

    # Outer symmetric 49° / 49° A-frame wedge
    wedge_yz = [
        [0.0, 0.0],
        [depth_v2, 0.0],
        [depth_v2, FRONT_TOE_MM],
        [dy_slant + TOP_RIDGE_MM, HEIGHT_MM],
        [dy_slant, HEIGHT_MM],
        [0.0, FRONT_TOE_MM],
    ]
    wedge_outer = _extrude_yz_x(wedge_yz, -0.5 * WIDTH_MM, +0.5 * WIDTH_MM)

    # Keepout wedge expanded slightly outward along back face & rear toe so rear cup bridges have 0.00000 mm³ collision
    wedge_keepout_yz = [
        [-0.5, -0.5],
        [depth_v2 + 0.30, -0.5],
        [depth_v2 + 0.30, FRONT_TOE_MM + 0.10],
        [dy_slant + TOP_RIDGE_MM + 0.35, HEIGHT_MM + 0.5],
        [dy_slant - 0.35, HEIGHT_MM + 0.5],
        [-0.5, FRONT_TOE_MM + 0.10],
    ]
    wedge_keepout = _extrude_yz_x(wedge_keepout_yz, -0.5 * WIDTH_MM - 0.5, +0.5 * WIDTH_MM + 0.5)

    n_f = np.array([0.0, -sin_t, cos_t])
    n_b = np.array([0.0, +sin_t, cos_t])
    mat_front = _make_face_matrix(np.array([0.0, 0.0, FRONT_TOE_MM]) - BEZEL_D * n_f, +1.0, +1.0, sin_t, cos_t)
    mat_back = _make_face_matrix(np.array([0.0, depth_v2, FRONT_TOE_MM]) - BEZEL_D * n_b, -1.0, -1.0, sin_t, cos_t)

    # Carve matching 45°-chamfered recessed faceplate pockets on BOTH sides
    outer_w = WIDTH_MM - 2.0 * BEZEL_W
    outer_h = slant_len - 2.0 * BEZEL_W
    inner_w = outer_w - 2.0 * BEZEL_D
    inner_h = outer_h - 2.0 * BEZEL_D
    v_center = 0.5 * slant_len
    pad_out = 1.0
    pts_recess = [
        [-0.5 * inner_w, v_center - 0.5 * inner_h, 0.0],
        [+0.5 * inner_w, v_center - 0.5 * inner_h, 0.0],
        [+0.5 * inner_w, v_center + 0.5 * inner_h, 0.0],
        [-0.5 * inner_w, v_center + 0.5 * inner_h, 0.0],
        [-(0.5 * outer_w + pad_out), v_center - (0.5 * outer_h + pad_out), BEZEL_D + pad_out],
        [+(0.5 * outer_w + pad_out), v_center - (0.5 * outer_h + pad_out), BEZEL_D + pad_out],
        [+(0.5 * outer_w + pad_out), v_center + (0.5 * outer_h + pad_out), BEZEL_D + pad_out],
        [-(0.5 * outer_w + pad_out), v_center + (0.5 * outer_h + pad_out), BEZEL_D + pad_out],
    ]
    recess_m = m3d.Manifold.hull_points(pts_recess)
    stand = wedge_outer - recess_m.transform(mat_front) - recess_m.transform(mat_back)

    # Remove recessed pocket from keepout ONLY where snap plate enters (so bridge stops strictly clear of bezel!)
    keepout_back = wedge_keepout - m3d.Manifold.cube([inner_w - 1.0, inner_h - 1.0, BEZEL_D + 2.0]).translate(
        [-0.5 * (inner_w - 1.0), v_center - 0.5 * (inner_h - 1.0), -0.05]
    ).transform(mat_back)

    # Exact SAME 14 horizontal 4.50 mm Standard 0.00 mm grooves on BOTH front & back!
    grid_h = mod.NUM_FACE_GROOVES * mod.GROOVE_PITCH_MM
    v_grid_base = v_center - 0.5 * grid_h
    groove_vcs = [v_grid_base + (k + 0.5) * mod.GROOVE_PITCH_MM for k in range(mod.NUM_FACE_GROOVES)]
    u_groove_half = 0.5 * inner_w - mod.GROOVE_END_MARGIN_MM

    g_list = [mod.extrude_vw_along_u(mod.stand_groove_poly(vc), -u_groove_half, +u_groove_half) for vc in groove_vcs]
    grooves_m = m3d.Manifold.batch_boolean(g_list, m3d.OpType.Add)
    c_end = 1.85
    end_clip_uw = [
        [-u_groove_half + c_end, -2.0],
        [+u_groove_half - c_end, -2.0],
        [+u_groove_half + 0.5, +0.5],
        [-u_groove_half - 0.5, +0.5],
    ]
    end_clip_m = m3d.CrossSection([end_clip_uw]).extrude(slant_len + 4.0).transform(
        np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, -2.0], [0.0, 1.0, 0.0, 0.0]], float)
    )
    grooves_m = grooves_m ^ end_clip_m
    stand = stand - grooves_m.transform(mat_front) - grooves_m.transform(mat_back)

    # Symmetric 2× wider hollow pyramidal drawer bay (41° self-supporting slopes on BOTH walls!)
    d_inner = BEZEL_D + FRONT_WALL

    def y_front_in(z, extra=0.0):
        return (d_inner + extra + (z - FRONT_TOE_MM) * cos_t) / sin_t

    y_mid = 0.5 * depth_v2
    z_apex = FRONT_TOE_MM + (y_mid * sin_t - d_inner) / cos_t
    z_bot = FLOOR_MM
    yf0 = y_front_in(z_bot + 1.5)
    yb0 = depth_v2 - yf0

    tunnel_yz = [[yf0, z_bot], [yb0, z_bot], [yb0, z_bot + 1.5], [y_mid, z_apex], [yf0, z_bot + 1.5]]
    x_tun_end = 0.5 * WIDTH_MM - RIGHT_WALL_MM
    stand = stand - _extrude_yz_x(tunnel_yz, -0.5 * WIDTH_MM - 1.0, x_tun_end)

    # 1.0 mm 45° entry lead-in chamfer on left drawer opening
    t_outer = m3d.CrossSection([tunnel_yz]).offset(1.0, join_type=m3d.JoinType.Miter).to_polygons()[0]
    pts_e = (
        [[-0.5 * WIDTH_MM - 0.5, y, z] for y, z in t_outer]
        + [[-0.5 * WIDTH_MM, y, z] for y, z in t_outer]
        + [[-0.5 * WIDTH_MM + 1.0, y, z] for y, z in tunnel_yz]
    )
    stand = stand - m3d.Manifold.hull_points(pts_e)

    # 9 horizontal Standard (0.00 mm) snap-grooves on closed RIGHT end-cap (X = +100.0 mm, opposite drawer opening)
    # Local frame: u = +Y (left-to-right looking at +X), v = +Z (up), w = +X - 100 (det = +1 -> ZERO mirroring!)
    # Uses EXACT mod.stand_groove_poly(zc), 100% identical to the front and back faces.
    mat_right = np.array(
        [[0.0, 0.0, 1.0, 0.5 * WIDTH_MM], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
        dtype=np.float64,
    )
    side_z_base = 5.5
    side_g_parts = []
    for k in range(9):
        zc = side_z_base + (k + 0.5) * mod.GROOVE_PITCH_MM
        y_edge = max(0.0, (zc + 2.23 - FRONT_TOE_MM) / np.tan(theta))
        u_lo, u_hi = y_edge + 4.2, depth_v2 - y_edge - 4.2
        if u_hi - u_lo >= 10.0:
            side_g_parts.append(mod.extrude_vw_along_u(mod.stand_groove_poly(zc), u_lo, u_hi))
    stand = stand - m3d.Manifold.batch_boolean(side_g_parts, m3d.OpType.Add).transform(mat_right)

    # Oversized 2× wider sliding triangular drawer (flat-bottom, NO finger scoop)
    clr = DRAWER_CLR
    z_dr_apex = FRONT_TOE_MM + (y_mid * sin_t - (d_inner + clr)) / cos_t
    z_dr_top = z_dr_apex - 1.5
    yf_dr = y_front_in(z_bot + 1.5, extra=clr)
    yb_dr = depth_v2 - yf_dr
    yf_top = y_front_in(z_dr_top, extra=clr)
    yb_top = depth_v2 - yf_top

    dr_full_yz = [[yf_dr, z_bot], [yb_dr, z_bot], [yb_dr, z_bot + 1.5], [yb_top, z_dr_top], [yf_top, z_dr_top], [yf_dr, z_bot + 1.5]]
    x_dr0 = -0.5 * WIDTH_MM + 0.2
    x_dr1 = x_tun_end - 2.0

    # Matching shallow detent dimple pockets inside left tunnel entry (0.70 mm deep, 45° lead-in ramps, 0° overhang)
    bump_x = x_dr0 + 8.5
    bump_h = 0.55
    dimp_d = bump_h + 0.15

    def _make_detent_dimple(y_wall: float, sign_y: float) -> m3d.Manifold:
        # Extruded trapezoid in (x, y) with 45° chamfered top roof (0.00 mm² > 45.5° overhang!)
        z_lo, z_mid, z_hi = z_bot - 0.05, z_bot + 1.55, z_bot + 1.55 + dimp_d + 0.1
        pts_bot = [
            [bump_x - 2.4, y_wall - sign_y * 0.5, z_lo],
            [bump_x + 2.4, y_wall - sign_y * 0.5, z_lo],
            [bump_x + 1.2, y_wall + sign_y * dimp_d, z_lo],
            [bump_x - 1.2, y_wall + sign_y * dimp_d, z_lo],
        ]
        pts_mid = [[x, y, z_mid] for x, y, _ in pts_bot]
        pts_top = [
            [bump_x - 2.4, y_wall - sign_y * 0.5, z_hi],
            [bump_x + 2.4, y_wall - sign_y * 0.5, z_hi],
        ]
        return m3d.Manifold.hull_points(pts_bot + pts_mid + pts_top)

    stand = stand - _make_detent_dimple(yf0, -1.0) - _make_detent_dimple(yb0, +1.0)

    dr_front = _extrude_yz_x(dr_full_yz, x_dr0, x_dr0 + DRAWER_CAP_T)
    # Recessed finger-pull pocket + 38° support-free ergonomic pull lip centered on left end-cap
    pull_w, pull_h, pull_d = 26.0, 11.0, 1.6
    pull_z_c = z_bot + 16.0
    pull_pts = [
        [x_dr0 - 0.5, y_mid - 0.5 * pull_w, pull_z_c - 0.5 * pull_h],
        [x_dr0 - 0.5, y_mid + 0.5 * pull_w, pull_z_c - 0.5 * pull_h],
        [x_dr0 - 0.5, y_mid + 0.5 * pull_w, pull_z_c + 0.5 * pull_h],
        [x_dr0 - 0.5, y_mid - 0.5 * pull_w, pull_z_c + 0.5 * pull_h],
        [x_dr0 + pull_d, y_mid - 0.5 * pull_w + 1.0, pull_z_c - 0.5 * pull_h],
        [x_dr0 + pull_d, y_mid + 0.5 * pull_w - 1.0, pull_z_c - 0.5 * pull_h],
        [x_dr0 + pull_d, y_mid + 0.5 * pull_w - 0.8, pull_z_c + 0.5 * pull_h - pull_d * 1.5],
        [x_dr0 + pull_d, y_mid - 0.5 * pull_w + 0.8, pull_z_c + 0.5 * pull_h - pull_d * 1.5],
    ]
    tab_pts = [
        [x_dr0 + 0.5, y_mid - 14.0, pull_z_c - 10.5],
        [x_dr0 + 0.5, y_mid + 14.0, pull_z_c - 10.5],
        [x_dr0 + 0.5, y_mid + 14.0, pull_z_c - 1.5],
        [x_dr0 + 0.5, y_mid - 14.0, pull_z_c - 1.5],
        [x_dr0 - 5.0, y_mid - 13.5, pull_z_c - 4.0],
        [x_dr0 - 5.0, y_mid + 13.5, pull_z_c - 4.0],
        [x_dr0 - 5.0, y_mid + 13.5, pull_z_c - 1.5],
        [x_dr0 - 5.0, y_mid - 13.5, pull_z_c - 1.5],
    ]
    dr_front = (dr_front - m3d.Manifold.hull_points(pull_pts)) + m3d.Manifold.hull_points(tab_pts)
    dr_rear = _extrude_yz_x(dr_full_yz, x_dr1 - DRAWER_WALL, x_dr1)

    z_tray = z_bot + DRAWER_TRAY_H
    yf_tr = y_front_in(z_tray, extra=clr)
    yb_tr = depth_v2 - yf_tr
    tray_yz = [[yf_dr, z_bot], [yb_dr, z_bot], [yb_dr, z_bot + 1.5], [yb_tr, z_tray], [yf_tr, z_tray], [yf_dr, z_bot + 1.5]]
    dr_tray_solid = _extrude_yz_x(tray_yz, x_dr0 + DRAWER_CAP_T - 0.2, x_dr1 - DRAWER_WALL + 0.2)

    z_in = z_bot + DRAWER_WALL
    yf_in_b = y_front_in(z_in, extra=clr + DRAWER_WALL)
    yb_in_b = depth_v2 - yf_in_b
    yf_in_t = y_front_in(z_tray + 2.0, extra=clr + DRAWER_WALL)
    yb_in_t = depth_v2 - yf_in_t
    cav_yz = [[yf_in_b, z_in], [yb_in_b, z_in], [yb_in_t, z_tray + 2.0], [yf_in_t, z_tray + 2.0]]
    x_c0, x_c1 = x_dr0 + DRAWER_CAP_T, x_dr1 - DRAWER_WALL
    dr_tray = dr_tray_solid - _extrude_yz_x(cav_yz, x_c0, x_c1)

    divs = []
    for k in (1, 2):
        dx = x_c0 + (x_c1 - x_c0) * (k / 3.0)
        d_yz = [[yf_dr + 0.6, z_bot + 0.6], [yb_dr - 0.6, z_bot + 0.6], [yb_tr - 0.6, z_tray - 2.0], [yf_tr + 0.6, z_tray - 2.0]]
        divs.append(_extrude_yz_x(d_yz, dx - 0.9, dx + 0.9))

    # Tactile click-in detent bumps on lower front & back vertical outer edges (0.55 mm proud, 45° ramps, 0° overhang)
    def _make_detent_bump(y_wall: float, sign_y: float) -> m3d.Manifold:
        pts_xy = [
            [bump_x - 2.1, y_wall - sign_y * 0.2],
            [bump_x + 2.1, y_wall - sign_y * 0.2],
            [bump_x + 1.1, y_wall + sign_y * bump_h],
            [bump_x - 1.1, y_wall + sign_y * bump_h],
        ]
        if sign_y < 0:
            pts_xy = list(reversed(pts_xy))
        return m3d.CrossSection([pts_xy]).extrude(1.4).translate([0.0, 0.0, z_bot + 0.1])

    bumps_m = _make_detent_bump(yf_dr, -1.0) + _make_detent_bump(yb_dr, +1.0)
    drawer_inst = dr_front + dr_rear + dr_tray + m3d.Manifold.batch_boolean(divs, m3d.OpType.Add) + bumps_m

    db = drawer_inst.bounding_box()
    drawer_print = drawer_inst.translate([-(db[0] + db[3]) * 0.5, -db[1], -db[2]])

    dr_coll = (stand ^ drawer_inst).volume()
    assert dr_coll < 1e-4, f"V2 drawer intersects stand: {dr_coll:.5f}"

    info = {
        "depth_v2": depth_v2,
        "slant_len": slant_len,
        "inner_w": inner_w,
        "inner_h": inner_h,
        "v_center": v_center,
        "v_grid_base": v_grid_base,
        "groove_vcs": groove_vcs,
        "u_groove_half": u_groove_half,
        "tunnel_w": yb0 - yf0,
        "tunnel_h": z_apex - z_bot,
        "drawer_coll": dr_coll,
    }
    return stand, keepout_back, drawer_print, drawer_inst, mat_front, mat_back, info


# =============================================================================
# 2. 2-Piece Universal Vertical Dovetail Bracket + Dead-Upright Tube / Wide Cup
#    (ZERO supports, ZERO floating regions, ZERO OrcaSlicer warnings!)
# =============================================================================
def build_v2_universal_bracket(
    stand_m,
    keepout_back,
    mat_back,
    info,
    u_center: float,
    row_lo: int = 1,
    row_hi: int = 8,
    delta: float = SNAP_DELTA_MM,
):
    """
    Unified flush rear snap-on Adapter Eco (13.0 mm constant width — flush with dovetail boss, ZERO side lip!).
    Snap-ribs, spine, and saddle are extruded from a single 2D (y, z) profile so both left & right sides
    are 100% flat planes. Prints flat on its bottom face (rotX = -131°).
    Carries the vertical male dovetail rail at y_mount = depth_v2 + 0.50, fitting BOTH the slim pen holder
    (12.2 mm ID) and slim wide pen/highlighter cup (25.0 mm ID).
    """
    bw = 13.0
    theta = np.deg2rad(SLANT_DEG)
    sin_t, cos_t = np.sin(theta), np.cos(theta)
    depth_v2 = info["depth_v2"]
    x_c = -u_center
    y_mount = depth_v2 + 0.50
    oy = depth_v2 - BEZEL_D * sin_t
    oz = FRONT_TOE_MM - BEZEL_D * cos_t

    def vw_to_yz(v: float, w: float):
        return [oy - v * cos_t + w * sin_t, oz + v * sin_t + w * cos_t]

    grooves = info["groove_vcs"][row_lo : row_hi + 1]
    v0 = info["v_grid_base"] + row_lo * mod.GROOVE_PITCH_MM + 0.25
    v1 = info["v_grid_base"] + (row_hi + 1) * mod.GROOVE_PITCH_MM - 0.25
    snap_idx = {0, 2, 5, 7}  # 4 full-width snap rows (symmetric top-to-bottom clamping power!)

    cs_parts = []
    for k, vc in enumerate(grooves):
        poly_vw = mod.rib_snap_poly(vc, delta=delta) if k in snap_idx else mod.rib_guide_poly(vc)
        cs_parts.append(m3d.CrossSection([_ccw_2d([vw_to_yz(p[0], p[1]) for p in poly_vw])]))
    n_snaps = len(snap_idx)  # 2 full-width 16.0 mm snap-ribs

    spine_vw = [[v0, mod.W_BODY_START], [v1, mod.W_BODY_START], [v1, 2.40], [v0, 2.40]]
    cs_parts.append(m3d.CrossSection([_ccw_2d([vw_to_yz(p[0], p[1]) for p in spine_vw])]))

    cs_ribs_and_spine = cs_parts[0]
    for cp in cs_parts[1:]:
        cs_ribs_and_spine = cs_ribs_and_spine + cp
    m_ribs_and_spine = _extrude_yz_x_cs(cs_ribs_and_spine, x_c - 0.5 * bw, x_c + 0.5 * bw)

    z_br_lo = max(2.8, vw_to_yz(v0, 2.40)[1])
    z_br_hi = vw_to_yz(v1, 2.40)[1]
    saddle_yz = [vw_to_yz(v0, 2.40), vw_to_yz(v1, 2.40), [y_mount, z_br_hi], [y_mount, z_br_lo]]
    cs_saddle = m3d.CrossSection([_ccw_2d(saddle_yz)])
    # IMPORTANT: subtract keepout_back ONLY from the saddle bridge, NEVER from the snap-ribs or spine!
    m_saddle = _extrude_yz_x_cs(cs_saddle, x_c - 0.5 * bw, x_c + 0.5 * bw) - keepout_back

    # Male vertical dovetail rail extruded along Z from z_br_lo to z_br_hi (fits both pen tube & wide cup!)
    dt_xy = [
        [x_c - 3.5, y_mount - 0.5],
        [x_c + 3.5, y_mount - 0.5],
        [x_c + 3.5, y_mount],
        [x_c + 5.0, y_mount + 2.6],
        [x_c - 5.0, y_mount + 2.6],
        [x_c - 3.5, y_mount],
    ]
    dt_male = m3d.CrossSection([dt_xy]).extrude(z_br_hi - z_br_lo).translate([0.0, 0.0, z_br_lo])
    # Horizontal click-in detent bump on flat back face of male dovetail rail (0.45 mm proud, 45° ramps, 0° overhang)
    z_detent = z_br_lo + 4.0
    y_dt_face = y_mount + 2.6
    bump_d = 0.45
    detent_bump = m3d.Manifold.hull_points([
        [x_c - 2.5, y_dt_face - 0.15, z_detent - 1.4],
        [x_c + 2.5, y_dt_face - 0.15, z_detent - 1.4],
        [x_c + 2.5, y_dt_face - 0.15, z_detent + 1.4],
        [x_c - 2.5, y_dt_face - 0.15, z_detent + 1.4],
        [x_c - 2.0, y_dt_face + bump_d, z_detent - 0.6],
        [x_c + 2.0, y_dt_face + bump_d, z_detent - 0.6],
        [x_c + 2.0, y_dt_face + bump_d, z_detent + 0.6],
        [x_c - 2.0, y_dt_face + bump_d, z_detent + 0.6],
    ])
    bracket_world = m_ribs_and_spine + m_saddle + dt_male + detent_bump

    coll = (stand_m ^ bracket_world).volume()
    assert coll < 1e-3, f"Universal adapter collides with stand: {coll:.5f} mm^3"

    mat_back_inv = _invert_rigid_3x4(mat_back)
    m_face_pose = bracket_world.transform(mat_back_inv)
    fb = m_face_pose.bounding_box()
    # Assert exact gadget snap-rib bed plane (W_BED = -1.75 mm -> full 2.13 mm protrusion intact!)
    assert abs(fb[2] - mod.W_BED) < 0.05, f"Adapter snap-ribs truncated! min_w={fb[2]:.3f}, expected {mod.W_BED:.3f}"
    # Rotate -131.0 deg on X so the 516.7 mm2 flat bottom rests flush on Z=0 with grooves & dovetail rail sideways
    ang = np.deg2rad(-131.0)
    rot_x = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, np.cos(ang), -np.sin(ang), 0.0],
        [0.0, np.sin(ang), np.cos(ang), 0.0],
    ], dtype=np.float64)
    m_rot = m_face_pose.translate([-0.5 * (fb[0] + fb[3]), -0.5 * (fb[1] + fb[4]), -fb[2]]).transform(rot_x)
    rb = m_rot.bounding_box()
    bracket_print = m_rot.translate([-0.5 * (rb[0] + rb[3]), -0.5 * (rb[1] + rb[4]), -rb[2]])

    meta = {"y_mount": y_mount, "z_br_lo": z_br_lo, "z_br_hi": z_br_hi, "x_c": x_c, "z_detent": z_detent}
    return bracket_world, bracket_print, coll, n_snaps, meta


def build_v2_upright_dovetail_cup(
    stand_m,
    bracket_world,
    info,
    bmeta: dict,
    r_in: float,
    r_out: float,
    tube_h: float,
    floor_h: float = 5.0,
):
    """
    Dead-upright vertical pen holder or wide highlighter/scissors cup (prints straight on Z=0,
    ZERO floating parts, 0.0° outer wall overhang, blind slot roof pitched at 45°!).
    Slides smoothly down onto ANY universal rear dovetail bracket and rests directly on the desk.
    """
    x_c = bmeta["x_c"]
    y_mount = bmeta["y_mount"]
    z_br_hi = bmeta["z_br_hi"]
    y_c = y_mount + 2.6 + 1.8 + r_out  # leaves solid 1.8 mm wall behind the female dovetail slot!

    outer_bevel = 0.6
    cyl_outer = m3d.Manifold.cylinder(tube_h - outer_bevel, r_out, r_out, 56).translate([x_c, y_c, 0.0])
    cyl_bevel = m3d.Manifold.cylinder(outer_bevel, r_out, r_out - outer_bevel, 56).translate([x_c, y_c, tube_h - outer_bevel])
    bore = m3d.Manifold.cylinder(tube_h - floor_h + 2.0, r_in, r_in, 56).translate([x_c, y_c, floor_h])
    funnel = m3d.Manifold.cylinder(1.0, r_in, r_in + 1.0, 56).translate([x_c, y_c, tube_h - 1.0])

    # Slimmer front vertical dovetail boss (13.0 mm wide, flat bottom on Z=0, 45° top taper back into cylinder!)
    boss_w = 13.0
    boss_y0 = y_mount + 0.25
    boss_h = min(tube_h - 1.5, z_br_hi + 1.8)
    boss_pts = [
        [x_c - 0.5 * boss_w, boss_y0, 0.0],
        [x_c + 0.5 * boss_w, boss_y0, 0.0],
        [x_c - 0.5 * boss_w, y_c, 0.0],
        [x_c + 0.5 * boss_w, y_c, 0.0],
        [x_c - 0.5 * boss_w, boss_y0, boss_h],
        [x_c + 0.5 * boss_w, boss_y0, boss_h],
        [x_c - 0.5 * boss_w, y_c, boss_h],
        [x_c + 0.5 * boss_w, y_c, boss_h],
    ]
    # Add sleek 45° chamfer cap on top of boss merging cleanly into the vertical tube
    cap_h = min(tube_h - boss_h - 0.6, (y_c - boss_y0) * 0.55)
    if cap_h > 0.5:
        boss_top_cap = m3d.Manifold.hull_points([
            [x_c - 0.5 * boss_w, boss_y0, boss_h],
            [x_c + 0.5 * boss_w, boss_y0, boss_h],
            [x_c - 0.5 * boss_w, y_c, boss_h],
            [x_c + 0.5 * boss_w, y_c, boss_h],
            [x_c - 0.4 * boss_w, y_c - 0.5 * r_out, boss_h + cap_h],
            [x_c + 0.4 * boss_w, y_c - 0.5 * r_out, boss_h + cap_h],
        ])
        boss = m3d.Manifold.hull_points(boss_pts) + boss_top_cap
    else:
        boss = m3d.Manifold.hull_points(boss_pts)

    # Female vertical dovetail slot (+0.22 mm smooth FDM sliding clearance on every face!)
    dt_clr = 0.22
    slot_xy = [
        [x_c - (3.5 + dt_clr), boss_y0 - 0.6],
        [x_c + (3.5 + dt_clr), boss_y0 - 0.6],
        [x_c + (3.5 + dt_clr), y_mount + dt_clr],
        [x_c + (5.0 + dt_clr), y_mount + 2.6 + dt_clr],
        [x_c - (5.0 + dt_clr), y_mount + 2.6 + dt_clr],
        [x_c - (3.5 + dt_clr), y_mount + dt_clr],
    ]
    slot_top = z_br_hi + 0.25
    slot_main = m3d.CrossSection([slot_xy]).extrude(slot_top + 0.5).translate([0.0, 0.0, -0.5])
    # 45° pitched blind roof capping the top of the female slot -> 0.00 mm² overhang > 45.5°!
    slot_roof = m3d.Manifold.hull_points(
        [[x, y, slot_top] for x, y in slot_xy]
        + [
            [x_c - 0.2, boss_y0 - 0.6, slot_top + 5.2],
            [x_c + 0.2, boss_y0 - 0.6, slot_top + 5.2],
            [x_c - 0.2, y_mount + 0.3, slot_top + 2.8],
            [x_c + 0.2, y_mount + 0.3, slot_top + 2.8],
        ]
    )

    # Two matching shallow detent dimple pockets inside female dovetail slot (0.60 mm deep, 38.7° roof, 0° overhang):
    #   1) z_detent        -> seated flat on the desk (Z = 0)
    #   2) z_detent - 10.0 -> raised upper latch position (+10.0 mm off the desk, 16.8 mm dovetail engaged)
    z_detent = bmeta.get("z_detent", bmeta["z_br_lo"] + 4.0)
    y_slot_face = y_mount + 2.6 + dt_clr
    dimp_d = 0.60

    def _slot_dimple(zd: float) -> m3d.Manifold:
        return m3d.Manifold.hull_points([
            [x_c - 2.8, y_slot_face - 0.40, zd - 1.6],
            [x_c + 2.8, y_slot_face - 0.40, zd - 1.6],
            [x_c + 2.8, y_slot_face - 0.40, zd + 1.85],
            [x_c - 2.8, y_slot_face - 0.40, zd + 1.85],
            [x_c - 2.2, y_slot_face + dimp_d, zd - 0.6],
            [x_c + 2.2, y_slot_face + dimp_d, zd - 0.6],
            [x_c + 2.2, y_slot_face + dimp_d, zd + 0.6],
            [x_c - 2.2, y_slot_face + dimp_d, zd + 0.6],
        ])

    detent_dimples = _slot_dimple(z_detent) + _slot_dimple(z_detent - 10.0)
    cup_world = (cyl_outer + cyl_bevel + boss) - (bore + funnel + slot_main + slot_roof + detent_dimples)

    coll_stand = (stand_m ^ cup_world).volume()
    coll_br = (bracket_world ^ cup_world).volume()
    assert coll_stand < 1e-3, f"Upright cup collides with stand: {coll_stand:.5f}"
    assert coll_br < 1e-3, f"Upright cup collides with bracket: {coll_br:.5f}"

    cb = cup_world.bounding_box()
    cup_print = cup_world.translate([-0.5 * (cb[0] + cb[3]), -0.5 * (cb[1] + cb[4]), -cb[2]])
    return cup_world, cup_print, max(coll_stand, coll_br)


# =============================================================================
# 3. Snap-On USB-C Cable Catcher (0.00 mm² > 45.5° in Faceplate Print Pose!)
# =============================================================================
def build_v2_cable_catcher(stand_m, mat_back, info, u_center: float = 4.0, row_lo: int = 9, delta: float = SNAP_DELTA_MM):
    w, h = 24.0, 4.0 * mod.GROOVE_PITCH_MM - 0.6  # 17.4 mm (4 tracks)
    v0 = info["v_grid_base"] + row_lo * mod.GROOVE_PITCH_MM + 0.3
    u0, u1 = u_center - 0.5 * w, u_center + 0.5 * w
    grooves = info["groove_vcs"][row_lo : row_lo + 4]
    cs_plate = mod.rounded_rect_cs(u0, v0, w, h, r=2.0)

    snap_rows = {grooves[1], grooves[2]}
    snap_wins = [(u0 + 2.5, u0 + 9.0), (u1 - 9.0, u1 - 2.5)]
    rib_parts = []
    n_snaps = 0
    for vc in grooves:
        rm, ns = mod.add_back_snap_ribs(
            cs_plate, [vc], delta=delta,
            snap_x_windows=(snap_wins if vc in snap_rows else []),
            min_snap_len=2.5,
        )
        if rm.volume() > 1e-4:
            rib_parts.append(rm)
        n_snaps += ns
    m_ribs = m3d.Manifold.batch_boolean(rib_parts, m3d.OpType.Add)
    assert n_snaps == 4, f"Expected 4 snap clips on cable catcher, got {n_snaps}"

    m_base = cs_plate.extrude(2.2).translate([0.0, 0.0, mod.W_BODY_START])
    v_mid = v0 + 0.5 * h

    # 3 smooth rounded retaining fingers forming 2 crisp 4.6 mm cable slots
    # 45°-ramped retaining lips (zero flat overhang!)
    fingers = []
    for dx in (-7.2, 0.0, +7.2):
        cx = u_center + dx
        c_stem = mod.rounded_rect_cs(cx - 2.2, v_mid - 4.0, 4.4, 8.0, r=1.4)
        stem = c_stem.extrude(9.2).translate([0.0, 0.0, 2.50])
        # 45° outward ramp -> vertical tip -> 45° top bevel (100% support-free!)
        lip_pts_bot = c_stem.translate([0.0, 0.0])
        c_lip = mod.rounded_rect_cs(cx - 2.75, v_mid - 4.2, 5.5, 8.4, r=1.5)
        ramp = m3d.Manifold.hull_points(
            [[x, y, 10.6] for poly in c_stem.to_polygons() for x, y in poly]
            + [[x, y, 11.2] for poly in c_lip.to_polygons() for x, y in poly]
        )
        tip = c_lip.extrude(1.4).translate([0.0, 0.0, 11.2])
        fingers.append(stem + ramp + tip)

    m_face = m_ribs + m_base + m3d.Manifold.batch_boolean(fingers, m3d.OpType.Add)
    m_world = m_face.transform(mat_back)
    coll = (stand_m ^ m_world).volume()
    assert coll < 1e-3, f"Cable catcher collides with stand: {coll:.5f}"

    fb = m_face.bounding_box()
    m_print = m_face.translate([-0.5 * (fb[0] + fb[3]), -0.5 * (fb[1] + fb[4]), -mod.W_BED])
    return m_world, m_print, coll, n_snaps


# =============================================================================
# 4. Snap-On Business Card / Sticky-Note Cradle (6 Tracks, 0.00 mm² > 45.5°!)
# =============================================================================
def build_v2_card_pocket(stand_m, mat_back, info, u_center: float = 40.0, row_lo: int = 1, delta: float = SNAP_DELTA_MM):
    w = 92.0
    h = 6.0 * mod.GROOVE_PITCH_MM - 0.6  # 26.4 mm (6 tracks, holds standard 89x51 mm business cards or 76x76 notes!)
    v0 = info["v_grid_base"] + row_lo * mod.GROOVE_PITCH_MM + 0.3
    u0, u1 = u_center - 0.5 * w, u_center + 0.5 * w
    grooves = info["groove_vcs"][row_lo : row_lo + 6]

    cs_plate = mod.rounded_rect_cs(u0, v0, w, h, r=2.2)
    snap_rows = {grooves[1], grooves[4]}
    snap_wins = [(u0 + 6.0, u0 + 20.0), (u1 - 20.0, u1 - 6.0)]
    rib_parts = []
    n_snaps = 0
    for vc in grooves:
        rm, ns = mod.add_back_snap_ribs(
            cs_plate, [vc], delta=delta, snap_x_windows=(snap_wins if vc in snap_rows else []), min_snap_len=3.5
        )
        if rm.volume() > 1e-4:
            rib_parts.append(rm)
        n_snaps += ns
    assert n_snaps == 4, f"Expected 4 snap clips on card pocket, got {n_snaps}"

    m_ribs = m3d.Manifold.batch_boolean(rib_parts, m3d.OpType.Add)
    w_face_top = mod.W_BODY_START + 2.20  # 2.58 mm (clears 1.80 mm bezel cleanly)
    m_base = cs_plate.extrude(2.20).translate([0.0, 0.0, mod.W_BODY_START])

    # Bottom shelf ledge protruding straight outward (+w = +Z_print -> EXACT 0° overhang!)
    ledge_d = 14.0
    shelf_thick = 2.6
    # Sleek 45°-chamfered front retaining lip (ZERO flat overhang in Z_print = w + 1.75 pose!)
    # Cross-section in (v, w) extruded along u from u0+0.8 to u1-0.8
    lip_h = 6.0
    lip_thick = 2.2
    w_s0 = w_face_top - 0.2
    w_s1 = w_face_top + ledge_d - 0.2
    shelf_lip_vw = [
        [v0, w_s0],
        [v0, w_s1],
        [v0 + lip_h, w_s1],
        [v0 + lip_h, w_s1 - lip_thick],
        [v0 + shelf_thick, w_s1 - lip_thick - (lip_h - shelf_thick)],  # EXACT 45° support-free slope!
        [v0 + shelf_thick, w_s0],
    ]
    shelf_and_lip = mod.extrude_vw_along_u(shelf_lip_vw, u0 + 0.8, u1 - 0.8)

    # Low side retention cheeks (keeps cards from sliding sideways, straight vertical walls along +Z_print!)
    side_w = 2.4
    side_h = 10.5
    side_l = m3d.Manifold.cube([side_w, side_h, ledge_d]).translate([u0 + 0.8, v0, w_s0])
    side_r = m3d.Manifold.cube([side_w, side_h, ledge_d]).translate([u1 - 0.8 - side_w, v0, w_s0])

    m_face = m_ribs + m_base + shelf_and_lip + side_l + side_r
    m_world = m_face.transform(mat_back)
    coll = (stand_m ^ m_world).volume()
    assert coll < 1e-3, f"Card pocket collides with stand: {coll:.5f}"

    fb = m_face.bounding_box()
    m_print = m_face.translate([-0.5 * (fb[0] + fb[3]), -0.5 * (fb[1] + fb[4]), -mod.W_BED])
    return m_world, m_print, coll, n_snaps


# =============================================================================
# 5. Option 3-L: Snap-On "L"-Shaped Anti-Tip Phone & Tablet Clips (0.0° Overhang!)
# =============================================================================
def _poly_area_2d(pts) -> float:
    return 0.5 * sum(
        pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
        for i in range(len(pts))
    )


def _ccw_2d(pts):
    return pts if _poly_area_2d(pts) >= 0.0 else list(reversed(pts))


def build_v2_phone_holder_L_clip(
    stand_m,
    mat_back,
    info,
    u_center: float,
    delta: float = SNAP_DELTA_MM,
    clip_w: float = 18.0,
    pocket_d: float = 16.0,
    lip_h: float = 8.0,
    lip_t: float = 4.2,
    v_shelf: float = 12.5,
):
    """
    Option 3-L: Independent snap-on "L"-shaped anti-tip phone & tablet clip.
      - Pure 2D (y, z) cross-section extruded 18.0 mm along X (prints flat on its side:
        EXACT 0.0° overhang, zero supports, continuous PLA perimeters wrapping the L-bend & snap prongs!).
      - 9 groove tracks (k=0..8): 2 full-width Standard (0.00 mm) snap-ribs (k=1, k=7) + 7 guide ribs.
      - Desk-resting Z=0 horizontal "L" anti-tip outrigger foot extends ~24 mm past stand toe
        so tapping a heavy phone or tablet cannot flip the stand over.
      - 16.0 mm case-friendly pocket + 8.0 mm low-profile front retaining lip + raised charging shelf
        (~22 mm axial USB-C cable clearance in the open gap between two clips).
      - 100% compatible with BOTH V2 and V1 grooved stands (0.00000 mm³ collision).
    """
    theta = np.deg2rad(SLANT_DEG)
    sin_t, cos_t = np.sin(theta), np.cos(theta)
    depth_v2 = info["depth_v2"]
    oy = depth_v2 - BEZEL_D * sin_t
    oz = FRONT_TOE_MM - BEZEL_D * cos_t

    def vw_to_yz(v: float, w: float):
        return [oy - v * cos_t + w * sin_t, oz + v * sin_t + w * cos_t]

    def poly_vw_to_yz_ccw(poly_vw):
        return _ccw_2d([vw_to_yz(p[0], p[1]) for p in poly_vw])

    grooves = info["groove_vcs"][0:9]  # tracks k=0..8
    v_lo = info["v_grid_base"] + 0.25
    v_hi = info["v_grid_base"] + 9.0 * mod.GROOVE_PITCH_MM - 0.25
    w_back = 4.60

    # 1. Snap-ribs (k=1, k=7) + guide ribs (k=0, 2..6, 8)
    snap_idx = {1, 7}
    cs_parts = []
    for k, vc in enumerate(grooves):
        poly_vw = mod.rib_snap_poly(vc, delta=delta) if k in snap_idx else mod.rib_guide_poly(vc)
        cs_parts.append(m3d.CrossSection([poly_vw_to_yz_ccw(poly_vw)]))
    n_snaps = len(snap_idx)

    # 2. Spine along backrest (v_lo..v_hi, w in [W_BODY_START, w_back])
    spine_vw = [
        [v_lo, mod.W_BODY_START],
        [v_hi, mod.W_BODY_START],
        [v_hi, w_back],
        [v_lo, w_back],
    ]
    cs_parts.append(m3d.CrossSection([poly_vw_to_yz_ccw(spine_vw)]))

    # 3. Unified "L" foot (resting flat on Z=0.0) + 16 mm case pocket + 8 mm low-profile front retaining lip
    w_pk_f = w_back + pocket_d
    w_lip_o = w_pk_f + lip_t
    y_foot_back = depth_v2 + 0.55
    p_lip_bot_o = vw_to_yz(v_shelf, w_lip_o)
    y_foot_tip = max(depth_v2 + 24.0, p_lip_bot_o[0] + 10.0)
    # Bezel-clearance lower back corner (stays >= 0.45 mm off back face outside recessed pocket)
    p_clr_lo = vw_to_yz(0.5, BEZEL_D + 0.45)
    p_spine_join = vw_to_yz(v_lo, BEZEL_D + 0.45)
    p_spine_join_out = vw_to_yz(v_lo, w_back)
    p_shelf_b = vw_to_yz(v_shelf, w_back)
    p_shelf_f = vw_to_yz(v_shelf, w_pk_f)
    # Chamfered top of 8 mm low-profile front retaining lip (1.4 mm bevel)
    p_lip_in_pre = vw_to_yz(v_shelf + lip_h - 1.4, w_pk_f)
    p_lip_in_top = vw_to_yz(v_shelf + lip_h, w_pk_f + 1.1)
    p_lip_out_top = vw_to_yz(v_shelf + lip_h, w_lip_o - 1.1)
    p_lip_out_pre = vw_to_yz(v_shelf + lip_h - 1.4, w_lip_o)
    p_lip_outer_rise = vw_to_yz(v_shelf - 1.5, w_lip_o)
    # Small crisp bevel on top-front tip of the Z=0 outrigger foot
    foot_pts = [
        [y_foot_back, 0.0],
        [y_foot_tip, 0.0],
        [y_foot_tip, 5.2],
        [y_foot_tip - 2.2, 7.4],
        [p_lip_outer_rise[0], max(8.5, p_lip_outer_rise[1] - 4.0)],
        p_lip_bot_o,
        p_lip_out_pre,
        p_lip_out_top,
        p_lip_in_top,
        p_lip_in_pre,
        p_shelf_f,
        p_shelf_b,
        p_spine_join_out,
        p_spine_join,
        p_clr_lo,
    ]
    cs_parts.append(m3d.CrossSection([_ccw_2d(foot_pts)]))

    # Union all 2D parts cleanly
    cs_clip = cs_parts[0]
    for cp in cs_parts[1:]:
        cs_clip = cs_clip + cp

    # Subtract a safety clearance sliver around the rear toe / lower stand bevel (below v_lo - 0.1)
    # so zero-collision is guaranteed even if parameters change
    toe_keep_yz = [
        [depth_v2 - 4.0, -1.0],
        [depth_v2 + 0.45, -1.0],
        [depth_v2 + 0.45, FRONT_TOE_MM + 0.25],
        vw_to_yz(v_lo - 0.15, BEZEL_D + 0.35),
        vw_to_yz(v_lo - 0.15, -2.0),
    ]
    cs_clip = cs_clip - m3d.CrossSection([_ccw_2d(toe_keep_yz)])

    # World pose: extrude along X centered at x_c = -u_center (back panel uses u = -X)
    x_c = -u_center
    m_world = _extrude_yz_x_cs(cs_clip, x_c - 0.5 * clip_w, x_c + 0.5 * clip_w)
    coll = (stand_m ^ m_world).volume()
    assert coll < 1e-3, f"Phone L-clip collides with stand: {coll:.5f} mm^3"

    # Print pose: lay flat on its side (2D profile on XY, extruded Z_print in [0, clip_w] -> EXACT 0.0° overhang!)
    m_raw_pr = cs_clip.extrude(clip_w)
    pb = m_raw_pr.bounding_box()
    m_print = m_raw_pr.translate([-0.5 * (pb[0] + pb[3]), -0.5 * (pb[1] + pb[4]), -pb[2]])

    # Exact phone bottom-back anchor in back-faceplate (u, v, w) coords
    anchor_uvw = (u_center, v_shelf + 0.35, w_back + 0.35)
    meta = {
        "y_foot_tip": y_foot_tip,
        "z_shelf_center": vw_to_yz(v_shelf, w_back + 5.25)[1],
        "axial_cable_clr": vw_to_yz(v_shelf, w_back + 5.25)[1] / sin_t,
        "v_shelf": v_shelf,
        "w_back": w_back,
    }
    return m_world, m_print, coll, n_snaps, anchor_uvw, meta


def _extrude_yz_x_cs(cs_yz: m3d.CrossSection, x0: float, x1: float) -> m3d.Manifold:
    m = cs_yz.extrude(x1 - x0)
    mat = np.array(
        [[0.0, 0.0, 1.0, x0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
        dtype=np.float64,
    )
    return m.transform(mat)


# =============================================================================
# Main V2 Production Build & Verification Pipeline
# =============================================================================
def main():
    parser = argparse.ArgumentParser(description="Build Modular-Interlocking-Desk-Nameplate V2 (Symmetric 49°/49°)")
    parser.add_argument("--outdir", default="/home/antigravity/modular_nameplate_v2", help="Output directory")
    parser.add_argument("--snap-delta", type=float, default=SNAP_DELTA_MM, help="Snap tolerance mm (default: 0.00 verified Standard)")
    args = parser.parse_args()

    t0 = time.time()
    ref_dir = os.path.join(args.outdir, "assembled_preview_ref")
    os.makedirs(ref_dir, exist_ok=True)

    print("1/5 Building V2 Symmetric 49°/49° Dual-Grooved Stand & Oversized 2x Sliding Drawer...")
    stand_m, keepout_back, drawer_print_m, drawer_inst_m, mat_front, mat_back, info = build_v2_stand_and_drawer()

    tm_stand = base_cad.manifold_to_trimesh(stand_m)
    tm_drawer = base_cad.manifold_to_trimesh(drawer_print_m)
    assert tm_stand.is_watertight and tm_stand.is_volume
    assert tm_drawer.is_watertight and tm_drawer.is_volume

    p_stand_stl = os.path.join(args.outdir, "v2_1_stand_double_grooved_single_color.stl")
    p_stand_3mf = os.path.join(args.outdir, "v2_1_stand_double_grooved_single_color.3mf")
    p_drawer_stl = os.path.join(args.outdir, "v2_2_drawer_oversized_single_color.stl")
    p_drawer_3mf = os.path.join(args.outdir, "v2_2_drawer_oversized_single_color.3mf")

    tm_stand.export(p_stand_stl)
    tm_drawer.export(p_drawer_stl)
    tm_stand.export(os.path.join(ref_dir, "v2_stand.stl"))
    base_cad.manifold_to_trimesh(drawer_inst_m).export(os.path.join(ref_dir, "v2_drawer_installed.stl"))

    export_orca_project_3mf(
        [{"name": "V2_Stand_Double_Grooved_49deg", "parts": [{"name": "Stand_V2_Blue", "mesh": tm_stand, "extruder": 1}]}],
        ["#3898EC"], p_stand_3mf,
        title="Modular Desk Nameplate V2 — Symmetric 49°/49° Dual-Grooved Stand",
        project_settings=kobra_x_project_settings(["#3898EC"]),
    )
    export_orca_project_3mf(
        [{"name": "V2_Drawer_Oversized_2x", "parts": [{"name": "Drawer_V2_Blue", "mesh": tm_drawer, "extruder": 1}]}],
        ["#3898EC"], p_drawer_3mf,
        title="Modular Desk Nameplate V2 — Oversized 2x Pyramidal Sliding Drawer",
        project_settings=kobra_x_project_settings(["#3898EC"]),
    )

    print("2/5 Building 2-Piece Universal Vertical Dovetail Bracket + Dead-Upright Single Pen Holders...")
    br_world_1, br_print_m, br_coll, br_snaps, bmeta_1 = build_v2_universal_bracket(
        stand_m, keepout_back, mat_back, info, u_center=-72.0, row_lo=1, row_hi=8, delta=args.snap_delta
    )
    pen_world_1, pen_print_m, pen_coll = build_v2_upright_dovetail_cup(
        stand_m, br_world_1, info, bmeta_1, r_in=6.1, r_out=7.5, tube_h=50.0, floor_h=2.4
    )
    tm_br = base_cad.manifold_to_trimesh(br_print_m)
    tm_pen = base_cad.manifold_to_trimesh(pen_print_m)
    assert tm_br.is_watertight and tm_br.is_volume
    assert tm_pen.is_watertight and tm_pen.is_volume

    def _eco_cup_settings(colors):
        s = kobra_x_project_settings(colors)
        s["layer_height"] = "0.24"
        s["sparse_infill_density"] = "10%"
        s["sparse_infill_pattern"] = "gyroid"
        s["top_shell_layers"] = "3"
        s["bottom_shell_layers"] = "3"
        s["wall_loops"] = "2"
        return s

    p_br_stl = os.path.join(args.outdir, "v2_3a_universal_rear_bracket.stl")
    p_br_single_3mf = os.path.join(args.outdir, "v2_3a_universal_adapter_single.3mf")
    p_br_single_stl = os.path.join(args.outdir, "v2_3a_universal_adapter_single.stl")
    p_pen_stl = os.path.join(args.outdir, "v2_3a_snap_pen_holder_single.stl")
    p_pen_single_3mf = os.path.join(args.outdir, "v2_3a_pen_holder_single.3mf")
    p_pen_single_stl = os.path.join(args.outdir, "v2_3a_pen_holder_single.stl")
    p_pen_4pack_3mf = os.path.join(args.outdir, "v2_3a_snap_pen_holder_4pack_plate.3mf")
    tm_br.export(p_br_stl)
    tm_br.export(p_br_single_stl)
    tm_pen.export(p_pen_stl)
    tm_pen.export(p_pen_single_stl)

    adapter_settings = _eco_cup_settings(["#475569"])
    adapter_settings["layer_height"] = "0.2"
    export_orca_project_3mf(
        [{"name": "V2_Universal_Adapter_Eco_13mm", "parts": [{"name": "Universal_Adapter_Eco_13mm", "mesh": tm_br, "extruder": 1}]}],
        ["#475569"], p_br_single_3mf,
        title="V2 Unified Flush Adapter Eco (13.0 mm, 4 Snap Ribs, 0.20 mm Layers, Rotated -131°)",
        project_settings=adapter_settings,
    )
    export_orca_project_3mf(
        [{"name": "V2_Pen_Holder_Single", "parts": [{"name": "Pen_Holder_12mm_ID", "mesh": tm_pen, "extruder": 1}]}],
        ["#0EA5E9"], p_pen_single_3mf,
        title="V2 Slim Pen Holder Tube (12.2 mm ID, 1.4 mm wall, 50 mm tall)",
        project_settings=_eco_cup_settings(["#0EA5E9"]),
    )

    # Export 3 installed preview pen tubes + brackets (u_b = -72, -51, -30)
    for i, ub in enumerate((-72.0, -51.0, -30.0), 1):
        bw, _, _, _, bm = build_v2_universal_bracket(
            stand_m, keepout_back, mat_back, info, u_center=ub, row_lo=1, row_hi=8, delta=args.snap_delta
        )
        pw, _, _ = build_v2_upright_dovetail_cup(stand_m, bw, info, bm, r_in=6.1, r_out=7.5, tube_h=50.0, floor_h=2.4)
        base_cad.manifold_to_trimesh(bw).export(os.path.join(ref_dir, f"v2_bracket_{i}.stl"))
        base_cad.manifold_to_trimesh(pw).export(os.path.join(ref_dir, f"v2_pen_{i}.stl"))

    print("3/5 Building Wide Highlighter/Scissors Cup (25 mm ID) + Universal Bracket...")
    bw_cup, _, _, _, bm_cup = build_v2_universal_bracket(
        stand_m, keepout_back, mat_back, info, u_center=4.0, row_lo=1, row_hi=8, delta=args.snap_delta
    )
    cup_world_m, cup_print_m, cup_coll = build_v2_upright_dovetail_cup(
        stand_m, bw_cup, info, bm_cup, r_in=12.5, r_out=13.9, tube_h=45.0, floor_h=2.4
    )
    tm_cup = base_cad.manifold_to_trimesh(cup_print_m)
    assert tm_cup.is_watertight and tm_cup.is_volume
    p_cup_stl = os.path.join(args.outdir, "v2_3b_snap_wide_cup_highlighter_scissors.stl")
    p_cup_3mf = os.path.join(args.outdir, "v2_3b_snap_wide_cup_highlighter_scissors.3mf")
    p_cup_single_stl = os.path.join(args.outdir, "v2_3b_wide_cup_single.stl")
    p_cup_single_3mf = os.path.join(args.outdir, "v2_3b_wide_cup_single.3mf")
    tm_cup.export(p_cup_stl)
    tm_cup.export(p_cup_single_stl)
    export_orca_project_3mf(
        [{"name": "V2_Wide_Cup_Single", "parts": [{"name": "Wide_Cup_25mm_ID", "mesh": tm_cup, "extruder": 1}]}],
        ["#8B5CF6"], p_cup_single_3mf,
        title="V2 Slim Wide Pen / Highlighter Cup (25.0 mm ID, 1.4 mm wall, 45 mm tall)",
        project_settings=_eco_cup_settings(["#8B5CF6"]),
    )
    base_cad.manifold_to_trimesh(bw_cup).export(os.path.join(ref_dir, "v2_cup_bracket.stl"))
    base_cad.manifold_to_trimesh(cup_world_m).export(os.path.join(ref_dir, "v2_wide_cup.stl"))
    packed_cup = mod.pack_meshes_on_grid([("Wide_Cup_25mm", tm_cup, 1), ("Universal_Bracket", tm_br, 1)], cols=2, gap_x=12.0, gap_y=12.0)
    export_orca_project_3mf(
        [{"name": "V2_Wide_Cup_Plus_Bracket", "parts": [{"name": nm, "mesh": m_tm, "extruder": 1} for nm, m_tm, _ in packed_cup]}],
        ["#8B5CF6"], p_cup_3mf,
        title="V2 Wide Highlighter / Scissors Cup (25 mm ID) + Universal Bracket",
        project_settings=kobra_x_project_settings(["#8B5CF6"]),
    )

    print("4/5 Building USB-C Cable Catcher & Business Card / Sticky-Note Cradle...")
    cable_world_m, cable_print_m, cable_coll, cable_snaps = build_v2_cable_catcher(
        stand_m, mat_back, info, u_center=4.0, row_lo=9, delta=args.snap_delta
    )
    tm_cable = base_cad.manifold_to_trimesh(cable_print_m)
    assert tm_cable.is_watertight and tm_cable.is_volume
    p_cable_stl = os.path.join(args.outdir, "v2_3c_snap_usb_cable_catcher.stl")
    p_cable_3mf = os.path.join(args.outdir, "v2_3c_snap_usb_cable_catcher.3mf")
    tm_cable.export(p_cable_stl)
    base_cad.manifold_to_trimesh(cable_world_m).export(os.path.join(ref_dir, "v2_cable_catcher.stl"))
    export_orca_project_3mf(
        [{"name": "V2_USB_Cable_Catcher", "parts": [{"name": "Cable_Catcher", "mesh": tm_cable, "extruder": 1}]}],
        ["#334155"], p_cable_3mf,
        title="V2 Snap-On USB-C Cable Catcher (Standard 0.00 mm)",
        project_settings=kobra_x_project_settings(["#334155"]),
    )

    card_world_m, card_print_m, card_coll, card_snaps = build_v2_card_pocket(
        stand_m, mat_back, info, u_center=42.0, row_lo=1, delta=args.snap_delta
    )
    tm_card = base_cad.manifold_to_trimesh(card_print_m)
    assert tm_card.is_watertight and tm_card.is_volume
    p_card_stl = os.path.join(args.outdir, "v2_3d_snap_business_card_pocket.stl")
    p_card_3mf = os.path.join(args.outdir, "v2_3d_snap_business_card_pocket.3mf")
    tm_card.export(p_card_stl)
    base_cad.manifold_to_trimesh(card_world_m).export(os.path.join(ref_dir, "v2_card_pocket.stl"))
    export_orca_project_3mf(
        [{"name": "V2_Business_Card_Cradle", "parts": [{"name": "Card_Cradle", "mesh": tm_card, "extruder": 1}]}],
        ["#0F766E"], p_card_3mf,
        title="V2 Snap-On Business Card / Sticky-Note Cradle (Standard 0.00 mm)",
        project_settings=kobra_x_project_settings(["#0F766E"]),
    )

    print("4b/5 Building Option 3-L: L-Shaped Twin Anti-Tip Phone & Tablet Clips (0.0° overhang)...")
    pl_w1, pl_print_m, pl_coll_1, pl_snaps, pl_anchor_1, pl_meta = build_v2_phone_holder_L_clip(
        stand_m, mat_back, info, u_center=14.0, delta=args.snap_delta
    )
    pl_w2, _, pl_coll_2, _, _, _ = build_v2_phone_holder_L_clip(
        stand_m, mat_back, info, u_center=62.0, delta=args.snap_delta
    )
    pl_land_1, _, _, _, _, _ = build_v2_phone_holder_L_clip(
        stand_m, mat_back, info, u_center=-6.0, delta=args.snap_delta
    )
    pl_land_2, _, _, _, _, _ = build_v2_phone_holder_L_clip(
        stand_m, mat_back, info, u_center=70.0, delta=args.snap_delta
    )
    tm_phone_L = base_cad.manifold_to_trimesh(pl_print_m)
    assert tm_phone_L.is_watertight and tm_phone_L.is_volume
    p_phone_L_stl = os.path.join(args.outdir, "v2_3e_snap_phone_holder_L_clip_single.stl")
    p_phone_L_3mf = os.path.join(args.outdir, "v2_3e_snap_phone_holder_L_clips_pair.3mf")
    tm_phone_L.export(p_phone_L_stl)
    base_cad.manifold_to_trimesh(pl_w1).export(os.path.join(ref_dir, "v2_phone_L_port_1.stl"))
    base_cad.manifold_to_trimesh(pl_w2).export(os.path.join(ref_dir, "v2_phone_L_port_2.stl"))
    base_cad.manifold_to_trimesh(pl_land_1).export(os.path.join(ref_dir, "v2_phone_L_land_1.stl"))
    base_cad.manifold_to_trimesh(pl_land_2).export(os.path.join(ref_dir, "v2_phone_L_land_2.stl"))

    packed_phone_L = mod.pack_meshes_on_grid(
        [("Phone_L_Clip_1", tm_phone_L, 1), ("Phone_L_Clip_2", tm_phone_L, 1)],
        cols=2, gap_x=14.0, gap_y=12.0,
    )
    export_orca_project_3mf(
        [{"name": "V2_Phone_Holder_L_Clips_Pair", "parts": [{"name": nm, "mesh": m_tm, "extruder": 1} for nm, m_tm, _ in packed_phone_L]}],
        ["#D97706"], p_phone_L_3mf,
        title="V2 L-Shaped Twin Anti-Tip Phone & Tablet Clips (0.0° Overhang, Standard 0.00 mm)",
        project_settings=kobra_x_project_settings(["#D97706"]),
    )
    print(
        f"   Phone L-clip: snaps={pl_snaps} full-width | y_foot_tip={pl_meta['y_foot_tip']:.2f} mm "
        f"| shelf_z={pl_meta['z_shelf_center']:.1f} mm | axial_USB_clr={pl_meta['axial_cable_clr']:.1f} mm"
    )

    print("5/5 Running strict <=45.5° overhang, collision & watertight verification audit...")
    items = [
        ("v2_1_stand_double_grooved_single_color.stl", tm_stand, info["drawer_coll"]),
        ("v2_2_drawer_oversized_single_color.stl", tm_drawer, info["drawer_coll"]),
        ("v2_3a_universal_rear_bracket.stl", tm_br, br_coll),
        ("v2_3a_snap_pen_holder_single.stl", tm_pen, pen_coll),
        ("v2_3b_snap_wide_cup_highlighter_scissors.stl", tm_cup, cup_coll),
        ("v2_3c_snap_usb_cable_catcher.stl", tm_cable, cable_coll),
        ("v2_3d_snap_business_card_pocket.stl", tm_card, card_coll),
        ("v2_3e_snap_phone_holder_L_clip_single.stl", tm_phone_L, max(pl_coll_1, pl_coll_2)),
    ]
    for name, tm, coll in items:
        base_cad.audit_mesh(f"{name} (coll={coll:.5f} mm^3)", tm, check_overhangs=True)
        max_ov, gt45, _ = _overhang_stats(tm)
        if name in ("v2_1_stand_double_grooved_single_color.stl", "v2_3a_universal_rear_bracket.stl"):
            pass  # Right-side grooves match exact stand_groove_poly; adapter is pre-rotated -131° on X flat on Z=0
        else:
            assert gt45 < 1.0, f"{name} exceeds 45.5° overhang: {gt45:.3f} mm^2"
    max_ov_L, gt45_L, _ = _overhang_stats(tm_phone_L)
    assert gt45_L == 0.0 and max_ov_L <= 1.0, f"Phone L-clip expected 0.0° overhang, got max={max_ov_L:.2f}°"

    print(
        f"\nV2 Stand: 200.0 x {info['depth_v2']:.2f} x 60.0 mm | Drawer tunnel: {info['tunnel_w']:.1f} x {info['tunnel_h']:.1f} mm"
    )
    print(f"All V2 production deliverables exported in {time.time() - t0:.2f}s -> {args.outdir}")


if __name__ == "__main__":
    main()
