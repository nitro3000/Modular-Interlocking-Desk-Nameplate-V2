# Modular Interlocking Desktop Nameplate V2

![Modular Desk Nameplate V2 Preview](4_previews_and_docs/modular_nameplate_v2_preview.png)

> **Symmetric `49° / 49°` Double-Sided A-Frame Stand** with **14 identical `Standard (0.00 mm)` horizontal snap-grooves on BOTH front and back panels**, a **2× wider pyramidal sliding drawer**, **2-piece universal vertical dovetail rear modules** (single pen holders + wide highlighter/scissors cup), **USB-C cable catcher**, **business card / sticky-note cradle**, **L-shaped twin anti-tip phone & tablet clips (`0.0°` overhang)**, and **100% compatible snap-on logos, letters, subtitle bars, and status/flag gadgets**.
>
> Looking for the original single-sided **V1** models? They remain untouched in the separate V1 repository:
> https://github.com/nitro3000/Modular-Interlocking-3D-Printable-Desktop-Nameplate-Pen-Holder

---

## Repository Structure

- `1_v2_stand_drawer_and_rear_modules/` — All **V2** `.3mf` and `.stl` print files (dual-grooved stand, oversized 2× drawer, universal rear bracket, single `12.2 mm` ID pen holders 4-pack + single STL, `25.0 mm` ID wide cup, USB-C cable catcher, business card / sticky-note cradle, and **L-shaped twin anti-tip phone & tablet clips**).
- `2_compatible_snap_on_elements/` — All V1-compatible snap-on parts that clip identically onto **either** side of the V2 stand (`det = +1`, zero mirroring):
  - **Kisko Trademark** (`3a_kisko_trademark_2color_white_red.3mf`), **Surfing Alligator** (`3b_surfing_alligator_4color_kobra_x.3mf`), **Mr. Freeze** (`3c_mr_freeze_4color_kobra_x.3mf`) + `logo_parts/`
  - **`ANDREW F.`** individual snap-on letters plate & STLs (`4_letters_ANDREW_F/`) + full 39-character `alphabet_A_to_Z/` library
  - **Subtitle strip** (`4b_subtitle_strip_2color_kobra_x.3mf` / `.stl`) + blank customizable face-down templates (`subtitle_templates/`)
  - **8 Snap-on front/status gadgets** (`front_gadgets/`): Focus Mode / Do Not Disturb, Canada, Red Poppy (Remembrance Day), Ukraine, Jamaica, Brazil, Mexico, Belgium
  - **10-min Snap-Fit Test Coupon** (`5_snap_fit_test_coupon_plate.3mf`)
- `3_cad_scripts/` — Standalone Python CAD generator stack (`generate_modular_v2.py`, `generate_modular_nameplate.py`, `generate_mr_freeze.py`, `generate_subtitle_templates.py`, `generate_front_gadgets.py`, `generate_nameplate.py`, `kobra_x_profiles.py`, `orca_3mf.py`, `requirements.txt`, `kobra_x_presets/`, `assets/`).
- `4_previews_and_docs/` — High-resolution 3D CAD preview renders (`modular_nameplate_v2_preview.png`, `phone_holder_L_clips_preview.png`, `front_gadgets_preview.png`, `mr_freeze_element_preview.png`).
- `GROOVE_INTERFACE_SPEC.md` — Exact reusable horizontal groove & `Standard (0.00 mm)` snap-rib specification (plus copy-paste prompt block for creating new custom snap-on elements).

---

## Verified V2 Deliverables (`1_v2_stand_drawer_and_rear_modules/`)

Every `.3mf` is exported in native **Anycubic Slicer Next / OrcaSlicer** project format (`Anycubic Kobra X 0.4 nozzle`, `0.20 mm` layer height) and **verified headless in OrcaSlicer v2.5.4 with `rc = 0` and `0` warnings** (Supports OFF, Brim OFF).

| Component | Print File (`.3mf` / `.stl`) | Dimensions (`W × D × H`) | Volume | Layers | Print Time | Filament | Max Overhang / Warnings |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **V2.1 Double-Grooved Stand** *(+9 right-side grooves, detent dimples)* | [`.3mf`](1_v2_stand_drawer_and_rear_modules/v2_1_stand_double_grooved_single_color.3mf) · [`.stl`](1_v2_stand_drawer_and_rear_modules/v2_1_stand_double_grooved_single_color.stl) | `200.00 × 103.49 × 60.00 mm` | `177.49 cm³` | `300` | `4h 29m 09s` | `144.73 g` | Side grooves `57°` chamfer · **`0` warnings** |
| **V2.2 Oversized 2× Drawer** *(flat-bottom + detent latch bumps)* | [`.3mf`](1_v2_stand_drawer_and_rear_modules/v2_2_drawer_oversized_single_color.3mf) · [`.stl`](1_v2_stand_drawer_and_rear_modules/v2_2_drawer_oversized_single_color.stl) | `195.40 × 82.49 × 46.81 mm` | `64.11 cm³` | `234` | `2h 00m 56s` | `69.06 g` | `45.3°` (`0.00 mm² > 45.5°`) · **`0` warnings** |
| **V2.3A Pen Holders 4-Pack Plate** *(4 tubes + 4 brackets)* | [`.3mf`](1_v2_stand_drawer_and_rear_modules/v2_3a_snap_pen_holder_4pack_plate.3mf) | Tube: `17.20 × 21.75 × 56.50 mm` (`12.2 mm` ID) · Bracket: `18.50 × 42.63 × 28.52 mm` | `10.29 cm³` / `10.38 cm³` | `282` | `2h 18m 22s` | `52.25 g` | Tube `31.5°` · Bracket `0.01 mm² > 45.5°` · **`0` warnings** |
| **V2.3A Individual STLs** | [tube `.stl`](1_v2_stand_drawer_and_rear_modules/v2_3a_snap_pen_holder_single.stl) · [bracket `.stl`](1_v2_stand_drawer_and_rear_modules/v2_3a_universal_rear_bracket.stl) | Print as many single tubes or spare brackets as you want | `10.29 cm³` / `10.38 cm³` | — | — | — | Watertight · `minZ = 0.00 mm` |
| **V2.3B Wide Cup + Bracket** *(`25.0 mm` ID highlighter/scissors)* | [`.3mf`](1_v2_stand_drawer_and_rear_modules/v2_3b_snap_wide_cup_highlighter_scissors.3mf) · [`.stl`](1_v2_stand_drawer_and_rear_modules/v2_3b_snap_wide_cup_highlighter_scissors.stl) | `29.60 × 34.15 × 50.00 mm` (`25.0 mm` ID) + 1 bracket | `14.94 cm³` (+ bracket) | `250` | `50m 32s` | `17.65 g` | Cup `31.5°` (`0.00 mm² > 45.5°`) · **`0` warnings** |
| **V2.3C USB-C Cable Catcher** | [`.3mf`](1_v2_stand_drawer_and_rear_modules/v2_3c_snap_usb_cable_catcher.3mf) · [`.stl`](1_v2_stand_drawer_and_rear_modules/v2_3c_snap_usb_cable_catcher.stl) | `24.00 × 17.40 × 14.35 mm` (`4` snap clips) | `2.49 cm³` | `72` | `12m 34s` | `2.22 g` | `45.0°` (`0.00 mm² > 45.5°`) · **`0` warnings** |
| **V2.3D Business Card / Sticky-Note Cradle** | [`.3mf`](1_v2_stand_drawer_and_rear_modules/v2_3d_snap_business_card_pocket.3mf) · [`.stl`](1_v2_stand_drawer_and_rear_modules/v2_3d_snap_business_card_pocket.stl) | `92.00 × 26.40 × 18.13 mm` (`4` snap clips) | `9.16 cm³` | `91` | `27m 04s` | `8.63 g` | `0.58 mm² > 45.5°` corner · **`0` warnings** |
| **V2.3E L-Shaped Phone & Tablet Clips (Pair)** *(Option 3-L, V1 & V2)* | [pair `.3mf`](1_v2_stand_drawer_and_rear_modules/v2_3e_snap_phone_holder_L_clips_pair.3mf) · [single `.stl`](1_v2_stand_drawer_and_rear_modules/v2_3e_snap_phone_holder_L_clip_single.stl) | `56.81 × 39.54 × 18.00 mm` ea (`9` tracks, `16 mm` pocket, `8 mm` lip, `+24 mm` desk foot) | `12.88 cm³` ea | `90` | `40m 46s` | `13.19 g` | **`0.0°`** (`0.00 mm² > 45.5°`) · **`0` warnings** |

> **Total V2 Core Print (Stand + 2× Drawer + 4 Pen Holders + 1 Wide Cup + Cable Catcher + Card Cradle + Phone L-Clips Pair):** `~10h 57m` · `~307.0 g` PLA across 7 single-color, support-free plates.

---

## V2.3E — L-Shaped Anti-Tip Phone & Tablet Clips (Option 3-L)

![V2.3E L-Shaped Twin Anti-Tip Phone & Tablet Clips Preview](4_previews_and_docs/phone_holder_L_clips_preview.png)

- **True `"L"` anti-tip desk foot**: Rests flat on `Z = 0`, extending **`+24.0 mm` past the stand toe** so tapping a heavy phone or mini tablet won't flip the stand over.
- **Low-profile lip & case-friendly**: `16.0 mm` pocket depth + **`8.0 mm` low-profile chamfered front lip** (keeps the screen & home-swipe bar unobstructed) + `22.4 mm` axial USB-C clearance (`16.9 mm` vertical from shelf center to desk) in the wide-open gap between clips.
- **Portrait, Landscape, or Tablet**: Slide the two independent clips closer together for portrait charging, or wider apart for landscape viewing or a mini tablet.
- **Exact `0.0°` overhang & V1/V2 compatible**: Pure 2D cross-section extruded `18.0 mm` along `Z_print`, printing flat on its side with continuous perimeters wrapping around the L-bend and both full-width `Standard (0.00 mm)` snap prongs (`0.00000 mm³` collision on **both V2 and V1** stands).

---

## Print Orientation & Assembly Tips

- **Do NOT rotate or flip any `.3mf` file** — every part is pre-placed flat on `Z = 0` (`minZ = 0.00 mm`) with **Supports OFF** and **Brim OFF**:
  - **Stand (`v2_1`) & Drawer (`v2_2`)**: Upright / flat on base.
  - **Universal Rear Bracket (`v2_3a_universal_rear_bracket`)**: Pre-oriented on its rear snap-rib face with the male dovetail rail slanted cleanly upward.
  - **Pen Tube (`v2_3a_snap_pen_holder_single`) & Wide Cup (`v2_3b`)**: **Dead upright on `Z = 0`** with a `5.0 mm` solid floor, `0.22 mm` dovetail sliding clearance, and a `45°` pitched blind slot roof.
  - **Cable Catcher (`v2_3c`) & Card Cradle (`v2_3d`)**: Pre-oriented on their snap-rib face (`Z = 0`) with `45°`-ramped fingers / retaining lip pointing straight upward.
  - **Phone & Tablet L-Clips (`v2_3e`)**: Pre-oriented **flat on their side** (`Z = 0..18.0 mm`, **`0.0°` overhang**).
  - **Face-Down Flush-Inlay Badges & Gadgets (`2_compatible_snap_on_elements/`)**: Pre-oriented **face-down on `Z = 0`** with upward snap-railings (`0.80 mm` = 4 equal `0.20 mm` layers per color).
- **2-Piece Rear Pen/Cup Assembly**:
  1. Press-snap a **Universal Rear Bracket** horizontally into tracks `k = 1..8` on the back panel (`Standard 0.00 mm` click fit).
  2. Slide any **Single Pen Holder** or **Wide Highlighter/Scissors Cup** straight down onto the bracket's vertical dovetail rail until its flat bottom rests directly on the desk.

---

## Regenerating V2 from Source

```bash
pip install -r 3_cad_scripts/requirements.txt
python3 3_cad_scripts/generate_modular_v2.py --snap-delta 0.00
```

All exported meshes are automatically audited for manifold watertightness, `0.00000 mm³` collisions against the stand, and `<= 45.5°` overhang compliance (`0.0°` for `v2_3e`).
