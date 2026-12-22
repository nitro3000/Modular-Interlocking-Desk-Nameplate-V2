# Blank Snap-On Subtitle Bar Templates — Face-Down Flush 2-Color Text Guide

These blank **2-track (`9.00 mm` tall)** snap-on subtitle bars let anyone customize any job title or subtitle **in 30 seconds directly inside Anycubic Slicer Next** (or OrcaSlicer / Bambu Studio) — **zero CAD or Python required**.

Every template uses the print-tested **`Standard (0.00 mm)`** horizontal snap-fit tolerance (`4` localized twin-prong snap clips + smooth alignment guide ribs) and is already pre-oriented **face-down on `Z = 0` with the snap railings pointing UPWARD** (`Z = 0.00–3.37 mm`, `max overhang = 34.2°`, zero supports).

---

## 1. Pick the Right Bar Width

| Template File | Dimensions (`W × H × T`) | Best For |
| :--- | :---: | :--- |
| `blank_subtitle_bar_80mm_facedown.3mf` *(+ `.stl`)* | `80 × 9.0 × 3.37 mm` | Short titles (up to ~16 chars, e.g. `QA MANAGER`, `R&D LEAD`) |
| `blank_subtitle_bar_100mm_facedown.3mf` *(+ `.stl`)* | `100 × 9.0 × 3.37 mm` | Medium titles (~17–25 chars, e.g. `OPERATIONS SUPERVISOR`) — **default** |
| `blank_subtitle_bar_115mm_facedown.3mf` *(+ `.stl`)* | `115 × 9.0 × 3.37 mm` | Long titles (up to ~32 chars, e.g. `PRODUCT DEVELOPMENT MANAGER`) |

> **Why `.3mf` is recommended:** Opening the `.3mf` automatically loads **Anycubic Kobra X `0.4 mm`** settings plus **Slot 1 Sky Blue (`#3898EC`)** assigned to the bar and **Slot 2 Pure White (`#F7F7F7`)** pre-loaded and ready to assign to your text in one click.

---

## 2. Step-by-Step: Adding Face-Down Flush 2-Color Text

Printing **face-down** presses the white letters flat against the PEI build plate so the finished title is completely flush and glass-smooth (or PEI-textured), with **zero embossing** and only **~4–5 filament swaps**.

### Step 1 — Open the `.3mf` Template *(Do Not Flip It!)*
1. Open your chosen `blank_subtitle_bar_*_facedown.3mf` in **Anycubic Slicer Next** (OrcaSlicer / Bambu Studio work identically).
2. Confirm the flat smooth face is resting **down on the build plate (`Z = 0`)** and the horizontal snap-railings are pointing **upward**.
3. Do **not** rotate or flip the part.

### Step 2 — Orbit the Camera Underneath the Build Plate
1. Click the bar once to select it.
2. **Right-click and drag upward** until you are looking straight **up from underneath the build plate** at the flat bottom face of the bar.
   *(Adding text on the underside ensures it prints properly mirrored against the bed so it reads left-to-right when you peel it off and snap it onto the stand!)*

### Step 3 — Open the Text Shape Tool (`T`)
1. Click the **Text Shape (`T`)** icon in the top toolbar (or right-click the bar → **Add Modifier → Text** / **Add Part → Text**).
2. Click anywhere on the flat underside of the bar you are viewing from below.

### Step 4 — Enter the Exact Flush Inlay Settings
Use these values in the **Text Shape** popup panel:

| Setting | Value | Why |
| :--- | :--- | :--- |
| **Input text** | Your title in **ALL CAPS** | Crisp legibility at small size |
| **Font** | Bold sans-serif (`Arial Bold`, `Liberation Sans Bold`, or `Roboto Bold`) | Keeps thin strokes solid for a `0.4 mm` nozzle |
| **Size** | **`5.0–5.5 mm`** | Balanced inside the `9.0 mm` bar height |
| **Thickness** | **`0.10 mm`** | In `Modifier` mode, anything past `Z = 0` is clipped flat against the plate |
| **Embedded depth** | **`0.80 mm`** | Exact **4 layers @ `0.20 mm`** (leaves **`0.44 mm`** solid Blue backing behind the letters!) |
| **Operation** | **`Modifier`** *(important!)* | Replaces Blue with White flush inside the bar — zero overlapping meshes or raised bumps |

3. Drag the yellow center handle on the text to center it left-to-right and top-to-bottom on the underside of the bar.
4. **Orientation sanity check:** While looking **up from underneath the build plate**, the text **should read normally left-to-right**. When you flip the finished print over to snap onto the stand, it will read left-to-right on the front!

### Step 5 — Assign Slot 2 (White) to the Text
1. In the left **Process** sidebar, switch the toggle from **Global** to **Objects**.
2. Expand `Blank_Subtitle_Bar_*_FaceDown_RailsUp`.
3. Click **`text_shape`** → right-click → **Change Filament** → choose **Slot 2 (White `#F7F7F7`)**.
   *(The bar body remains on **Slot 1 Blue `#3898EC`**.)*

### Step 6 — Recommended Kobra X Slicer Settings
| Setting | Recommended Value |
| :--- | :--- |
| **Layer Height** | **`0.20 mm`** (`0.80 mm` text depth = exact 4 equal layers) |
| **Wall Generator** | **Arachne** (sharp letter corners & small strokes) |
| **Supports / Brim** | **OFF / None** (`max overhang = 34.2°`) |
| **Elephant's Foot Compensation** | **`0.12 mm`** (keeps snap-rail tips & letter edges crisp) |
| **First Layer Filament Sequence** *(Plate Settings gear icon)* | Print **Slot 2 (White) FIRST**, then **Slot 1 (Blue)** |
| **Flushing Volumes** (`Blue → White`) | **`420–450 mm³`** (keeps white text bright with zero blue tint) |

### Step 7 — Slice & Verify with the Layer Slider
1. Click **Slice Plate**.
2. Drag the right-side **layer slider** to check:
   - **Layers 1–4 (`Z = 0.00–0.80 mm`)**: Crisp **White** letters flush inside the **Blue** border on a dead-flat bottom layer.
   - **Layers 5–6 (`Z = 0.80–1.24 mm`)**: Solid **Blue** backing covering the back of all letters.
   - **Layers 7–17 (`Z = 1.24–3.37 mm`)**: Solid **Blue** upward-pointing horizontal snap railings.
3. Expected print: **~9–11 minutes**, **`~4–5` filament swaps**, zero warnings.

---

## 3. Quick Troubleshooting

| Issue | Fix |
| :--- | :--- |
| **Letters printed backwards / mirrored** | You placed the text while looking from **above** instead of **underneath** the bed. Undo, orbit underneath the build plate, and re-add the text on the bottom face. |
| **Bar lifted off the bed or letters stuck out raised** | Set **Operation** to **`Modifier`** (not `Join`). |
| **Thin strokes missing in preview (like `E`, `M`, `R`)** | Switch to a **Bold** font, bump **Size** to `5.2–5.5 mm`, and verify **Wall Generator** is set to **Arachne**. |
| **White text looks slightly blue/tinted** | Raise `Blue → White` flushing volume to **`450–500 mm³`** and print **White first** on Layer 1. |
| **Want single-color raised text instead?** | Set **Operation** to `Join` on top — or open the `.stl` and extrude raised text manually. |
