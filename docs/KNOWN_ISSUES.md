# Known Issues

## Scan Asymmetry & Noise in `cover_lampu_V3alt.stl`

- The raw scan exhibits ~1.5 mm median X-mirror asymmetry (2.21% of points > 3 mm) due to scan warp and asymmetric center mounting tabs (`X ~ -50..+10`).
- **Mitigation (Resolved in Phase 2/2C):** Outer fascia/bow is lofted as one continuous symmetric `-640..+640 mm` solid (`build_outer_fascia_full`); symmetric grille/tabs/brackets are mirrored across `Plane.YZ` and fused with asymmetric center tabs.

## Top-Rail Curvature, Mirror Seam & Fillet Band Uniformity

- **Resolved (2026-12-02, Phase 2C/2E):** Eliminated the `X = 0` half-span mirror seam, artificial Z-hump, and `X = ±400..±520` brow-slope twist (`20.4° → 27.0° → 14.0°`) by lofting full-span `-640..+640 mm` over pure monotonic quadratic arches (`z_top_at`, `top_depth`) with a constant `20.00°` front brow slope and uniform `4.50 mm` top-front fillet band.

## Headlamp Lower Sill, Corner Step & Lower Bracket Gussets

- **Resolved (2026-12-02, Phase 2G/2K/2L):** Replaced the thin `3.2 mm` C-channel lower fascia sill (`|X| >= 398`), `X = ±624` step, and forward-protruding lower bracket gussets with the scan-matched solid lower sill beam (`build_lower_lamp_sill_half`, rearward-sloped `(y_ft, y_fb)` wedge front face from `X = ±350.5..650`), aligned outer vertical pillar, and rear-positioned lower bracket gussets (`build_lower_brackets_half`).
- **Quick Edit #9 Lower-Inner Corner Slit, Overhang & Front Crease — Resolved (2026-12-03, Phase 2L):**
  - **Root cause:** `build_inner_pillar_shroud_half`'s hollow `3.5 mm` L-channel was sliced open by `lamp_opening_cutter_right` at `Z = -56.5` (exposing a `Z ≈ -55 mm` see-through horizontal slit), extended down to `Z = -72.2` below `sill`'s `R = 3.0 mm` bottom lip (causing a thin bottom overhang), and met `sill` at a misaligned front slope (creating a diagonal front shadow crease). In addition, a single periodic XZ opening spline coupled upper-brow and lower-sill faces so lower-corner edits rejected `up_main` filleting.
  - **Fix:** Stopped `shroud` inside `sill` at `Z = -66.0`, tangent-matched `sill` (`X = ±350.5..435.0`) to `shroud` at `Z = -55.2`, and split `lamp_opening_cutter_right()` into two G1-tangent spline arcs so `up_main` (`R = 3.2 mm`) and `lo_main` (`R = 3.0 mm`) fillet independently.
- **Quick Edit #10 Open Vertical Inner-Cheek Gap — Resolved (2026-12-03, Phase 2M):**
  - **Root cause:** Even with the lower plug, the `3.5 mm` hollow L-channel side wall in `build_inner_pillar_shroud_half` grazed `lamp_opening_cutter_right` along the upper/mid inner cheek (`Z = -55..+42`), leaving an open vertical gap on the lamp side of the cheek.
  - **Fix:** Replaced the hollow L-channel + lower plug with a solid over-extended 4-corner `build_inner_pillar_shroud_half` (`xl = 400..465 mm`) carved cleanly by `lamp_opening_cutter_right` and rolled `up_main + cheek_up` together (`R = 3.2 mm`), propagating continuously down the entire inner cheek.
- **Quick Edit #13 / #2 / #4–#7 Open Lower-Outer Grille Corner & Front/Bottom Cheek Blend — Resolved (2026-12-10, Phase 2N–2S):**
  - **Root cause:** `grille_wall` in `build_grille_bucket_half` stopped at `Z = -35.5` (`upper_floor`), leaving an open see-through corner behind the lower horizontal fins (`|X| = 332..350.5, Z = -68..-35.5`), and `sill`'s flat YZ end-wall at `|X| = 350.5` left a vertical cliff when `cheek_close`'s bottom stations were tucked behind it.
  - **Fix:** Set `shroud` `xg = 356.0` (`Z = -66..+16`) and matched `build_grille_cheek_close_half` (`ruled=True`, `Z = -71.4..+36, |X| = 335..358`, `R = 6.5 mm` front round-over) flush to `sill`'s sloped front (`-37.6..-42.5 mm`) at the bottom and `shroud` `yfg` above, eliminating the `|X| = 350.5` cliff, bottom-plate gap, and coplanar Z-fighting.
- **Quick Edit #22 Shaded-Mode Facet Bands & `|X| = 356` Vertical Seam — Resolved (2026-12-15, Phase 2T):**
  - **Root cause:** `build_grille_cheek_close_half` used `ruled=True` (creating horizontal flat-faceted bands in shaded mode) with a flat `dY/dX = 0` front face meeting `build_inner_pillar_shroud_half`'s slanted front face and its internal `R = 2.0 mm` fillet at `xg = 356.0` (creating a vertical V-groove seam). Additionally, lofting `side = -1.0` separately with `pts.reverse()` introduced a subtle `-X` twist.
  - **Fix:** Switched `build_grille_cheek_close_half` to `ruled=False` over 13 smooth monotonic stations matched to `shroud`'s exact Z-stations and front slope (`dY/dX = 0.068..0.114`), removed `shroud`'s internal `R = 2.0 mm` corner fillet at `xg = 356.0`, added a `0.05 mm` transverse tuck (`356.0 → 357.5`), and mirrored `-X` directly from `+X` across `Plane.YZ`.
- **Quick Edit #23–#25 Lower Base Step & `Z = -55.2` Shroud-to-Sill Horizontal Crease/Sliver — Resolved (2026-12-15, Phase 2U–2W):**
  - **Root cause:** `build_grille_cheek_close_half` ended at a sharp flat `Z = -71.4` bottom face without `sill`'s `R = 3.0 mm` rounded base lip; `build_inner_pillar_shroud_half`'s steeper incoming slope created a `~7°` normal break across `Z = -55.2`; and `build_lower_lamp_sill_half`'s flat `Z = -55.2` top face peeked `~0.08 mm` proud of `shroud` on `|X| = 356..372`, catching overhead light from above.
  - **Fix:** Extended `build_grille_cheek_close_half` to `Z = -71.90` with a true `R = 3.0 mm` bottom-front circular fillet, tuned `shroud` `Z = -66..-45.5` (`xl = 406.0 mm`) to match `sill`'s vertical slope within `< 1°`, and raised `sill`'s interior stations (`|X| = 356, 368`) to `z_top = -50.0` (`y_ft = -43.10, -42.15`) strictly buried inside `shroud`.
- **Quick Edit #26 Protruding Upper Grille Shelf Bump & Unfilleted Brow Edge — Resolved (2026-12-15, Phase 2X):**
  - **Root cause:** `upper_shelf` in `build_grille_bucket_half` projected to `y_front_upper - 2.0` at `Z = 34.0..39.0` (sticking out in front of `outer_fascia` as a tubular bar), and `grille_rim_edges` in `build_outer_frame_full` selected front+rear+bottom edges together so `_safe_fillet` silently skipped filleting the `Z = 37.0` upper brow edge.
  - **Fix:** Tucked `upper_shelf` cleanly inside `outer_fascia` (`y_front_upper + 1.0, Z = 37.0..42.0`, `grille_wall` to `Z = 39.5`) and narrowed the `build_outer_frame_full` fillet selector to `upper_brow_rim` (`|X| < 344.5, Z ≈ 37.0, Y < -15.0`) with an explicit face-count assertion, rolling a smooth `R = 2.5 mm` fillet across the full upper grille brow.

## Upper Headlamp Rail, Outer Top Corner & Inner Cheek Faceting

- **Resolved (2026-12-02, Phase 2H/2I/2J):** Pre-trimmed `outer_fascia_full` only at `|X| >= 380, Z <= -45` and `|X| >= 632`, fused `shroud + sill + upper` (`build_lower_lamp_sill_half` from `X = ±350.5`, `build_upper_lamp_rail_half` tucked `+1.4 mm` on `X = ±385..631.5` and wrapping `634..649.2`), carved ONE single-direction closed XZ opening spline (`lamp_opening_cutter_right` with no `Y = 0` seam), and rolled continuous full-span `R = 3.2 mm` upper and `R = 3.0 mm` lower front rim fillets — eliminating the `X = ±632`, `X = ±435`, `X = ±368`, and `X = ±398` seams/steps.

## Build Time Note

- Cold/code-changed builds of `build_grille_bucket_half` take ~6–7 minutes due to OCCT B-Rep filleting across spline surfaces; warm runs with `headlamp.py` / `mounting.py` edits replay in ~30–35 seconds via `@memo` caching.
