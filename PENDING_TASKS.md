# Pending Tasks

## Phase 1 — Scan Datums & Stage 1 Symmetric Master Frame
- [x] Scaffold project directory and copy `scans/cover_lampu_V3alt.stl`.
- [x] Extract symmetric bow curves, YZ cross-sections, XZ opening contours, and bore/tab datums into `data/scan_datums.json`.
- [x] Visually inspect `docs/scan_analysis/scan_sections_and_datums.png`.
- [x] Build Stage 1 parametric `build123d` master (`src/frame_master.py`).
- [x] Render Stage 1 snapshots and measure Stage 1 deviation.

## Phase 2 — Mounting Hardware, Steps & Fine Fillets
- [x] Refine outer lamp corner wrap (`X = 600..652 mm`) and station-varying depths, reducing lamp surround p90 deviation from `15.82 mm` to `6.76 mm`.
- [x] Upgrade center grille: true `Y = -2.8 mm` divider depth, stepped M6 mounting strip (`Y = +8.4 mm`), raised jamb shoulder, and outer return hole (`Ø4.5 mm`).
- [x] Add matched rectangular lower steps (`X = ±266..348 mm`) with `R = 1.25 mm` edge fillets.
- [x] Add Stage 2 top mounting tabs (outer 3-opening corner tabs, inner pierced tabs with chamfered bores, asymmetric center upper tab) in `src/lib/mounting.py`.
- [x] Add Stage 2 lower rear lamp brackets (4 symmetric + stiffening gussets) and asymmetric center lower rear lug.
- [x] Render Phase 2 verification views (`front`, `iso`, `rear`, `top`, `bottom_iso`) and verify bidirectional scan deviation.
- [x] Phase 2B surface blending & fillets: C2 polynomial bow, `ruled=False` smooth loft, rolled lamp/grille bezels, continuous 2D-filleted center grille wall, bullnose fins, rib blends, and concave tab/bracket root flares.
- [x] Render Phase 2B close-up grille & lamp views (`docs/renders/phase2b_*.png`) and verify scan deviation (`1.923 mm` median).
- [x] Phase 2C continuous full-span top rail & bow fix: pure monotonic quadratic `z_top`/`z_bot`/`depth` curves, unbroken `-640..+640 mm` loft (`build_outer_fascia_full`), and flush-aligned top tabs (`z_top_at`).
- [x] Verify exact Quick Edit camera view (`docs/renders/phase2c_quick_edit_angle.png`) and scan deviation (`1.972 mm` median).
- [x] Phase 2D conformal flush top mounting tabs: intersect all 5 top tabs with `_top_rail_conformal_slab` so their top faces match the curved top-rail `bsplinesurface` seamlessly (`docs/renders/phase2d_*.png`).
- [x] Phase 2E constant-slope brow & uniform fillet band: lock `y_front_upper` to a constant `20.00°` slope across `[-640, +640 mm]` (`R = 4.50 mm` uniform fillet) and keep `y_front_lower` purely quadratic up to `±640 mm` (`docs/renders/phase2e_*.png`).
- [x] Phase 2F sculpted headlamp surround (`src/lib/headlamp.py`): deep bow-following inner shroud, sweeping curved opening silhouette, slim rounded wraparound outer vertical pillar, and `X = ±624` outer end trim (`docs/renders/phase2f_*.png`, lamp surround p90 improved to `5.185 mm`).
- [x] Phase 2G headlamp lower sill, corners & lower bracket alignment (`src/lib/headlamp.py`, `src/lib/mounting.py`, `src/frame_master.py`): thick scan-matched solid lower sill beam (`build_lower_lamp_sill_half`) with OEM `X = ±620` relief notch, smoothed 14-station inner shroud transition, aligned outer vertical pillar & corner, and rear-flipped lower bracket gussets (`docs/renders/phase2g_*.png`, Scan → CAD p90 improved to `4.006 mm`, lamp surround median `1.982 mm`).
- [x] Phase 2H upper headlamp rail, outer top corner & inner upper cheek alignment (`src/lib/headlamp.py`, `src/lib/mounting.py`, `src/frame_master.py`): thick scan-matched upper rail backing (`build_upper_lamp_rail_half`, `X = ±415..647.5`), smooth `ruled=False` inner cheek shroud without `Z = 42` crease, `X = ±632` outer end trim, and tucked outer top tab corner (`docs/renders/phase2h_*.png`, Scan → CAD p90 improved to `3.884 mm`, lamp surround p90 `4.519 mm`).
- [x] Phase 2I upper headlamp brow roll, seamless outer top corner & rolled upper-inner arch (`src/lib/headlamp.py`, `src/frame_master.py`): `upper_rail_trim` (`|X| >= 435, Z >= 55`) handing off to continuous `R_bf = 3.4–3.6 mm` rolled `build_upper_lamp_rail_half` (`X = ±415..649.2`), `3.5 mm` rolled upper-inner opening rim, and `R = 2.0 mm` front-inboard inner shroud fillet (`docs/renders/phase2i_*.png`, CAD → Scan median `1.897 mm`, lamp surround p90 `4.289 mm`).
- [x] Phase 2J seamless upper-inner & lower-inner headlamp corner blends (`src/lib/headlamp.py`, `src/frame_master.py`): `outer_fascia_pre_trim_right` + pre-cut `shroud + sill + upper` fuse + single-direction `lamp_opening_cutter_right` + continuous full-span `R = 3.2 mm` upper and `R = 3.0 mm` lower front rim fillets (`docs/renders/phase2j_*.png`, eliminating `X = ±435`, `X = ±368`, and `X = ±398` seams).
- [x] Phase 2K lower-inner cheek & sloped sill blend (`src/lib/headlamp.py`, `src/frame_master.py`): rearward-sloped `(y_ft, y_fb)` sill front profile + flared lower `shroud` stations (`Z = -72.2..-47.5`) eliminating the lower-inner crescent dome and pinched V-notch (`docs/renders/phase2k_*.png`, Scan → CAD p90 improved to `3.573 mm`, lower sill p90 `4.863 mm`).
- [x] Phase 2L seamless lower-inner headlamp corner blend (`src/lib/headlamp.py`, `src/frame_master.py`, Quick Edit #9): buried solid lower cheek plug (`build_inner_pillar_lower_plug_half`), shroud stopped inside sill at `Z = -66.0`, tangent-matched inner sill bow (`X = ±350.5..435.0`), and 2-part G1-tangent `lamp_opening_cutter_right` (`docs/renders/phase2l_*.png`, eliminating `Z ≈ -55 mm` slit, `Z = -72.2` bottom overhang, and front diagonal shadow crease).
- [x] Phase 2M solid carved inner pillar cheek & continuous 360° opening rim fillet (`src/lib/headlamp.py`, `src/frame_master.py`, Quick Edit #10): solid over-extended 4-corner `build_inner_pillar_shroud_half` (`xl = 400..465 mm`) carved by `lamp_opening_cutter_right` + continuous `R = 3.2 mm` upper brow & full inner cheek rim fillet propagation (`docs/renders/phase2m_*.png`, eliminating the open vertical inner-cheek gap).
- [x] Phase 2N–2S closed lower-outer grille corner & flush sill-to-cheek blend (`src/lib/headlamp.py`, `src/frame_master.py`, Quick Edits #13, #2, #4–#7): `shroud` `xg = 356.0` (`Z = -66..+16`) + `ruled=True` `build_grille_cheek_close_half` (`Z = -71.4..+36, |X| = 335..358`, bottom matched flush to `sill`'s `-37.6..-42.5` front slope and `R = 6.5 mm` corner round-over) eliminating the `|X| = 350.5` cliff, Z-fighting, and bottom-plate gap (`docs/renders/phase2s_*.png`).
- [x] Phase 2T G2-smooth grille-cheek loft & seamless `|X| = 356` transition (`src/lib/headlamp.py`, Quick Edit #22): `ruled=False` 13-station monotonic `build_grille_cheek_close_half` matched to `shroud` Z-stations & front slope (`dY/dX = 0.068..0.114`) with `0.05 mm` transverse tuck, `Plane.YZ` mirror for exact `-X` symmetry, and removal of `shroud`'s internal `R = 2.0 mm` V-groove fillet (`docs/renders/phase2t_*.png`, Scan → CAD `1.977 / 4.034 mm`, watertight raw check STL).
- [x] Phase 2U–2W continuous `R = 3.0 mm` base roll, G1-tangent shroud-to-sill blend & buried interior sill top (`src/lib/headlamp.py`, Quick Edits #23–#25): true `R = 3.0 mm` bottom-front circular fillet on `build_grille_cheek_close_half` at `Z = -71.90 mm`, `< 1°` G1 vertical slope match between `shroud` (`xl = 406.0 mm`) and `sill`, and `sill` interior stations (`|X| = 356, 368`) buried at `z_top = -50.0` inside `shroud` (`docs/renders/phase2w_*.png`, Scan → CAD `1.974 / 4.032 mm`, CAD → Scan p90 `5.926 mm`).
- [x] Phase 2X flush upper grille brow & verified `R = 2.5 mm` rolled rim fillet (`src/frame_master.py`, Quick Edit #26): tucked `upper_shelf` inside `outer_fascia` (`y_front_upper + 1.0, Z = 37.0..42.0`, `grille_wall` to `Z = 39.5`) and applied verified `R = 2.5 mm` (`bezel_r`) fillet across `upper_brow_rim` (`docs/renders/phase2x_*.png`, Scan → CAD `1.970 / 3.969 mm`, CAD → Scan median `2.085 mm`).
- [x] Phase 2Y–2AC complete OEM rear finish (`src/lib/rear.py`, `src/frame_master.py`, Quick Edits #27–#32): rear-hollowed inner headlamp cheeks (`>= 6.0 mm` walls), full-span rear upper-shelf `R = 4.0 mm` + continuous swept `R = 3.8 mm` M6-to-outer diagonal-step fillet & `R = 1.8 mm` filleted overhang trims, 15 OEM L-gusset upper-brow trough ribs (`X = 0, ±42, ±82, ±129..±312`), and 3 horizontal cheek pocket ribs per side (`docs/renders/phase2ac_*.png`, Scan → CAD `1.955 / 3.526 / 4.595 mm`, watertight STL, `-242 g` mass reduction).

- [x] Phase 2AD (Quick Edit #33) checked both rear M6 transitions at Z = −34 and +39 mm against Phase 2AC.
- [x] Hollow both lamp rails on each side with three 3.2 mm webs per rail and solid mounting roots.
- [ ] Review Phase 2BF rear finish and verify the deeper wall clears the lamp housing in the viewer and confirm geometry approval.

## Phase 3 — Full Scan Deviation Sign-off & STEP Archival
- [ ] Export master STEP (`STEP/starlet_foglight_frame.step`) once Phase 2 geometry is approved by user.

## Phase 4 — Printable Split & DFM
- [ ] Section master into 6 printable pieces (<= 256 mm build plate) with alignment pins/lap joints.
- [ ] Run `cad model dfm` for FDM (ASA/PETG, 0.2 mm layer height) and resolve any wall/overhang findings.

## Phase 5 — Physical Fit Test
- [ ] Test-print and dry-fit on the Toyota Starlet bumper; adjust parametric tolerances if needed.
