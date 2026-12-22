# Modular Nameplate Stand — Horizontal Groove & Snap-Fit Interface Specification

> **Real-World Print-Tested Fit:** **`Standard (0.00 mm)` (`delta = 0.00 mm`)** is the confirmed optimal snap tolerance from physical testing of the calibration coupon (`Tight +0.03 mm` / `Standard 0.00 mm` / `Loose -0.04 mm`). Always use `delta = 0.00 mm` for new logos, letters, and accessories.

---

## 1. Stand Faceplate & Groove Grid Coordinate System

All coordinates below are in the **recessed front faceplate frame `(u, v, w)`** (millimeters):

- **Stand Outer Dimensions**: `200.00 mm` wide (`X`) × `69.00 mm` deep (`Y`) × `60.00 mm` high (`Z`).
- **Front Slant Angle**: `49.0°` from horizontal (so the faceplate normal points forward and upward).
- **Faceplate Axes**:
  - `u` — horizontal left-to-right (`u = 0.0` at stand center).
  - `v` — upward along the `49.0°` slanted surface.
  - `w` — outward perpendicular to the recessed faceplate (`w = 0.0` is the flat rib-crest surface; negative `w` goes **into** the stand; positive `w` projects **outward** toward the viewer).
- **Usable Horizontal Groove Span**: **`185.20 mm`** (`u ∈ [-92.60, +92.60]`, framed with `1.85 mm × 45°` bevels at both ends).
- **Groove Pitch & Track Count**: **`14` horizontal tracks** at an exact **`4.50 mm` pitch** (`14 × 4.50 = 63.00 mm` total grid height, centered on the faceplate):
  - Track index `k = 0` (bottom) through `k = 13` (top).
  - Track centerline: `vc(k) = v_grid_base + (k + 0.5) × 4.50`.
  - Front wall thickness behind recessed faceplate: `4.50 mm` (`2.65 mm` solid material remains behind the `-1.85 mm` groove floor).

---

## 2. Exact Cross-Section Profiles `(v, w)`

### A. Stand Groove Cavity (Subtracted from `w <= 0`)
Centered on each track `vc`:

| Point | `v - vc` (mm) | `w` (mm) | Feature |
| :---: | :---: | :---: | :--- |
| 1 | `-2.06` | `+0.50` | Clearance overshoot above faceplate |
| 2 | `-2.06` | `0.00` | Lower mouth opening |
| 3 | `-1.11` | `-0.95` | Lower throat lip (throat width = **`2.39 mm`**) |
| 4 | `-1.11` | `-1.08` | Lower snap shelf |
| 5 | `-1.33` | `-1.48` | **`0.22 mm` lower mechanical undercut** (locks against gravity; world normal faces UP = `0°` overhang!) |
| 6 | `-1.33` | `-1.85` | Lower groove floor corner |
| 7 | `+1.20` | `-1.85` | Upper groove floor corner (`2.53 mm` floor width) |
| 8 | `+1.28` | `-0.95` | Upper throat wall (`4.6°` draft → `44.4°` world overhang on `49°` stand, zero supports) |
| 9 | `+2.23` | `0.00` | Upper mouth opening (`4.29 mm` mouth width) |
| 10 | `+2.23` | `+0.50` | Clearance overshoot above faceplate |

---

### B. Mating Twin-Prong Snap-Fit Rib (**Confirmed Standard `delta = 0.00 mm`**)
Centered at **`uc = vc - 0.05`** (shifted `-0.05 mm` downward to center the bulb inside the `[-1.33, +1.22]` pocket with **`0.00000 mm³` seated collision**):

- **Pilot tip width**: `2.22 mm` (`±1.11 mm`) at `W_BED = -1.75 mm` (`0.10 mm` clear of groove floor).
- **Snap bulb width**: **`2.54 mm`** (`±1.27 mm`) at `w = -1.49 mm` → **`+0.15 mm` elastic click** past the `2.39 mm` throat.
- **Neck width**: `1.90 mm` (`±0.95 mm`) from `w = -1.02` to `-0.95`.
- **Center flex slot**: **`0.72 mm` wide** (`±0.36 mm`) from `w = -1.75` to `-1.02`, capped with a **`45°` gothic-arch pointed roof** at `(uc, -0.66)` (zero flat bridge!), leaving **two `0.91 mm` flexing prongs** (= exact 2 perimeter loops on a `0.4 mm` nozzle).
- **Seating flanks**: `45°` shoulders flaring from `(uc ± 0.95, -0.95)` to `(uc ± 2.33, +0.43)`, meeting the solid backing at **`W_BODY_START = +0.38 mm`**.

| Point | `v - uc` (mm) | `w` (mm) | Note |
| :---: | :---: | :---: | :--- |
| 1 | `-1.11` | `-1.75` | Lower prong tip |
| 2 | `-0.36` | `-1.75` | Flex slot bottom (left) |
| 3 | `-0.36` | `-1.02` | Flex slot wall (left) |
| 4 | `0.00` | `-0.66` | `45°` gothic-arch slot apex |
| 5 | `+0.36` | `-1.02` | Flex slot wall (right) |
| 6 | `+0.36` | `-1.75` | Flex slot bottom (right) |
| 7 | `+1.11` | `-1.75` | Upper prong tip |
| 8 | `+1.27` | `-1.49` | Upper snap bulb (`2.54 mm` total) |
| 9 | `+0.95` | `-1.02` | Upper neck (bottom) |
| 10 | `+0.95` | `-0.95` | Upper neck (top) |
| 11 | `+2.33` | `+0.43` | Upper `45°` seating shoulder |
| 12 | `-2.33` | `+0.43` | Lower `45°` seating shoulder |
| 13 | `-0.95` | `-0.95` | Lower neck (top) |
| 14 | `-0.95` | `-1.02` | Lower neck (bottom) |
| 15 | `-1.27` | `-1.49` | Lower snap bulb (`2.54 mm` total) |

---

### C. Mating Alignment Guide Rib (Zero-Interference Slide Rail)
Use everywhere outside localized snap windows (and along thin/partial edge tracks): centered at `uc = vc - 0.05`, solid `1.88 mm` wide (`±0.94 mm`) from `W_BED = -1.75` to `-0.95`, then `45°` shoulders flaring to `(uc ± 2.32, +0.43)`.

- **Points `(v - uc, w)`**: `(-0.94, -1.75)`, `(+0.94, -1.75)`, `(+0.94, -0.95)`, `(+2.32, +0.43)`, `(-2.32, +0.43)`, `(-0.94, -0.95)`.

---

## 3. Track-Count Sizing Guide (Any Future Logo or Element)

Choose badge height slightly under `N × 4.50 mm` (`0.4–0.9 mm` clearance for clean vertical stacking with adjacent rows):

| Tracks (`N`) | Band Height (`N × 4.50 mm`) | Recommended Element Height | Example |
| :---: | :---: | :---: | :--- |
| `1` | `4.50 mm` | `4.0–4.35 mm` | `.`, `-`, `'`, flush kerning spacers |
| `2` | `9.00 mm` | `8.4–9.0 mm` | Subtitle strip (`PRODUCT DEVELOPMENT MANAGER`) |
| `5` | `22.50 mm` | **`21.6–22.5 mm`** | Capital letters `A–Z`, Kisko Trademark (`21.6 mm`), Mr. Freeze (`22.0 mm`) |
| `9` | `40.50 mm` | **`39.6 mm`** | Surfing Alligator mascot (`39.6 mm`, leaves `1.3 mm` gap under Kisko!) |
| `12` | `54.00 mm` | `53.0–54.0 mm` | Full-height vertical emblem |
| `14` | `63.00 mm` | `62.0–63.0 mm` | Full faceplate height |

**Localized Snap-Window Rule (for Wide Badges > 25 mm):**
Do **not** make every full-width track a snap rib — pushing `8 × 60 mm` of snaps at once feels too stiff. Instead, use **4 to 6 localized `12–16 mm`-wide twin-prong snap windows** distributed symmetrically on **2–3 rows**, and keep all remaining track length as smooth `1.88 mm` alignment guide ribs. This gives a crisp, repeatable thumb-click and allows sliding sideways or prying off cleanly.

---

## 4. Two Support-Free Print Orientations

### Option 1: Face-Down Multi-Color Flush Inlay (Best for Logos & Badges — Railings UP)
- **Backing layer**: solid single-color plate from `w = +0.38` to `w = +0.82 mm` (`0.44 mm` thick).
- **Flush multi-color inlay**: **equal depth `0.80 mm`** (= **4 layers @ `0.20 mm`**) for **ALL** colors from `w = +0.82` to `w = +1.62 mm`. Non-embossed, zero stepping, glass-smooth / PEI-textured front face.
- **Bed transform (rigid `180°` Y-rotation, `det = +1` — ZERO mirroring!)**:
  ```
  X_bed = -(u - cx)
  Y_bed = +(v - cy)
  Z_bed = 1.62 - w
  ```
- **Total thickness**: `3.37 mm` (`Z_bed = 0.00` to `3.37 mm`).
- **Max overhang**: **`34.2°`** (`0.00 mm² > 45.5°`, zero supports, zero bridges).

### Option 2: Face-Up Single-Color (Best for Individual Letters & Solid Tiles — Railings DOWN)
- **Front relief**: starts at `W_BODY_START = +0.38 mm` (e.g., `+2.05 mm` raised with `0.48 mm × 45°` front chamfers).
- **Bed transform**: `X_bed = u - cx`, `Y_bed = v - cy`, `Z_bed = w + 1.75`.
- **Max overhang**: **`45.0°`** (`0.00 mm² > 45.5°`, zero supports).

---

## 5. Recommended Anycubic Kobra X Print Settings
- **Nozzle / Layer Height**: `0.4 mm` nozzle, **`0.20 mm`** layer height (gives exact 4 equal inlay layers in `0.80 mm`).
- **Wall Generator / Loops**: **Arachne**, `2–3` walls (the `0.91 mm` snap prongs print as exact twin perimeter loops).
- **Supports / Brim**: **OFF / None**.
- **Elephant's Foot Compensation**: `0.12 mm` (keeps rail tips and groove mouths crisp).
- **Multi-Color First Layer Sequence**: Put **White first** on layer 1 so edges stay sharp before darker colors fill around them.
- **3MF Format Note**: Export as Bambu/Orca/Anycubic Slicer Next **project `.3mf`** (`Metadata/model_settings.config` + `Metadata/project_settings.config` with per-part `extruder` and `filament_colour`), not bare 3MF core `<basematerials>`.

---

## 6. Copy-Paste Spec Block (For Future AI Prompts or CAD Designers)

```text
Design a snap-on modular badge/element for my 49° slanted desk nameplate stand (Anycubic Kobra X, 0.4 mm nozzle, 0.20 mm layers, PLA, ZERO supports).

STAND GROOVE GRID (faceplate frame u=horizontal, v=up-slant, w=outward; w=0 is rib-crest face, negative w goes into stand):
- Horizontal span: 185.2 mm (u in [-92.6, +92.6]).
- 14 horizontal grooves at exact 4.50 mm pitch (total grid height = 63.00 mm, track centers vc(k) = v_base + (k+0.5)*4.50 for k=0..13).
- Stand groove cavity (v - vc, w): (-2.06, 0.00), (-1.11, -0.95), (-1.11, -1.08), (-1.33, -1.48), (-1.33, -1.85), (+1.20, -1.85), (+1.28, -0.95), (+2.23, 0.00).
  -> Throat width = 2.39 mm at w=-0.95; locked pocket = 2.55 mm; 0.22 mm lower gravity-lock undercut; floor at w=-1.85.

CONFIRMED BEST MATING SNAP TOLERANCE: Standard (delta = 0.00 mm) — print-tested optimal fit.
- Center every rib at uc = vc - 0.05 mm (0.000 mm^3 seated collision).
- Twin-prong snap-fit rib (v - uc, w): (-1.11, -1.75), (-0.36, -1.75), (-0.36, -1.02), (0.00, -0.66), (+0.36, -1.02), (+0.36, -1.75), (+1.11, -1.75), (+1.27, -1.49), (+0.95, -1.02), (+0.95, -0.95), (+2.33, +0.43), (-2.33, +0.43), (-0.95, -0.95), (-0.95, -1.02), (-1.27, -1.49).
  -> Pilot tip 2.22 mm, bulb 2.54 mm (+0.15 mm click), neck 1.90 mm, center flex slot 0.72 mm w/ 45° gothic roof (two 0.91 mm 2-wall prongs).
- Alignment guide rib (v - uc, w) everywhere outside snap windows: (-0.94, -1.75), (+0.94, -1.75), (+0.94, -0.95), (+2.32, +0.43), (-2.32, +0.43), (-0.94, -0.95).
- On wide badges (>25 mm), place 4–6 localized 12–16 mm snap windows across 2–3 rows and make all remaining tracks alignment guide ribs.

SIZING & PRINT ORIENTATION:
- Height = N * 4.50 mm minus 0.4–0.9 mm vertical gap (e.g., 5 tracks = 22.0 mm, 9 tracks = 39.6 mm).
- For multi-color logos: print FACE-DOWN on Z=0 with snap railings pointing UPWARD (max overhang 34.2°), rigid 180° Y-rotation X_bed=-(u-cx), Y_bed=+(v-cy), Z_bed=1.62-w (NO mirroring!). Flush non-embossed inlay = equal 0.80 mm (4 layers @ 0.20 mm) for all colors (w=0.82..1.62) + 0.44 mm solid backing (w=0.38..0.82). Export as Bambu/Orca/Anycubic Slicer Next project .3mf (model_settings.config + project_settings.config).
```
