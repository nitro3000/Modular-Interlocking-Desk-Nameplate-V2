#!/usr/bin/env python3
"""
Generate full A-Z and 0-9 snap-on characters in exact 3/5 proportion (3 grooves = 13.50 mm cap height)
using verified Standard (0.00 mm) snap tolerance.

Outputs:
  - /home/antigravity/modular_nameplate/alphabet_3groove_A_to_Z_0_to_9/char_*.stl (36 files)
  - /home/antigravity/modular_nameplate/alphabet_3groove_A_to_Z_0_to_9_plate.3mf
"""
import argparse
import os
import time

import numpy as np

import generate_modular_nameplate as mod
import generate_nameplate as base_cad
from kobra_x_profiles import project_settings as kobra_x_project_settings
from orca_3mf import export_orca_project_3mf

CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
NUM_GROOVES = 3
SCALE = NUM_GROOVES / 5.0  # 0.60 exact proportional scale from 5-groove letters

CAP_H_MM = NUM_GROOVES * mod.GROOVE_PITCH_MM        # 13.50 mm (was 22.50 mm)
FRONT_H_MM = round(mod.LETTER_FRONT_H_MM * SCALE, 2)  # 1.23 mm (was 2.05 mm)
CHAMFER_MM = round(mod.LETTER_CHAMFER_MM * SCALE, 2)  # 0.29 mm (was 0.48 mm)
BOLD_OFF_MM = round(mod.LETTER_BOLD_OFFSET_MM * SCALE, 3)  # 0.144 mm (was 0.24 mm)
SNAP_DELTA_MM = 0.00  # Verified Standard fit


def _overhang_stats(tm):
    normals = tm.face_normals
    areas = tm.area_faces
    cents = tm.triangles_center
    air = (cents[:, 2] > 0.15) & (normals[:, 2] < -1e-4)
    if not np.any(air):
        return 0.0, 0.0
    ang = np.rad2deg(np.arcsin(np.clip(-normals[air, 2], 0.0, 1.0)))
    return float(ang.max()), float(areas[air][ang > 45.5].sum())


def build_3groove_char(ch, extractor, local_grooves, delta=SNAP_DELTA_MM):
    cs, _ = extractor.char_cross_section(ch, bold_offset_mm=BOLD_OFF_MM)
    b = cs.bounds()
    front_m = base_cad.extrude_chamfered(
        cs, FRONT_H_MM, CHAMFER_MM, embed_mm=0.0
    ).translate([0.0, 0.0, mod.W_BODY_START])
    ribs_m, snap_count = mod.add_back_snap_ribs(
        cs, local_grooves, delta=delta, min_snap_len=1.0
    )
    full_local = front_m + ribs_m
    cx = 0.5 * (b[0] + b[2])
    cy = 0.5 * (b[1] + b[3])
    print_m = full_local.translate([-cx, -cy, -mod.W_BED])
    tm = base_cad.manifold_to_trimesh(print_m)
    assert tm.is_watertight and tm.is_volume, f"char_{ch} is not watertight!"
    return tm, snap_count


def main():
    parser = argparse.ArgumentParser(description="Generate 3-groove A-Z & 0-9 snap-on characters")
    parser.add_argument("--outdir", default="/home/antigravity/modular_nameplate/alphabet_3groove_A_to_Z_0_to_9")
    parser.add_argument("--plate", default="/home/antigravity/modular_nameplate/alphabet_3groove_A_to_Z_0_to_9_plate.3mf")
    parser.add_argument("--snap-delta", type=float, default=SNAP_DELTA_MM)
    args = parser.parse_args()

    t0 = time.time()
    os.makedirs(args.outdir, exist_ok=True)
    extractor = mod.GlyphExtractor(base_cad.FONT_PATH, cap_height_mm=CAP_H_MM)
    local_grooves = [(k + 0.5) * mod.GROOVE_PITCH_MM for k in range(NUM_GROOVES)]

    items = []
    ws, hs, ts = [], [], []
    max_ovh_all = 0.0
    gt45_all = 0.0
    total_snaps = 0

    for ch in CHARS:
        tm, n_snaps = build_3groove_char(ch, extractor, local_grooves, delta=args.snap_delta)
        out_stl = os.path.join(args.outdir, f"char_{ch}.stl")
        tm.export(out_stl)
        e = tm.extents
        ws.append(e[0]); hs.append(e[1]); ts.append(e[2])
        ovh, gt45 = _overhang_stats(tm)
        max_ovh_all = max(max_ovh_all, ovh)
        gt45_all = max(gt45_all, gt45)
        total_snaps += n_snaps
        items.append((f"char_{ch}", tm, 1))

    # Pack all 36 chars neatly onto a single Kobra X 260x260 mm plate (6x6 grid)
    packed = mod.pack_meshes_on_grid(items, cols=6, gap_x=6.0, gap_y=6.0)
    export_orca_project_3mf(
        [{"name": "Alphabet_3Groove_A_to_Z_0_to_9", "parts": [{"name": nm, "mesh": m, "extruder": 1} for nm, m, _ in packed]}],
        ["#F7F7F7"],
        args.plate,
        title="3-Groove Snap-On Alphabet A-Z & 0-9 (13.50 mm, Standard 0.00 mm)",
        project_settings=kobra_x_project_settings(["#F7F7F7"]),
    )

    print(f"Generated {len(CHARS)} watertight 3-groove characters in {time.time() - t0:.2f}s")
    print(f"  Dir   : {args.outdir}")
    print(f"  Plate : {args.plate}")
    print(f"  Sizes : W={min(ws):.2f}-{max(ws):.2f} mm | H={min(hs):.2f}-{max(hs):.2f} mm | T={min(ts):.2f}-{max(ts):.2f} mm")
    print(f"  Snaps : total={total_snaps} across {len(CHARS)} chars | max_ovh={max_ovh_all:.1f}° | max_gt45={gt45_all:.2f} mm²")
    # Print a couple sample sizes
    for nm, tm, _ in items:
        if nm in ("char_A", "char_I", "char_M", "char_W", "char_0", "char_8"):
            e = tm.extents
            print(f"    {nm:6s}: {e[0]:5.2f} x {e[1]:5.2f} x {e[2]:5.2f} mm")


if __name__ == "__main__":
    main()
