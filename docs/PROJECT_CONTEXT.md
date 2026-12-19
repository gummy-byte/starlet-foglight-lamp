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

- `cad` CLI (`0.11.30`) is installed with an active local engine server.
- STL stores no unit metadata; all coordinates are treated as millimetres.
- System `python3` has `numpy`, `scipy`, `trimesh`, and `PIL`; `build123d` runs inside `cad run` worker processes.

## Current State

### 2026-12-19 — Phase 2CC under-lamp recess

- Verified build via `cad run src/phase2cc.py`, document `59f32ef2-5598-5bf8-bf68-6ff50f921d1e`. Replays both 2CB hood operations on the frozen 2CA master. The full parametric path in frame_master.py was updated but remains unverified due to the 2CB cold-build fillet issue.
- Restored the four rear-open lower sill pockets per side to solid stock before cutting the mirrored, rounded recess and its undercut. Net volume increased about 10.1 cm³. The actual tool and insert bounds stay strictly between |X| 428 and 566 mm and below Z −50, outside the bracket footprints.
- One valid solid. Fine STL (0.05 mm, 5°) is watertight, one volume, 1,699,635.5 mm³. Run `python3 tools/check_recess.py` with tmp/phase2cb_check.stl and tmp/phase2cc_check.stl. Across 10,882 paired shelf points the median / p90 absolute height error fell from 9.83 / 10.56 to 0.76 / 1.40 mm. Median step 9.31 mm. Rear wall Y median / p90 error 0.34 / 1.18 mm at matched heights above each floor. Minimum sampled vertical shelf thickness 3.18 mm excluding the rear silhouette and curved lip. Upper seat mesh samples unchanged, lower bracket regions within 0.029 mm. See docs/renders/phase2cc_{sections,recess}.png.
- Review the curved return and confirm installed lamp and bumper clearance physically. No print started.

### Phase 2CB baseline

### 2026-12-19 — Phase 2CB stepped hood rail

- Built a symmetric stepped rail from both scan halves. The front land drops 2.55–4.55 mm from the existing arch through X ±600 mm. A backing loft supports the land. The rear seats, mounting locations and lower sill remain at 2CA.
- Verified build: `cad run src/phase2cb.py` (document `0784b5e6-7c4d-5679-84e2-4b5ef43b4fac`) uses `data/phase2ca_master.xbf`, exported from the saved 2CA document `174d4054-1aec-5197-a7bc-ee00605aae7e`. The full parametric path in `src/frame_master.py` uses the same tools but its cold rebuild on cad 0.11.30 stalled at the existing lower-grille rib fillet in build_grille_bucket_half. The verified path freezes upstream features.
- One valid solid, fine STL watertight and single-body. Export both revisions to tmp/phase2ca_check.stl and tmp/phase2cb_check.stl using --tolerance 0.05 --angle 5, then run `python3 tools/check_hood.py`. Across X ±600 at 5 mm spacing and Y offsets 2–21 mm, 4,775 paired vertical samples give median/P90 absolute height errors of 3.33/5.48 mm before and 0.76/1.47 mm after. At Y offset 10 mm, maximum positive deviation is 0.90 mm at X +420. Minimum sampled vertical thickness under the land is 3.20 mm after the rear land finish. Five seat regions sampled at 0.5 mm pitch changed by less than 0.001 mm. See docs/renders/phase2cb_{bow,sections,rail}.png.
- Quick Edit rear land finish on both lamp roofs. The maximum height difference across the previous seam (±0.08 mm in Y at |X| 445–595 every 5 mm) fell from 0.0472 to 0.00014 mm or less. The finish tapers into the tab roots. See docs/renders/phase2cb_finish.png.
- Physical hood clearance and visual approval remain open. The under-lamp recess is covered in 2CC above.

### Previous baseline

**Phase 2CA OEM-matched slim slanted inner headlamp cheek pillar** (`src/frame_master.py::starlet_frame_master`, document `174d4054-1aec-5197-a7bc-ee00605aae7e`):
- **Validity & Bounds:** 1 valid closed B-Rep solid (`1,308 × 150.1 × 169.7 mm`, `1,738,528.5 mm³` fine STL at `--tolerance 0.05 --angle 5`; **100% watertight single-body STL with zero mesher warnings**, `tmp/phase2ca_check.stl`).
- **Phase 2CA Changes (Quick Edit #9):**
  - Reshaped the inner headlamp cheek pillar (`|X| = 334.5 → 365.0 → 364.5 mm`, `Z = -72.25..+39.80 mm`) and slanted grille bay (`_grille_bay_cutout_solid_full`: `|X| = 350.0` at `Z = -68.80 mm` → `|X| = 373.0` at `Z = +37.0 mm`) to match the OEM scan's slim `31.2–34.0 mm` parallel-slanted pillar width on both sides (`±0.1 mm` symmetry).
  - Shifted `build_inner_pillar_shroud_half` inboard join plane to `xg_join = 374.5 mm`, matched `build_grille_cheek_close_half` flush to `lower_lamp_sill` (`Z = -64..-45.5 mm`) with a smooth `356.0 → 374.5 mm` transition, extended `build_grille_bucket_half` (`wall_pts`, `upper_shelf`, `lower_step`) + `flush_cheek_stock`, and trimmed buried lower vertical rib stubs at `Z = -70.0 mm` in `finish_grille_bucket_half`.
  - Updated `build_rear_cheek_hollow_cutter_half` (`>= 5.0 mm` wall thickness down through the lower bowl), `build_rear_shelf_blend_half` (`±374.0 mm` envelope / `740.0 mm` cut region), `build_rear_support_ribs_half`, `rear_panel_finish`, and `brow_skin_trim` in `src/lib/rear.py` to track the slanted cheek pocket.
  - All Phase 2BZ features preserved: continuous `R = 0.80 mm` bottom-rear sill/cheek fillet (`bottom_rear_fillet_half`), leveled underside (`underside_level_cut`), uniform `R = 2.0 mm` grille-to-cheek coves, conformal top tabs & center lower lug, and flush `G3` jamb.
- **Scan Deviation (`tmp/phase2ca_check.stl` vs `scans/cover_lampu_V3alt.stl`, 100k surface samples):**
  - Overall Scan → CAD: median **`1.939 mm`**, p90 **`3.323 mm`**, p95 **`4.214 mm`** (improved from Phase 2BZ `1.950 / 3.435 / 4.436 mm`).
  - Overall CAD → Scan: median **`2.104 mm`**, p90 **`5.352 mm`** (improved from Phase 2BZ `2.131 / 5.738 mm`; center grille & M6 strip median `2.184 mm`, lower grille fins/sill median `1.648 mm`).
