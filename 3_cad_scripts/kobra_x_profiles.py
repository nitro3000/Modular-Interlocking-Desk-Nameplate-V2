#!/usr/bin/env python3
"""
Flatten OrcaSlicer's official Anycubic Kobra X profiles (inherits-chains) into
self-contained JSON presets usable by the OrcaSlicer CLI and embeddable as a
Bambu/Orca-style Metadata/project_settings.config inside a 3MF.

Profiles source: OrcaSlicer v2.5.4 resources/profiles/Anycubic (sparse clone in
~/tools/orca-src).
"""
import json
import os

PROFILE_ROOT = os.path.expanduser("~/tools/orca-src/resources/profiles/Anycubic")

MACHINE = "Anycubic Kobra X 0.4 nozzle"
PROCESS = "0.20mm Standard @Anycubic Kobra X"
FILAMENT = "Anycubic PLA @Anycubic Kobra X 0.4 nozzle"


def _index():
    idx = {}
    for kind in ("machine", "process", "filament"):
        d = os.path.join(PROFILE_ROOT, kind)
        for fn in os.listdir(d):
            if fn.endswith(".json"):
                with open(os.path.join(d, fn), encoding="utf-8") as f:
                    data = json.load(f)
                idx[(kind, data.get("name", fn[:-5]))] = data
    return idx


_IDX = None


def flatten(kind: str, name: str) -> dict:
    global _IDX
    if _IDX is None:
        _IDX = _index()
    data = _IDX[(kind, name)]
    parent = data.get("inherits")
    out = flatten(kind, parent) if parent else {}
    out.update({k: v for k, v in data.items() if k != "inherits"})
    return out


def presets():
    local_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kobra_x_presets")
    m_path = os.path.join(local_dir, "kobra_x_machine.json")
    p_path = os.path.join(local_dir, "kobra_x_process.json")
    f_path = os.path.join(local_dir, "kobra_x_filament.json")
    if all(os.path.exists(x) for x in (m_path, p_path, f_path)):
        with open(m_path, encoding="utf-8") as fh:
            m = json.load(fh)
        with open(p_path, encoding="utf-8") as fh:
            p = json.load(fh)
        with open(f_path, encoding="utf-8") as fh:
            f = json.load(fh)
        return m, p, f

    m = flatten("machine", MACHINE)
    p = flatten("process", PROCESS)
    f = flatten("filament", FILAMENT)
    for d in (m, p, f):
        d.pop("instantiation", None)
    return m, p, f


def write_cli_presets(outdir: str):
    """Write flattened machine/process/filament JSONs for `orca-slicer --load-settings`."""
    os.makedirs(outdir, exist_ok=True)
    m, p, f = presets()
    paths = {}
    for tag, d in (("machine", m), ("process", p), ("filament", f)):
        d = dict(d)
        d["from"] = "system" if tag != "filament" else "system"
        path = os.path.join(outdir, f"kobra_x_{tag}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=2)
        paths[tag] = path
    return paths


def project_settings(colors, names=None, flush_volume=280.0) -> dict:
    """Full project config (machine + process + N filaments) in Orca/Bambu 3MF format."""
    m, p, f = presets()
    n = len(colors)
    cfg = {}
    cfg.update(m)
    cfg.update(p)
    # Filament keys are per-filament vectors: replicate the single PLA preset N times.
    for k, v in f.items():
        if k in ("name", "type", "from", "setting_id", "filament_id", "version", "compatible_printers",
                 "compatible_printers_condition", "compatible_prints", "compatible_prints_condition"):
            continue
        if isinstance(v, list):
            cfg[k] = [v[0] if v else ""] * n
        else:
            cfg[k] = v
    cfg["filament_colour"] = list(colors)
    cfg["filament_type"] = ["PLA"] * n
    cfg["filament_settings_id"] = [FILAMENT] * n
    cfg["filament_ids"] = [f.get("filament_id", "GFL99")] * n
    cfg["print_settings_id"] = PROCESS
    cfg["printer_settings_id"] = MACHINE
    cfg["default_print_profile"] = PROCESS
    cfg["extruder_colour"] = [colors[0]]
    # Purge/flush matrix (mm^3): white after dark colors needs the most.
    mat = []
    for i in range(n):
        for j in range(n):
            if i == j:
                mat.append("0")
            else:
                vol = flush_volume
                if colors[j].upper() in ("#F7F7F7", "#FFFFFF"):
                    vol = flush_volume * 1.6
                elif colors[i].upper() in ("#F7F7F7", "#FFFFFF"):
                    vol = flush_volume * 0.6
                mat.append(f"{vol:.0f}")
    cfg["flush_volumes_matrix"] = mat
    cfg["flush_volumes_vector"] = ["140"] * (2 * n)
    cfg["flush_multiplier"] = "1"
    # Bambu filament-cutter retract (unused on Kobra X) - stock profile value 0 fails Orca's 3MF range check.
    cfg["retraction_distances_when_cut"] = ["18"]
    cfg["name"] = "project_settings"
    cfg["from"] = "project"
    cfg["version"] = m.get("version", "2.5.4.0")
    return cfg


if __name__ == "__main__":
    print(write_cli_presets(os.path.expanduser("~/tools/kobra_x_presets")))
    m, p, f = presets()
    print(m.get("printable_area"), m.get("printable_height"), m.get("nozzle_diameter"))
