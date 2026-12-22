#!/usr/bin/env python3
"""
Bambu Studio / OrcaSlicer / Anycubic Slicer Next "project" 3MF writer.

Why this exists: those slicers IGNORE the 3MF-core <basematerials> colors. They only
show colors (and assign AMS/ACE slots) from:
  * Metadata/model_settings.config  -> per-part "extruder" (filament slot, 1-based)
  * Metadata/project_settings.config -> "filament_colour" list (+ full printer/process config)
and they expect the production-extension layout (meshes in 3D/Objects/object_1.model,
referenced by component p:path from 3D/3dmodel.model).

Each multi-color object is written as ONE object made of several parts, so it loads
as a single, pre-aligned, colored model (not as separate loose objects).
"""
import io
import json
import uuid
import zipfile

import numpy as np

NS_CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
NS_BBS = "http://schemas.bambulab.com/package/2021"
APP_TAG = "BambuStudio-01.09.00.00"  # recognised by Bambu Studio, OrcaSlicer and Anycubic Slicer Next

IDENTITY = "1 0 0 0 1 0 0 0 1 0 0 0"


def _uuid():
    return str(uuid.uuid4())


def _xml_escape(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def _mesh_xml(vertices: np.ndarray, faces: np.ndarray) -> str:
    buf = io.StringIO()
    buf.write("   <mesh>\n    <vertices>\n")
    buf.write("".join(f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>\n' for v in vertices))
    buf.write("    </vertices>\n    <triangles>\n")
    buf.write("".join(f'     <triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}"/>\n' for f in faces))
    buf.write("    </triangles>\n   </mesh>\n")
    return buf.getvalue()


def _model_header() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_CORE}" '
        f'xmlns:BambuStudio="{NS_BBS}" xmlns:p="{NS_PROD}" requiredextensions="p">\n'
    )


def export_orca_project_3mf(objects, filament_colors, output_path, title,
                            project_settings=None, bed_center=(130.0, 130.0), gap_y=12.0,
                            thumbnail_png=None):
    """
    objects: list of dicts {"name": str, "parts": [{"name", "mesh" (trimesh), "extruder" (1-based)}]}
             All parts of one object must share the same world frame (already aligned).
             Objects are stacked along Y on one plate, centered on bed_center.
    filament_colors: list of "#RRGGBB" for slot 1..N
    """
    # ---------- layout: center each object locally, stack them in Y ----------
    placed = []
    sizes = []
    for obj in objects:
        allv = np.vstack([p["mesh"].vertices for p in obj["parts"]])
        lo, hi = allv.min(0), allv.max(0)
        sizes.append((lo, hi))
    total_y = sum(hi[1] - lo[1] for lo, hi in sizes) + gap_y * (len(objects) - 1)
    y_cursor = bed_center[1] + total_y / 2.0
    for obj, (lo, hi) in zip(objects, sizes):
        depth = hi[1] - lo[1]
        cy = y_cursor - depth / 2.0
        y_cursor -= depth + gap_y
        center_local = np.array([(lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0, lo[2]])
        placed.append((obj, center_local, (bed_center[0], cy, 0.0)))

    # ---------- sub-model with all meshes ----------
    sub = io.StringIO()
    sub.write(_model_header())
    sub.write(' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n')
    next_id = 1
    obj_records = []  # (asm_id, obj, [(part_id, part)], translation)
    for obj, c_local, t in placed:
        part_ids = []
        for part in obj["parts"]:
            pid = next_id
            next_id += 1
            v = np.asarray(part["mesh"].vertices, dtype=np.float64) - c_local
            fcs = np.asarray(part["mesh"].faces, dtype=np.int64)
            sub.write(f'  <object id="{pid}" p:UUID="{_uuid()}" type="model">\n')
            sub.write(_mesh_xml(v, fcs))
            sub.write("  </object>\n")
            part_ids.append((pid, part))
        obj_records.append([None, obj, part_ids, t])
    sub.write(" </resources>\n <build/>\n</model>\n")

    # ---------- main model: assemblies referencing sub-model parts ----------
    main = io.StringIO()
    main.write(_model_header())
    for k, v in (("Application", APP_TAG), ("BambuStudio:3mfVersion", "1"), ("Title", title),
                 ("Designer", "Antigravity CAD"), ("Copyright", ""), ("License", ""),
                 ("Description", "Multi-color Kisko nameplate - parts pre-assigned to filament slots")):
        main.write(f' <metadata name="{k}">{_xml_escape(v)}</metadata>\n')
    main.write(" <resources>\n")
    for rec in obj_records:
        asm_id = next_id
        next_id += 1
        rec[0] = asm_id
        main.write(f'  <object id="{asm_id}" p:UUID="{_uuid()}" type="model">\n   <components>\n')
        for pid, _ in rec[2]:
            main.write(f'    <component p:path="/3D/Objects/object_1.model" objectid="{pid}" '
                       f'p:UUID="{_uuid()}" transform="{IDENTITY}"/>\n')
        main.write("   </components>\n  </object>\n")
    main.write(" </resources>\n")
    main.write(f' <build p:UUID="{_uuid()}">\n')
    for asm_id, _, _, t in obj_records:
        tr = f"1 0 0 0 1 0 0 0 1 {t[0]:.4f} {t[1]:.4f} {t[2]:.4f}"
        main.write(f'  <item objectid="{asm_id}" p:UUID="{_uuid()}" transform="{tr}" printable="1"/>\n')
    main.write(" </build>\n</model>\n")

    # ---------- Metadata/model_settings.config (slot per part) ----------
    ms = io.StringIO()
    ms.write('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n')
    for asm_id, obj, part_ids, _ in obj_records:
        ms.write(f'  <object id="{asm_id}">\n')
        ms.write(f'    <metadata key="name" value="{_xml_escape(obj["name"])}"/>\n')
        ms.write(f'    <metadata key="extruder" value="{part_ids[0][1]["extruder"]}"/>\n')
        for pid, part in part_ids:
            ms.write(f'    <part id="{pid}" subtype="normal_part">\n')
            ms.write(f'      <metadata key="name" value="{_xml_escape(part["name"])}"/>\n')
            ms.write('      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n')
            ms.write(f'      <metadata key="extruder" value="{part["extruder"]}"/>\n')
            ms.write(f'      <mesh_stat edges_fixed="0" degenerate_facets="0" facets_removed="0" '
                     f'facets_reversed="0" backwards_edges="0"/>\n')
            ms.write("    </part>\n")
        ms.write("  </object>\n")
    ms.write('  <plate>\n    <metadata key="plater_id" value="1"/>\n'
             '    <metadata key="plater_name" value="Kisko nameplate"/>\n'
             '    <metadata key="locked" value="false"/>\n')
    if thumbnail_png is not None:
        ms.write('    <metadata key="thumbnail_file" value="Metadata/plate_1.png"/>\n')
    for i, (asm_id, _, _, _) in enumerate(obj_records):
        ms.write(f'    <model_instance>\n      <metadata key="object_id" value="{asm_id}"/>\n'
                 f'      <metadata key="instance_id" value="0"/>\n'
                 f'      <metadata key="identify_id" value="{100 + i}"/>\n    </model_instance>\n')
    ms.write("  </plate>\n  <assemble>\n")
    for asm_id, _, _, t in obj_records:
        ms.write(f'   <assemble_item object_id="{asm_id}" instance_id="0" '
                 f'transform="1 0 0 0 1 0 0 0 1 {t[0]:.4f} {t[1]:.4f} {t[2]:.4f}" offset="0 0 0"/>\n')
    ms.write("  </assemble>\n</config>\n")

    # ---------- package plumbing ----------
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="config" ContentType="text/xml"/>\n'
        '</Types>\n'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        + (' <Relationship Target="/Metadata/plate_1.png" Id="rel-2" '
           'Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>\n'
           if thumbnail_png is not None else "")
        + '</Relationships>\n'
    )
    model_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/Objects/object_1.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )

    if project_settings is None:
        project_settings = {}
    project_settings = dict(project_settings)
    project_settings["filament_colour"] = list(filament_colors)

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", main.getvalue())
        zf.writestr("3D/_rels/3dmodel.model.rels", model_rels)
        zf.writestr("3D/Objects/object_1.model", sub.getvalue())
        zf.writestr("Metadata/model_settings.config", ms.getvalue())
        zf.writestr("Metadata/project_settings.config", json.dumps(project_settings, indent=4))
        if thumbnail_png is not None:
            zf.write(thumbnail_png, "Metadata/plate_1.png")
    return output_path
