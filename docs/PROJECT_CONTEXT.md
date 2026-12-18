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

**Phase 2BZ rear finish, continuous R = 0.80 mm bottom-rear sill/cheek finishing fillet, smooth cheek-to-sill front-bottom bullnose, leveled underside transition, crisp grille lower-sill rear wall, OEM lower grille, uniform cheek coves, flush G3 jamb, conformal center lower lug & unified dual-radius rear shelf blend under review (hollow lamp rails and cheeks, unified `R = 3.8 / 1.8 mm` rear shelf fillet across every step corner, continuous `R = 0.80 mm` bottom-rear finishing fillet along `|X| = 0..334.5 mm`, mitered `|X| = 334.5 mm` corner, and `cheek_r` into `R = 0.80 → 1.80 mm` lower lip relief across `|X| = 345.5..381.5 mm`, smooth G1 front-only `R = 2.8..3.0 mm` lower bullnose, unified G2-smooth `underside_level_cut` + `underside_z_at` + `lower_lip_bridge`, flush M6 strips, L-gusset ribs, unbroken horizontal lower fins, recessed `R = 1.5 mm` filleted vertical ribs, uniform `R = 2.0 mm` interior grille-to-cheek coves, flush `X = ±78.0 mm` G3 outer jamb, and all mounting tabs/lugs leveled to their datum planes)** (`src/frame_master.py::starlet_frame_master`, document `174d4054-1aec-5197-a7bc-ee00605aae7e`):
- **Validity & Bounds:** 1 valid closed B-Rep solid (`1,308 × 150.1 × 169.7 mm`, `1,774,089 mm³` B-Rep / `1,772,822.9 mm³` STL at `--tolerance 0.05 --angle 5`; watertight single-body check STL `tmp/phase2bz_check.stl`).
- **Front Surfaces, Upper Brow & OEM Rear Structure:**
  - Approved front surfaces unchanged: flush upper grille return roof (`upper_shelf` tucked inside `outer_fascia`) with verified `R = 2.5 mm` rolled brow fillet, G2-smooth `ruled=False` grille-cheek lofts (`build_grille_cheek_close_half` holding `yr = 19.6..20.0 mm` with `R = 2.0 mm` rear corner fillet across `Z = -26..+38 mm` for flush `Y = 17.5 mm` wall contact down into `lower_step`, `+0.50 mm` buried `|X| = 359.5 mm` overlap tongue, `|X| = 356.0 mm` station alignment to `sill`/`shroud`, and front-only `R = 2.8..3.0 mm` lower bullnose following `underside_z_at(x) - 0.025` with flared upper escape), `R = 3.0 mm` continuous base lip, G1-tangent shroud-to-sill blend, and buried interior sill top.
  - `src/lib/mounting.py`: `_top_rail_conformal_slab` levels all 5 upper tabs (`center`, `inner`, `outer`) conformally to `z_top_at(x) - 0.02 mm`; `_bot_sill_conformal_slab` levels the center lower rear lug (`lo_full` in `build_center_asymmetric_tabs`, fused after `bottom_rear_fillet_half`) conformally to `z_bot_at(x) + 5.0 - 0.02 mm`; symmetric lower brackets (`|X| = 404.75, 588.25 mm`) project cleanly mid-height from the thick headlamp sill rear wall.
  - `src/frame_master.py`: `build_outer_frame_full` keeps the grille lower-sill top-rear wall (`face 400`) crisp behind the vertical ribs while `bottom_rear_fillet_half` rounds only the bottom-rear corner (`R = 0.80 mm`); `lower_grille_rear_trim_half`, `lower_grille_front_trim_half`, and `finish_grille_bucket_half` level the `G3` outer jamb flush at `X = ±78.0 mm` with continuous `R = 1.8 mm` inner/outer fillets and `R = 4.0 mm` corners, level all 7 vertical lower-grille ribs and `mid_fin` flush with the lower sill's rear bow (`y_front_lower + bot_depth`), recess the vertical ribs `2.25 mm` behind the horizontal fin noses with a pristine unbroken `mid_fin` bullnose, and apply verified symmetric `R = 1.5 mm` front fillets (upper & lower) and `R = 1.0 mm` rear rib/fin fillets with clean sill seating; `grille_with_cheek_half` uses ray-sampled tangent arcs (`_wall_x_at`, `_tangent_cove_face`) with `0.03–0.05 mm` wall overlap and verified post-fuse volume assertions to build uniform `R = 2.0 mm` concave coves along `upper_shelf` underside, rear vertical `grille_wall`, and one continuous wrap around `lower_step` top, `R = 1.5 mm` corner, and front on both sides.
  - `src/lib/rear.py`: `build_rear_shelf_blend_half` finishes the full rear grille top edge (`|X| = 0..340`) with one unified `BRepFilletAPI_MakeFillet` cutter (`R = 3.8 mm` top-rear roll + exact `R = 1.8 mm` vertical walls at `|X| = 84.55, 113.5, 120.5`) so all 8 step corners blend smoothly without mismatch, plus `R = 1.8 mm` filleted flush lower overhang trim; smooth `underside_level_cut()` + `underside_z_at()` + `lower_lip_bridge()` + unified `bottom_rear_fillet_half()` (`_UNDERSIDE_CURVE`, `_LOWER_LIP_STATIONS`) plane `outer_fascia`, `cheek_r`, `lower_lip_bridge`, and `build_lower_lamp_sill_half` (`|X| = 334.5..381.5 mm`) onto one continuous underside datum and sweep one watertight `R = 0.80 mm` bottom-rear finishing fillet from `|X| = 0..334.5 mm` through the mitered `|X| = 334.506 mm` cheek corner into `R = 0.80 → 1.80 mm` lower lip relief (`|X| = 345.5..381.5 mm`); `build_rear_cheek_hollow_cutter_half` hollows both inner headlamp cheeks (floor at Z = −68.2 mm); `build_rear_support_ribs_half` adds 15 OEM L-gusset upper-brow trough ribs (`X = 0, ±42, ±82, ±129..±312`) and 2 upper tab gussets and 2 horizontal ribs per side. The lower cavity is open below the −8 mm rib. The former wedge and −36 mm web have been removed.
- **Scan Deviation (`tmp/phase2bz_check.stl` vs `scans/cover_lampu_V3alt.stl`, 100k surface samples):**
  - Overall Scan → CAD: median `1.950 mm`, p90 `3.435 mm`, p95 `4.436 mm` (CAD → Scan: median `2.131 mm`, p90 `5.738 mm`; center grille & M6 strip median `2.276 mm`, lower grille fins/sill median `1.646 mm`, p90 `4.662 mm`).
- **Next:** User sign-off on the Phase 2BZ finish, then commit + Phase 3 (archival STEP export) & Phase 4 (6-piece printable split + `cad model dfm`).
