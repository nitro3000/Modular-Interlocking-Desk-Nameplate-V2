#!/usr/bin/env python3
"""
Blank Face-Down Snap-On Subtitle Bar Template Generator (80 mm / 100 mm / 115 mm)
Designed for zero-CAD customization inside Anycubic Slicer Next (or OrcaSlicer / Bambu Studio)
using the built-in Text Shape tool in Modifier mode for crisp 4-layer flush 2-color text.

Verified Fit Tolerance: Standard (delta = 0.00 mm)
Print Orientation     : FACE-DOWN on Z=0 PEI plate with upward-pointing snap railings
                        (Z = 0.00..3.37 mm, max overhang <= 34.2°, zero supports!)
Solid Plate Thickness : 1.24 mm (w = 0.38..1.62 mm -> 0.80 mm flush text + 0.44 mm solid backing)
Pre-Loaded ACE Slots  : Slot 1 Sky Blue (#3898EC, assigned to bar) + Slot 2 Pure White (#F7F7F7, ready for Text)
"""

import argparse
import os
import time

import manifold3d as m3d

import generate_modular_nameplate as mod
import generate_nameplate as base_cad
from kobra_x_profiles import project_settings as kobra_x_project_settings
from orca_3mf import export_orca_project_3mf

TEMPLATE_WIDTHS_MM = (80.0, 100.0, 115.0)
CORNER_RADIUS_MM = 1.6
SNAP_DELTA_MM = 0.00  # Confirmed optimal fit from physical snap-test coupon!


def build_blank_subtitle_bar(width_mm: float, info: dict, delta: float = SNAP_DELTA_MM):
    u0 = -0.5 * width_mm
    u1 = +0.5 * width_mm
    strip_h = mod.SUBTITLE_STRIP_H_MM  # 9.00 mm (2 tracks)
    v0 = info["v_grid_base"] + 2.0 * mod.GROOVE_PITCH_MM

    cs_bar = mod.rounded_rect_cs(u0, v0, width_mm, strip_h, r=CORNER_RADIUS_MM)
    sub_grooves = info["groove_vcs"][2:4]
    snap_wins = [(u0 + 4.0, u0 + 18.0), (u1 - 18.0, u1 - 4.0)]

    m_ribs, snap_clips = mod.add_back_snap_ribs(
        cs_bar,
        sub_grooves,
        delta=delta,
        snap_x_windows=snap_wins,
        min_snap_len=4.0,
    )
    assert snap_clips == 4, f"Expected 4 snap clips on {width_mm:.0f} mm bar, got {snap_clips}"

    solid_thick = mod.W_FRONT_FLUSH - mod.W_BODY_START  # 1.24 mm (0.44 backing + 0.80 flush text depth)
    m_bar = cs_bar.extrude(solid_thick).translate([0.0, 0.0, mod.W_BODY_START])

    m_face = m_ribs + m_bar
    m_print = mod.face_to_facedown_bed(m_face, 0.0, v0 + 0.5 * strip_h, mod.W_FRONT_FLUSH)
    return m_face, m_print, snap_clips


def main():
    parser = argparse.ArgumentParser(description="Generate Blank Face-Down 2-Color Subtitle Bar Templates")
    parser.add_argument(
        "--outdir",
        default="/home/antigravity/modular_nameplate/subtitle_templates",
        help="Output directory for STL and 3MF templates",
    )
    parser.add_argument(
        "--snap-delta",
        type=float,
        default=SNAP_DELTA_MM,
        help="Snap bulb interference offset in mm (default: 0.00 verified Standard)",
    )
    args = parser.parse_args()

    t0 = time.time()
    os.makedirs(args.outdir, exist_ok=True)

    print("Building grooved stand reference for collision checks...")
    stand_m, _, _, mat_face, info = mod.build_grooved_stand_and_drawer()
    cols = ["#3898EC", "#F7F7F7"]

    for w_mm in TEMPLATE_WIDTHS_MM:
        w_tag = int(round(w_mm))
        m_face, m_print, snap_clips = build_blank_subtitle_bar(w_mm, info, delta=args.snap_delta)

        # Verify zero seated collision against the 49° grooved stand
        coll_vol = (stand_m ^ m_face.transform(mat_face)).volume()
        assert coll_vol < 0.05, f"Stand collision on {w_tag} mm bar: {coll_vol:.5f} mm^3"

        tm_bar = base_cad.manifold_to_trimesh(m_print)
        assert tm_bar.is_watertight and tm_bar.is_volume, f"{w_tag} mm bar is not watertight/valid volume!"

        bmin, bmax = tm_bar.bounds
        assert abs(bmin[2]) < 1e-4 and abs(bmax[2] - 3.37) < 0.02, f"Unexpected Z bounds on {w_tag} mm bar: {bmin[2]:.3f}..{bmax[2]:.3f}"

        stl_path = os.path.join(args.outdir, f"blank_subtitle_bar_{w_tag}mm_facedown.stl")
        mf_path = os.path.join(args.outdir, f"blank_subtitle_bar_{w_tag}mm_facedown.3mf")
        tm_bar.export(stl_path)

        export_orca_project_3mf(
            [
                {
                    "name": f"Blank_Subtitle_Bar_{w_tag}mm_FaceDown_RailsUp",
                    "parts": [
                        {
                            "name": f"Slot1_Blue_Blank_Bar_{w_tag}mm_SnapRailsUp",
                            "mesh": tm_bar,
                            "extruder": 1,
                        }
                    ],
                }
            ],
            cols,
            mf_path,
            title=f"Blank Snap-On Subtitle Bar ({w_tag} x 9 mm, Face-Down Flush 2-Color Ready)",
            project_settings=kobra_x_project_settings(cols),
        )

        base_cad.audit_mesh(f"blank_subtitle_bar_{w_tag}mm_facedown.stl (snaps={snap_clips}, coll={coll_vol:.5f} mm^3)", tm_bar, check_overhangs=True)

    print(f"\nGenerated {len(TEMPLATE_WIDTHS_MM)} blank subtitle bar templates in {time.time() - t0:.2f}s -> {args.outdir}")


if __name__ == "__main__":
    main()
