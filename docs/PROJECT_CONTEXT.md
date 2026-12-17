# Project Context

## Overview

Clean parametric B-Rep CAD rebuild of a Toyota Starlet foglight frame from the cleaned 3D scan (`scans/cover_lampu_V3alt.stl`) for fused-filament (FDM) 3D printing.

## Tech Stack

- **CAD Engine:** `build123d` via `cad` CLI (`0.11.20`) with live viewer and B-Rep STEP/STL/3MF export.
- **Scan Analysis & Verification:** Python 3 with `numpy`, `scipy`, `trimesh`, and `PIL` for cross-section extraction and bidirectional scan-deviation checks.
- **Reference Scan:** `scans/cover_lampu_V3alt.stl` (400,975 triangles, ~1,308 × 152 × 172 mm, millimetres, +Z up, +Y rear).

## Architecture

- `scans/cover_lampu_V3alt.stl`: Immutable fit-datum scan mesh.
- `tools/extract_scan_datums.py`: Extracts symmetric bow curves, YZ cross-sections, XZ opening contours, and mounting locations into `data/scan_datums.json`.
- `src/lib/datums.py`: Fits C2-smooth even polynomials and `smoothstep` transitions from `data/scan_datums.json`.
- `src/lib/mounting.py`: Modular `@memo` builders for symmetric top tabs, lower lamp brackets with gusset blends, and asymmetric center upper/lower tabs with concave root flares and perimeter edge rounding.
- `src/lib/headlamp.py`: Sculpted headlamp inner shroud (`build_inner_pillar_shroud_half`), slim rounded wraparound outer vertical pillar (`build_outer_lamp_pillar_half`), and true curved headlamp opening + `X = ±624` outer end trim (`lamp_opening_cutter_right`).
- `src/frame_master.py`: Parametric `build123d` master model (`starlet_frame_master`, 8 `@memo` bodies), built as one continuous `-640..+640 mm` outer fascia fused with sculpted headlamp surrounds, mirrored grille/tabs/brackets, and asymmetric center tabs.
- `tools/check_deviation.py`: Evaluates bidirectional surface deviation of exported CAD geometry against `scans/cover_lampu_V3alt.stl`.

## Key Decisions

| Date | Decision | Reasoning |
| --- | --- | --- |
| 2026-12-01 | Restart with a clean parametric `build123d` B-Rep rebuild instead of patching dense scan meshes. | R01–R30 Blender mesh patching accumulated boundary seams, thin-wall traps, and asymmetry. |
| 2026-12-01 | Preserve `cover_lampu_V3alt.stl` coordinates, mm scale, and +Z up / +Y rear axes. | Keeps direct 1:1 geometric comparison with the car scan and prior fit datums. |
| 2026-12-01 | Build symmetric `+X` half and mirror across `Plane.YZ`; add asymmetric center tabs after mirroring. | Guarantees left-right symmetry for fascia, openings, divider, steps, and lamp brackets. |
| 2026-12-01 | Fit C2-smooth even polynomials + smoothstep transitions, loft with `ruled=False`, and apply rolled bezel/step/rib/root fillets. | Eliminates faceted loft seams and sharp CAD corners for molded-automotive surface quality. |
| 2026-12-01 | Carry forward approved design intent: 7.0 mm center divider, stepped M6 strip, 6.2 mm lower ribs on 83.65 mm pitch, Ø6.60 mm M6 bores, 6.0 mm upper grille setback, flat rear panels, and matched top-rail height. | Preserves all validated visual and functional requirements from earlier review. |
| 2026-12-02 | Use a 2-part G1-tangent XZ opening cutter (`lamp_opening_cutter_right`) and buried lower cheek plug (`build_inner_pillar_lower_plug_half`) in `src/lib/headlamp.py`. | Decouples upper-brow and lower-sill opening faces so both full-span rim fillets pass cleanly, while closing the hollow L-channel behind `Z = -67..-44` without disturbing upper cheek fillets. |
| 2026-12-03 | Replace hollow `3.5 mm` L-channel + lower plug with a solid over-extended 4-corner `build_inner_pillar_shroud_half` (`xl = 400..465 mm`) carved by `lamp_opening_cutter_right`. | Eliminates the open vertical cheek gap caused by the cutter slicing the L-channel wall, enables continuous `R = 3.2 mm` rim fillet propagation down the inner cheek, and gives stronger FDM print geometry. |

## Environment Notes

- `cad` CLI (`0.11.21`) is installed with an active local engine server.
- STL stores no unit metadata; all coordinates are treated as millimetres.
- System `python3` has `numpy`, `scipy`, `trimesh`, and `PIL`; `build123d` runs inside `cad run` worker processes.

## Current State

**Phase 2BF rear finish under review (hollow lamp rails and cheeks, swept `R = 3.8 mm` rear shelf fillets, flush M6 strips & L-gusset ribs)** (`src/frame_master.py::starlet_frame_master`, document `174d4054-1aec-5197-a7bc-ee00605aae7e`):
- **Validity & Bounds:** 1 valid closed B-Rep solid (`1,308 × 150.1 × 169.7 mm`, `1,795,246 mm³`, `1.921 kg` ASA; watertight raw check STL).
- **Front Surfaces, Upper Brow & OEM Rear Structure:**
  - Approved front surfaces unchanged: flush upper grille return roof (`upper_shelf` tucked inside `outer_fascia`) with verified `R = 2.5 mm` rolled brow fillet, G2-smooth `ruled=False` grille-cheek lofts with `R = 3.0 mm` continuous base lip, G1-tangent shroud-to-sill blend, and buried interior sill top.
  - `src/lib/rear.py`: `build_rear_shelf_blend_half` finishes the full rear grille top edge (`|X| = 0..354`) with a single-span `R = 3.8 mm` center fillet (`|X| <= 84.55`), one continuous swept `R = 3.8 mm` fillet wrapping around the `R = 4.2 mm` filleted M6-to-outer diagonal step (`|X| = 84.55..355`), and `R = 1.8 mm` filleted flush overhang trims; `build_rear_cheek_hollow_cutter_half` hollows both inner headlamp cheeks (floor at Z = −68.2 mm, minimum sampled lip thickness 3.69 mm); `build_rear_support_ribs_half` adds 15 OEM L-gusset upper-brow trough ribs (`X = 0, ±42, ±82, ±129..±312`) and 2 upper tab gussets and 2 horizontal ribs per side. The lower cavity is open below the −8 mm rib. The former wedge and −36 mm web have been removed.
- **Scan Deviation (`tmp/phase2bf_check.stl` vs `scans/cover_lampu_V3alt.stl`, 100k surface samples):**
  - Overall Scan → CAD: median `1.933 mm`, p90 `3.284 mm`, p95 `4.006 mm` (CAD → Scan: median `2.109 mm`, p90 `5.722 mm`).
- **Next:** User sign-off on the Phase 2BF rear finish, then commit + Phase 3 (archival STEP export) & Phase 4 (6-piece printable split + `cad model dfm`).
