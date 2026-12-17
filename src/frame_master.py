"""Phase 2C continuous full-span parametric B-Rep master of the Toyota Starlet foglight frame."""

from __future__ import annotations

import math

import build123d as bd
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model
from cad.build123d import memo

from lib.datums import bow_profile_at, fit_bow_curves, load_bow_table
from lib.headlamp import (
    lamp_rail_pockets,
    upper_corner_pockets,
    build_grille_cheek_close_half,
    build_inner_pillar_shroud_half,
    build_lower_lamp_sill_half,
    build_outer_lamp_pillar_half,
    build_upper_lamp_rail_half,
    lamp_opening_cutter_right,
    outer_fascia_pre_trim_right,
)
from lib.mounting import (
    build_center_asymmetric_tabs,
    build_lower_brackets_half,
    build_top_tabs_half,
)
from lib.rear import (
    brow_skin_trim,
    cheek_roof_trim,
    build_rear_cheek_hollow_cutter_half,
    build_rear_shelf_blend_half,
    rear_panel_finish,
    lower_lip_relief,
    build_rear_support_ribs_half,
)

WALL_THICKNESS = model.param("wall_thickness", 5.0, min=1.8, max=5.0, unit="mm")
TOP_RAIL_DEPTH = model.param("top_rail_depth", 26.0, min=20.0, max=40.0, unit="mm")
BOT_SILL_DEPTH = model.param("bot_sill_depth", 38.0, min=25.0, max=50.0, unit="mm")
CENTER_DIVIDER_W = model.param("center_divider_w", 7.0, min=4.0, max=12.0, unit="mm")
LOWER_RIB_W = model.param("lower_rib_w", 6.2, min=4.0, max=10.0, unit="mm")
M6_BORE_D = model.param("m6_bore_d", 6.6, min=5.0, max=9.0, unit="mm")
UPPER_GRILLE_SETBACK = model.param("upper_grille_setback", 6.0, min=2.0, max=12.0, unit="mm")
INNER_TAB_BORE_D = model.param("inner_tab_bore_d", 9.3, min=6.0, max=12.0, unit="mm")
TAB_THICKNESS = model.param("tab_thickness", 3.6, min=2.5, max=5.0, unit="mm")
BEZEL_FILLET = model.param("bezel_fillet", 2.5, min=0.5, max=5.0, unit="mm")
GRILLE_FILLET = model.param("grille_fillet", 1.5, min=0.5, max=3.0, unit="mm")
RIB_FILLET = model.param("rib_fillet", 1.5, min=0.5, max=2.5, unit="mm")

HALF_SPAN_X = 652.0
RIB_PITCH = 83.65


def _safe_fillet(solid: bd.Solid, radius: float, edges: list) -> bd.Solid:
    """Apply a targeted fillet with a 3-step ladder; keep original solid if OCCT rejects."""
    if not edges:
        return solid
    for r in (radius, radius * 0.7, radius * 0.45):
        try:
            res = solid.fillet(r, edges)
            if res.is_valid and len(res.solids()) == 1:
                return res.solids()[0]
        except Exception:
            continue
    return solid


def _c_section_face(prof: dict[str, float], wall: float) -> bd.Face:
    """Build a closed, 2D-filleted YZ cross-section face at station X with identical edge topology."""
    x = prof["x"]
    y_ft = prof["y_front_top"]
    y_fu = prof["y_front_upper"]
    y_fl = prof["y_front_lower"]
    z_top = prof["z_top"]
    z_bot = prof["z_bot"]
    top_d = prof["top_depth"]
    bot_d = prof["bot_depth"]

    pts = [
        (y_ft + top_d, z_top),
        (y_ft, z_top),
        (y_fu, 42.0),
        (y_fl, z_bot),
        (y_fl + bot_d, z_bot),
        (y_fl + bot_d, z_bot + wall),
        (y_fl + wall * 1.15, z_bot + wall),
        (y_fu + wall * 1.15, 42.0),
        (y_ft + wall * 1.2, z_top - wall),
        (y_ft + top_d, z_top - wall),
    ]
    pln = bd.Plane.YZ.offset(x)
    with bd.BuildSketch(pln) as sk:
        with bd.BuildLine():
            bd.Polyline(*pts, close=True)
        bd.make_face()
        r_top = min(4.5, top_d * 0.35)
        r_brow = 4.5
        r_bot = min(3.0, bot_d * 0.25)
        v_top = min(sk.vertices(), key=lambda v: (v.X - y_ft) ** 2 + (v.Y - z_top) ** 2)
        bd.fillet(v_top, radius=r_top)
        v_brow = min(sk.vertices(), key=lambda v: (v.X - y_fu) ** 2 + (v.Y - 42.0) ** 2)
        bd.fillet(v_brow, radius=r_brow)
        v_bot = min(sk.vertices(), key=lambda v: (v.X - y_fl) ** 2 + (v.Y - z_bot) ** 2)
        bd.fillet(v_bot, radius=r_bot)
        v_in_top = min(sk.vertices(), key=lambda v: (v.X - (y_ft + wall * 1.2)) ** 2 + (v.Y - (z_top - wall)) ** 2)
        bd.fillet(v_in_top, radius=1.5)
        v_in_bot = min(sk.vertices(), key=lambda v: (v.X - (y_fl + wall * 1.15)) ** 2 + (v.Y - (z_bot + wall)) ** 2)
        bd.fillet(v_in_bot, radius=1.5)
    return sk.sketch.faces()[0]


@memo
def build_outer_fascia_full(wall: float, top_d: float, bot_d: float) -> bd.Solid:
    """Loft one unbroken G2-smooth outer fascia C-channel from X=-640 to +640."""
    bow = load_bow_table()
    coeffs = fit_bow_curves(bow)
    xs = [-640.0 + 80.0 * i for i in range(17)]  # -640, -560, ..., 0, ..., +560, +640
    sections = [_c_section_face(bow_profile_at(bow, x, top_d, bot_d, coeffs), wall) for x in xs]
    shell_full = bd.loft(sections, ruled=False)
    solids = shell_full.solids()
    assert len(solids) == 1, f"Expected 1 solid in outer fascia full, got {len(solids)}"
    return solids[0]


def _grille_bay_cutout_solid_full() -> bd.Solid:
    """Cut away the front fascia in the full symmetric center grille bay (X=-350..+350)."""
    with bd.BuildSketch(bd.Plane.XZ) as sk:
        bd.Rectangle(700.0, 106.0, align=(bd.Align.CENTER, bd.Align.CENTER))
        bd.fillet(sk.vertices(), radius=6.0)
    sk_shifted = sk.sketch.translate((0.0, 0.0, -16.0))
    return bd.extrude(sk_shifted, amount=220.0, both=True)


@memo
def build_outer_frame_full(wall: float, top_d: float, bot_d: float, bezel_r: float) -> bd.Solid:
    """Full-span outer fascia with sculpted headlamp surrounds, outer pillars, grille bay, and rolled bezels."""
    outer = build_outer_fascia_full(wall, top_d, bot_d)
    bay_cut = _grille_bay_cutout_solid_full()

    # Pre-trim only the replaced thin lower sill (|X|>=380, Z<=-45) and outer tail (|X|>=632).
    pre_r = outer_fascia_pre_trim_right()
    pre_l = bd.mirror(pre_r, bd.Plane.YZ)
    res = (outer - [pre_r, pre_l]).solids()
    assert len(res) == 1, f"Expected 1 solid after pre-trim, got {len(res)}"
    solid = res[0]

    # Fuse solid headlamp surround (solid inner shrouds, lower sills, upper brow/corners) BEFORE cutting opening.
    shroud_r = build_inner_pillar_shroud_half(1.0)
    shroud_l = build_inner_pillar_shroud_half(-1.0)
    sill_r = build_lower_lamp_sill_half(1.0)
    sill_l = bd.mirror(sill_r, bd.Plane.YZ)
    upper_r = build_upper_lamp_rail_half(1.0)
    upper_l = bd.mirror(upper_r, bd.Plane.YZ)
    for idx, feat in enumerate((shroud_r, shroud_l, sill_r, sill_l, upper_r, upper_l)):
        fused = (solid + feat).solids()
        assert len(fused) == 1, f"Expected 1 solid after surround feature {idx}, got {len(fused)}"
        solid = fused[0]

    # Carve ONE unbroken smooth closed headlamp opening spline and center grille bay.
    lamp_r = lamp_opening_cutter_right()
    lamp_l = bd.mirror(lamp_r, bd.Plane.YZ)
    res = (solid - [lamp_r, lamp_l, bay_cut]).solids()
    assert len(res) == 1, f"Expected 1 solid after lamp/bay cuts, got {len(res)}"
    solid = res[0]

    # 1. Roll the full-span upper brow + upper/lower inner pillar cheek opening rim (R=3.2 mm each side).
    up_main = [
        e for e in solid.edges()
        if (
            150.0 < e.length < 350.0
            and abs(e.center().X) > 400.0
            and e.center().Z > 50.0
            and e.center().Y < 25.0
        )
        or (
            382.0 < abs(e.center().X) < 405.0
            and -15.0 < e.center().Z < 35.0
            and e.center().Y < -10.0
            and e.length > 30.0
        )
    ]
    n_before = len(solid.faces())
    solid = _safe_fillet(solid, 3.2, up_main)
    assert len(solid.faces()) > n_before, f"upper_rim fillet did not apply (edges={len(up_main)})"

    # 2. Re-query and roll the full-span lower sill + lower-inner corner front opening rim (254.3 mm each side).
    lo_main = [
        e for e in solid.edges()
        if 150.0 < e.length < 350.0
        and abs(e.center().X) > 400.0
        and -62.0 < e.center().Z < -50.0
        and e.center().Y < -10.0
    ]
    n_before = len(solid.faces())
    solid = _safe_fillet(solid, 3.0, lo_main)
    assert len(solid.faces()) > n_before, f"lower_rim fillet did not apply (edges={len(lo_main)})"

    # Fuse slim rounded outer vertical pillars onto the outer top corner & lower sill.
    pillar_r = build_outer_lamp_pillar_half(1.0)
    pillar_l = bd.mirror(pillar_r, bd.Plane.YZ)
    for idx, feat in enumerate((pillar_r, pillar_l)):
        fused = (solid + feat).solids()
        assert len(fused) == 1, f"Expected 1 solid after pillar {idx}, got {len(fused)}"
        solid = fused[0]

    # Rolled upper grille-bay front brow fillet (full span across Z=37.0, strictly front edge).
    upper_brow_rim = [
        e for e in solid.edges()
        if abs(e.center().X) < 344.5
        and abs(e.center().Z - 37.0) < 0.8
        and e.center().Y < -15.0
    ]
    n_before = len(solid.faces())
    solid = _safe_fillet(solid, bezel_r, upper_brow_rim)
    assert len(solid.faces()) > n_before, f"upper_brow_rim fillet did not apply (edges={len(upper_brow_rim)})"
    return solid


def _bullnose_loft(x_stations: list[float], y_fn, z_bot: float, z_top: float, y_rear_fn) -> bd.Solid:
    """Loft a horizontal fin/shelf/floor with a true 2D-filleted bullnose leading edge."""
    secs = []
    r_nose = (z_top - z_bot) * 0.45
    for x in x_stations:
        yf = y_fn(x)
        yr = y_rear_fn(x)
        pln = bd.Plane.YZ.offset(x)
        with bd.BuildSketch(pln) as sk:
            with bd.BuildLine():
                bd.Polyline((yf, z_bot), (yr, z_bot), (yr, z_top), (yf, z_top), close=True)
            bd.make_face()
            front_vs = [v for v in sk.vertices() if v.X < yf + 0.5]
            bd.fillet(front_vs, radius=r_nose)
        secs.append(sk.sketch.faces()[0])
    return bd.loft(secs, ruled=False)


@memo
def build_grille_bucket_half(
    wall: float,
    divider_w: float,
    rib_w: float,
    m6_d: float,
    setback: float,
    grille_r: float,
    rib_r: float,
) -> bd.Solid:
    """Build the continuous 2D-filleted recessed +X grille bucket, bullnose fins, and blended ribs."""
    bow = load_bow_table()
    coeffs = fit_bow_curves(bow)
    p350 = bow_profile_at(bow, 350.0, coeffs=coeffs)
    y_cheek = p350["y_front_upper"] + 2.0

    # 1. Continuous 2D-filleted stepped grille wall (XY extrusion Z = -35.5..+39.5)
    hw = divider_w / 2.0
    wall_pts = [
        (0.0, -2.8),
        (hw, -2.8),
        (hw, 15.0),
        (78.0, 15.0),
        (78.0, -3.5),
        (88.0, -3.5),
        (88.0, 8.4),
        (115.0, 8.4),
        (122.0, 17.5),
        (348.0, 17.5),
        (348.0, y_cheek),
        (356.0, y_cheek),
        (356.0, 17.5 + wall),
        (120.5, 17.5 + wall),
        (113.5, 8.4 + wall),
        (84.5, 8.4 + wall),
        (84.5, 15.0 + wall),
        (0.0, 15.0 + wall),
    ]
    with bd.BuildSketch(bd.Plane.XY) as sk_wall:
        with bd.BuildLine():
            bd.Polyline(*wall_pts, close=True)
        bd.make_face()
        step_vs = [v for v in sk_wall.vertices() if 1.0 < v.X < 354.0]
        bd.fillet(step_vs, radius=1.8)
    grille_wall = bd.extrude(sk_wall.sketch, amount=75.0).translate((0.0, 0.0, -35.5))

    # 2. Flush interior upper grille return roof (Z = 37.0..37.0+wall, tucked behind outer_fascia's R=2.5 mm rolled brow)
    shelf_xs = [0.0, 70.0, 140.0, 210.0, 280.0, 354.0]
    upper_shelf = _bullnose_loft(
        shelf_xs,
        lambda x: bow_profile_at(bow, x, coeffs=coeffs)["y_front_upper"] + 1.0,
        37.0,
        37.0 + wall,
        lambda _x: 20.5,
    )

    # 3. Matched rectangular lower step (X = 266..348, Z = -31.0..-20.5, Y_front = 3.0)
    lower_step = bd.Box(
        82.0, 15.5, 10.5, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN)
    ).translate((266.0, 3.0, -31.0))
    step_edges = [
        e for e in lower_step.edges()
        if abs(e.center().Y - 3.0) < 0.5 and (abs(e.center().Z - (-20.5)) < 0.5 or abs(e.center().X - 266.0) < 0.5)
    ]
    lower_step = _safe_fillet(lower_step, 1.5, step_edges)

    # 4. Bullnose upper grille floor (Z = -35.5..-35.5+wall)
    upper_floor = _bullnose_loft(
        shelf_xs,
        lambda x: bow_profile_at(bow, x, coeffs=coeffs)["y_front_lower"] + setback,
        -35.5,
        -35.5 + wall,
        lambda _x: 20.7,
    )

    upper_bucket = (grille_wall + upper_shelf + lower_step + upper_floor).solids()[0]
    horiz_shelf_edges = [
        e for e in upper_bucket.edges()
        if e.center().X > 1.0 and (abs(e.center().Z - 37.0) < 0.4 or abs(e.center().Z - (-35.5 + wall)) < 0.4)
        and e.center().Y < 19.0
    ]
    upper_bucket = _safe_fillet(upper_bucket, grille_r, horiz_shelf_edges)

    # 5. Bullnose middle horizontal fin (Z = -58.0..-53.5)
    mid_fin = _bullnose_loft(
        shelf_xs,
        lambda x: bow_profile_at(bow, x, coeffs=coeffs)["y_front_lower"],
        -58.0,
        -53.5,
        lambda x: bow_profile_at(bow, x, coeffs=coeffs)["y_front_lower"] + 40.0,
    )

    # 6. 2D-filleted vertical ribs (half rib at X=0, full ribs at 83.65 mm pitch)
    ribs = []
    for idx, rx in enumerate([0.0, RIB_PITCH, 2.0 * RIB_PITCH, 3.0 * RIB_PITCH]):
        y_f = bow_profile_at(bow, rx, coeffs=coeffs)["y_front_lower"]
        if idx == 0:
            with bd.BuildSketch(bd.Plane.XY) as sk_r:
                bd.Rectangle(rib_w / 2.0, 41.0, align=(bd.Align.MIN, bd.Align.MIN))
                f_vs = [v for v in sk_r.vertices() if v.X > 0.5 and v.Y < 1.0]
                bd.fillet(f_vs, radius=1.2)
            r_solid = bd.extrude(sk_r.sketch, amount=39.0).translate((0.0, y_f, -73.0))
        else:
            with bd.BuildSketch(bd.Plane.XY) as sk_r:
                bd.Rectangle(rib_w, 41.0, align=(bd.Align.CENTER, bd.Align.MIN))
                f_vs = [v for v in sk_r.vertices() if v.Y < 1.0]
                bd.fillet(f_vs, radius=1.5)
            r_solid = bd.extrude(sk_r.sketch, amount=39.0).translate((rx, y_f, -73.0))
        ribs.append(r_solid)

    lower_grille = upper_bucket + mid_fin
    for r in ribs:
        lower_grille = lower_grille + r
    lower_grille = lower_grille.solids()[0]

    rib_junc_edges = [
        e for e in lower_grille.edges()
        if e.center().Z < -32.0 and e.center().X > 1.0 and (
            abs(e.center().Z - (-53.5)) < 0.4
            or abs(e.center().Z - (-58.0)) < 0.4
            or abs(e.center().Z - (-35.5)) < 0.4
        )
    ]
    lower_grille = _safe_fillet(lower_grille, rib_r, rib_junc_edges)

    # 7. Cut G3, G2, G1 openings and bores
    with bd.BuildSketch(bd.Plane.XZ) as sk_g3:
        bd.Rectangle(78.0 - hw, 56.0, align=(bd.Align.MIN, bd.Align.MIN))
        bd.fillet(sk_g3.vertices(), radius=4.0)
    cut_g3 = bd.extrude(sk_g3.sketch.translate((hw + 0.5, 0.0, -25.0)), amount=60.0, both=True)

    g2_pts = [(125.0, -10.0), (178.0, -30.0), (258.0, -30.0), (258.0, 33.0), (125.0, 33.0)]
    with bd.BuildSketch(bd.Plane.XZ) as sk_g2:
        with bd.BuildLine():
            bd.Polyline(*g2_pts, close=True)
        bd.make_face()
        bd.fillet(sk_g2.vertices(), radius=4.0)
    cut_g2 = bd.extrude(sk_g2.sketch, amount=60.0, both=True)

    g1_pts = [(268.0, -15.0), (294.0, -15.0), (308.0, 5.0), (308.0, 22.0), (294.0, 33.0), (268.0, 33.0)]
    with bd.BuildSketch(bd.Plane.XZ) as sk_g1:
        with bd.BuildLine():
            bd.Polyline(*g1_pts, close=True)
        bd.make_face()
        bd.fillet(sk_g1.vertices(), radius=5.0)
    cut_g1 = bd.extrude(sk_g1.sketch, amount=60.0, both=True)

    cut_m6 = bd.Cylinder(m6_d / 2.0, 60.0).rotate(bd.Axis.X, 90).translate((95.6, 10.0, 1.9))
    cut_stud_u = bd.Cylinder(8.1 / 2.0, 60.0).rotate(bd.Axis.X, 90).translate((337.2, 18.0, 21.4))
    cut_stud_l = bd.Cylinder(10.8 / 2.0, 60.0).rotate(bd.Axis.X, 90).translate((326.5, 18.0, -10.7))

    lower_grille = (lower_grille - [cut_g3, cut_g2, cut_g1, cut_m6, cut_stud_u, cut_stud_l]).solids()[0]

    for x0, x1, y_lim in [(hw + 0.5, 78.5, 16.0), (124.0, 259.0, 18.5), (267.0, 309.0, 18.5)]:
        rim_e = [
            e for e in lower_grille.edges()
            if x0 < e.center().X < x1 and -31.0 < e.center().Z < 33.5 and e.center().Y < y_lim
        ]
        lower_grille = _safe_fillet(lower_grille, 0.7, rim_e)

    bore_e = [
        e for e in lower_grille.edges()
        if e.geom_type == bd.GeomType.CIRCLE and e.radius < 6.0
    ]
    lower_grille = _safe_fillet(lower_grille, 0.5, bore_e)

    return lower_grille


@memo
def flush_cheek_stock():
    """Continue the inner lamp wall to the panel plane, using the original aperture."""
    with bd.BuildSketch(bd.Plane.YZ.offset(352.75)) as sk:
        with bd.BuildLine():
            bd.Line((-7, -58), (0, -58))
            bd.Bezier((0, -58), (0, -44), (22.5, -26), (22.5, -14))
            bd.Polyline((22.5, -14), (22.5, 60), (11, 60),
                        (6, 27), (-7, -30), (-7, -58))
        bd.make_face()
    blank = bd.Box(68.25, 29.5, 118).translate((386.875, 7.75, 1))
    stock = (blank - lamp_opening_cutter_right()) & bd.extrude(sk.sketch, amount=68.25)
    return stock.solids()[0]


@memo
def upper_cheek_transition():
    """Blend the flush panel into the rising rear rail below the top tab."""
    with bd.BuildSketch(bd.Plane.XY.offset(61)) as land:
        with bd.BuildLine():
            bd.Polyline((356, 12), (356, 24.1), (387, 24.1),
                        (405, 26.65), (405, 12), close=True)
        bd.make_face()
        bd.fillet([v for v in land.vertices() if abs(v.X - 387) < .01], radius=32)
    # Close the underside up to the tab before cutting one continuous ceiling.
    with bd.BuildSketch(bd.Plane.XY.offset(77)) as ceiling:
        with bd.BuildLine():
            bd.Polyline((354, 0), (354, 21.35), (415, 28.45), (415, 5), (384, 2), close=True)
        bd.make_face()
    roof = bd.extrude(ceiling.sketch, amount=4.4)
    fill = (bd.extrude(land.sketch, amount=16) + roof).solids()[0]
    with bd.BuildSketch(bd.Plane.YZ.offset(351)) as ramp:
        with bd.BuildLine():
            bd.Polyline((22.5, 43), (22.5, 61.65), (35, 77.275),
                        (48, 77.275), (48, 43), close=True)
        bd.make_face()
        bd.fillet([v for v in ramp.vertices() if abs(v.Y - 61.65) < .01], radius=5)
    # Start the return earlier and clear the rail before its first pocket.
    tool = bd.extrude(ramp.sketch, amount=83).solids()[0]
    end = [e for e in tool.edges() if abs(e.center().X - 434) < .01
           and abs(e.center().Y - 22.5) < .01]
    return fill, bd.fillet(end, radius=23).solids()[0]


@model
def starlet_frame_master():
    """Phase 2C continuous full-span parametric B-Rep master of the Starlet foglight frame."""
    outer_full = build_outer_frame_full(WALL_THICKNESS, TOP_RAIL_DEPTH, BOT_SILL_DEPTH, BEZEL_FILLET)
    grille_half = build_grille_bucket_half(
        WALL_THICKNESS, CENTER_DIVIDER_W, LOWER_RIB_W, M6_BORE_D, UPPER_GRILLE_SETBACK, GRILLE_FILLET, RIB_FILLET
    )
    top_tabs_half = build_top_tabs_half(TAB_THICKNESS, INNER_TAB_BORE_D)
    lower_brackets_half = build_lower_brackets_half()

    grille_left = bd.mirror(grille_half, bd.Plane.YZ)
    sym_feats_r = top_tabs_half + lower_brackets_half
    sym_feats_l = [bd.mirror(f, bd.Plane.YZ) for f in sym_feats_r]

    full = outer_full + grille_half + grille_left
    cheek_r = build_grille_cheek_close_half(1.0)
    cheek_l = build_grille_cheek_close_half(-1.0)
    for feat in [cheek_r, cheek_l] + sym_feats_r + sym_feats_l + build_center_asymmetric_tabs(TAB_THICKNESS):
        full = full + feat

    # Smooth rear upper-shelf to grille-wall transition across full center & outer grille (R=3.5..4.0 mm fillets + flush M6 strip).
    shelf_fills_r, shelf_cuts_r = build_rear_shelf_blend_half(1.0)
    shelf_fills_l, shelf_cuts_l = build_rear_shelf_blend_half(-1.0)
    for f in shelf_fills_r + shelf_fills_l:
        full = full + f
    for c in shelf_cuts_r + shelf_cuts_l:
        full = full - c

    patch, edge_trim = rear_panel_finish()
    full = full + patch + bd.mirror(patch, bd.Plane.YZ)

    # Hollow the inner headlamp cheeks from the rear (+Y) and add OEM rear stiffening ribs.
    hollow_r = build_rear_cheek_hollow_cutter_half(1.0)
    hollow_l = build_rear_cheek_hollow_cutter_half(-1.0)
    # Trim the taller upper rail locally below the mounting tab.
    fill, limit = upper_cheek_transition()
    full = full + fill + bd.mirror(fill, bd.Plane.YZ)
    full = full - [limit, bd.mirror(limit, bd.Plane.YZ)]
    # End the old hollow at the inner face of the new upright rib.
    hollow_r = hollow_r - bd.Box(20, 70, 32).translate((426, 20, 72))
    # Trim the continuous inner wall to one arched ceiling before cutting.
    hollow_r = (hollow_r - cheek_roof_trim()) + brow_skin_trim()
    hollow_l = bd.mirror(hollow_r, bd.Plane.YZ)
    # Extend only the thin floor. The pocket and the underside roll
    # cut the same blank so the lip stays open through to the jamb.
    lip_stock = bd.Box(27, 8, 4.6).translate((365.5, -1.15, -69.99))
    full = full + lip_stock + bd.mirror(lip_stock, bd.Plane.YZ)
    full = full - [hollow_r, hollow_l]
    full = full - [edge_trim, bd.mirror(edge_trim, bd.Plane.YZ)]
    lip = lower_lip_relief()
    full = full - [lip, bd.mirror(lip, bd.Plane.YZ)]
    extension = flush_cheek_stock() - hollow_r
    extension = extension - lamp_opening_cutter_right()
    full = full + extension + bd.mirror(extension, bd.Plane.YZ)
    for rib in build_rear_support_ribs_half(1.0) + build_rear_support_ribs_half(-1.0):
        full = full + rib

    pockets = lamp_rail_pockets() + upper_corner_pockets()
    full = full - pockets - [bd.mirror(p, bd.Plane.YZ) for p in pockets]
    full_solids = full.solids()
    assert len(full_solids) == 1, f"Expected 1 solid after full fuse, got {len(full_solids)}"
    part = full_solids[0]
    assert part.is_valid, "Phase 2C solid failed OCCT validity check"
    part.label = "starlet_foglight_frame"
    part.material = plastics.asa(process=fdm(layer_height_mm=0.2))
    part.color = "#8b95a2"
    return part


if __name__ == "__main__":
    starlet_frame_master()
