"""Phase 2C continuous full-span parametric B-Rep master of the Toyota Starlet foglight frame."""

from __future__ import annotations

import math

import build123d as bd
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model
from cad.build123d import memo

from lib.recess import lower_recess
from lib.hood import hood_tools, rear_land_finish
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
    lower_lip_bridge,
    underside_level_cut,
    bottom_rear_fillet_half,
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
    """Cut away the front fascia in the slanted OEM-matched center grille bay (|X|=350 bottom -> 373 top)."""
    with bd.BuildSketch(bd.Plane.XZ) as sk:
        with bd.BuildLine():
            bd.Polyline(
                (-350.0, -68.80),
                (350.0, -68.80),
                (373.0, 37.0),
                (-373.0, 37.0),
                close=True,
            )
        bd.make_face()
        bd.fillet(sk.vertices(), radius=6.0)
    return bd.extrude(sk.sketch, amount=220.0, both=True)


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
        if abs(e.center().X) < 370.0
        and abs(e.center().Z - 37.0) < 0.8
        and e.center().Y < -37.5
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
        (366.0, 17.5),
        (366.0, y_cheek),
        (374.0, y_cheek),
        (374.0, 17.5 + wall),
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
        step_vs = [v for v in sk_wall.vertices() if 1.0 < v.X < 364.0]
        bd.fillet(step_vs, radius=1.8)
    grille_wall = bd.extrude(sk_wall.sketch, amount=75.0).translate((0.0, 0.0, -35.5))

    # 2. Flush interior upper grille return roof (Z = 37.0..37.0+wall, tucked behind outer_fascia's R=2.5 mm rolled brow)
    shelf_xs_top = [0.0, 75.0, 150.0, 225.0, 300.0, 372.0]
    shelf_xs = [0.0, 70.0, 140.0, 210.0, 280.0, 354.0]
    upper_shelf = _bullnose_loft(
        shelf_xs_top,
        lambda x: bow_profile_at(bow, x, coeffs=coeffs)["y_front_upper"] + 1.0,
        37.0,
        37.0 + wall,
        lambda _x: 20.5,
    )

    # 3. Matched rectangular lower step (X = 266..366, Z = -31.0..-20.5, Y_front = 3.0)
    lower_step = bd.Box(
        100.0, 15.5, 10.5, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN)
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
    with bd.BuildSketch(bd.Plane.YZ.offset(366.0)) as sk:
        with bd.BuildLine():
            bd.Line((-7, -58), (0, -58))
            bd.Bezier((0, -58), (0, -44), (22.5, -26), (22.5, -14))
            bd.Polyline((22.5, -14), (22.5, 60), (11, 60),
                        (6, 27), (-7, -30), (-7, -58))
        bd.make_face()
    blank = bd.Box(55.0, 29.5, 118).translate((393.5, 7.75, 1))
    stock = (blank - lamp_opening_cutter_right()) & bd.extrude(sk.sketch, amount=55.0)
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


@memo
def lower_grille_rear_trim_half(bot_d: float) -> bd.Solid:
    """Trim the rear of the lower vertical ribs and middle fin flush with the lower sill bow."""
    bow = load_bow_table()
    coeffs = fit_bow_curves(bow)
    xs = [-1.0, 0.0, 70.0, 140.0, 210.0, 280.0, 358.0]
    secs = []
    for x in xs:
        prof = bow_profile_at(bow, abs(x), bot_d_base=bot_d, coeffs=coeffs)
        y_cut = prof["y_front_lower"] + prof["bot_depth"]
        y_back = prof["y_front_lower"] + 46.0
        pln = bd.Plane.YZ.offset(x)
        pts = [(y_cut, -75.0), (y_back, -75.0), (y_back, -35.51), (y_cut, -35.51)]
        pts3 = [pln.from_local_coords(p) for p in pts]
        secs.append(bd.Face(bd.Wire([bd.Line(pts3[i], pts3[(i + 1) % 4]) for i in range(4)])))
    return bd.loft(secs, ruled=False).solids()[0]


@memo
def lower_grille_front_trim_half(setback: float) -> bd.Solid:
    """Recess all vertical lower-grille ribs 2.25 mm behind the horizontal fin noses (OEM Starlet style)."""
    bow = load_bow_table()
    coeffs = fit_bow_curves(bow)
    xs = [-1.0, 0.0, 70.0, 140.0, 210.0, 280.0, 358.0]
    secs = []
    for x in xs:
        prof = bow_profile_at(bow, abs(x), coeffs=coeffs)
        y_fl = prof["y_front_lower"]
        y_far = y_fl - 20.0
        pln = bd.Plane.YZ.offset(x)
        # Cut cleanly past mid_fin's bullnose (y_fl + 2.25) from bottom sill to Z=-53.5,
        # then slope smoothly back under upper_floor (y_fl + setback + 2.25).
        # finish_grille_bucket_half then re-fuses a pristine unbroken mid_fin bullnose.
        pts = [
            (y_far, -76.0),
            (y_fl + 2.25, -76.0),
            (y_fl + 2.25, -53.50),
            (y_fl + setback + 2.25, -35.52),
            (y_fl + setback - 0.25, -33.20),
            (y_far, -33.20),
        ]
        pts3 = [pln.from_local_coords(p) for p in pts]
        secs.append(bd.Face(bd.Wire([bd.Line(pts3[i], pts3[(i + 1) % len(pts3)]) for i in range(len(pts3))])))
    return bd.loft(secs, ruled=False).solids()[0]


def _edge_adjacent_faces(solid: bd.Solid) -> dict[tuple[float, float, float, float], list[bd.Face]]:
    """Map each edge signature (center + length) to its adjacent faces for strict sharp-edge filtering."""
    adj: dict[tuple[float, float, float, float], list[bd.Face]] = {}
    for f in solid.faces():
        for e in f.edges():
            c = e.center()
            key = (round(c.X, 3), round(c.Y, 3), round(c.Z, 3), round(e.length, 3))
            adj.setdefault(key, []).append(f)
    return adj


def _edge_normals(adj: dict, e: bd.Edge) -> tuple[bd.Vector, bd.Vector] | None:
    """Return unit normals of the two adjacent faces at edge center, or None if not a 2-face edge."""
    c = e.center()
    key = (round(c.X, 3), round(c.Y, 3), round(c.Z, 3), round(e.length, 3))
    faces = adj.get(key)
    if not faces or len(faces) != 2:
        return None
    try:
        return faces[0].normal_at(c), faces[1].normal_at(c)
    except Exception:
        return None


@memo
def finish_grille_bucket_half(
    wall: float,
    bot_d: float,
    divider_w: float,
    rib_w: float,
    m6_d: float,
    setback: float,
    grille_r: float,
    rib_r: float,
) -> bd.Solid:
    """Trim the lower grille ribs/fin flush at both front and rear and add front/rear edge fillets."""
    bow = load_bow_table()
    coeffs = fit_bow_curves(bow)
    grille_half = build_grille_bucket_half(wall, divider_w, rib_w, m6_d, setback, grille_r, rib_r)

    # Level the G3 outer jamb face from X=78.5 back to X=78.0 (flush with the upper shoulder)
    # while preserving grille_wall's R=1.8 mm inner/outer corner fillets and tangent R=4.0 mm G3 corners.
    with bd.BuildSketch(bd.Plane.XY) as sk_jamb:
        with bd.BuildLine():
            bd.Polyline(
                (74.0, 15.0),
                (78.0, 15.0),
                (78.0, -3.5),
                (82.0, -3.5),
                (82.0, 20.0),
                (74.0, 20.0),
                close=True,
            )
        bd.make_face()
        v_j_outer = min(sk_jamb.vertices(), key=lambda v: (v.X - 78.0) ** 2 + (v.Y - (-3.5)) ** 2)
        v_j_inner = min(sk_jamb.vertices(), key=lambda v: (v.X - 78.0) ** 2 + (v.Y - 15.0) ** 2)
        bd.fillet([v_j_outer, v_j_inner], radius=1.8)
    jamb_stock = bd.extrude(sk_jamb.sketch, amount=67.5).translate((0.0, 0.0, -30.5))

    hw = divider_w / 2.0
    with bd.BuildSketch(bd.Plane.XZ) as sk_g3_clean:
        bd.Rectangle(78.0 - (hw + 0.5), 56.0, align=(bd.Align.MIN, bd.Align.MIN))
        bd.fillet(sk_g3_clean.vertices(), radius=4.0)
    cut_g3_clean = bd.extrude(sk_g3_clean.sketch.translate((hw + 0.5, 0.0, -25.0)), amount=60.0, both=True)
    jamb_patch = jamb_stock - cut_g3_clean
    grille_half = (grille_half + jamb_patch).solids()[0]

    grille_half = (
        grille_half
        - lower_grille_rear_trim_half(bot_d)
        - lower_grille_front_trim_half(setback)
    ).solids()[0]

    # Restore a 100% unbroken bullnose mid_fin leading edge across all vertical ribs
    # before filleting the recessed upper/lower vertical rib front edges.
    shelf_xs = [0.0, 70.0, 140.0, 210.0, 280.0, 354.0]
    clean_mid_fin = _bullnose_loft(
        shelf_xs,
        lambda x: bow_profile_at(bow, x, coeffs=coeffs)["y_front_lower"],
        -58.0,
        -53.5,
        lambda x: bow_profile_at(bow, x, coeffs=coeffs)["y_front_lower"] + 5.0,
    )
    grille_half = (grille_half + clean_mid_fin).solids()[0]

    # 1a. Fillet upper sloped front rib edges (R = 1.5 mm, matching lower rib front rounding).
    adj = _edge_adjacent_faces(grille_half)
    upper_front_edges = []
    for e in grille_half.edges():
        c = e.center()
        if c.X > 0.5 and -53.0 < c.Z < -36.0 and e.length > 2.0:
            ns = _edge_normals(adj, e)
            if ns and abs(ns[0].dot(ns[1])) < 0.85:
                if any(abs(n.X) > 0.95 for n in ns) and any(n.Y < -0.5 for n in ns):
                    upper_front_edges.append(e)
    n_before = len(grille_half.faces())
    grille_half = _safe_fillet(grille_half, 1.5, upper_front_edges)
    assert len(grille_half.faces()) > n_before, f"upper_front_edges fillet did not apply (edges={len(upper_front_edges)})"

    # 1b. Fillet lower front rib edges on all ribs (R = 1.5 mm, matching upper sloped front fillets).
    adj = _edge_adjacent_faces(grille_half)
    lower_front_edges = []
    for e in grille_half.edges():
        c = e.center()
        if c.X > 0.5 and -70.0 < c.Z < -58.2 and e.length > 2.0:
            ns = _edge_normals(adj, e)
            if ns and abs(ns[0].dot(ns[1])) < 0.85:
                if any(abs(n.X) > 0.95 for n in ns) and any(n.Y < -0.5 for n in ns):
                    lower_front_edges.append(e)
    n_before = len(grille_half.faces())
    grille_half = _safe_fillet(grille_half, 1.5, lower_front_edges)
    assert len(grille_half.faces()) > n_before, f"lower_front_edges fillet did not apply (edges={len(lower_front_edges)})"

    # 2. Fillet only the sharp rear edges on the vertical ribs and middle horizontal fin.
    adj = _edge_adjacent_faces(grille_half)
    rear_edges = []
    for e in grille_half.edges():
        c = e.center()
        if c.X > 0.5 and -70.5 < c.Z < -36.0 and e.length > 2.0:
            prof = bow_profile_at(bow, c.X, bot_d_base=bot_d, coeffs=coeffs)
            y_rear = prof["y_front_lower"] + prof["bot_depth"]
            if abs(c.Y - y_rear) < 0.8:
                ns = _edge_normals(adj, e)
                if ns and abs(ns[0].dot(ns[1])) < 0.85:
                    has_rear_cut = any(n.Y > 0.85 for n in ns)
                    has_rib_or_fin = any(abs(n.X) > 0.95 or abs(n.Z) > 0.95 for n in ns)
                    if has_rear_cut and has_rib_or_fin:
                        rear_edges.append(e)
    grille_half = _safe_fillet(grille_half, 1.0, rear_edges)
    # Trim buried vertical rib stubs at Z=-70.0 (embedded 1.2 mm inside outer_fascia's lower sill
    # but strictly clear of the sill bottom and bottom_rear_fillet_half so no sliver faces form at X=±251).
    rib_bot_cut = bd.Box(
        360.0, 80.0, 10.0, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MAX)
    ).translate((-1.0, -25.0, -70.0))
    grille_half = (grille_half - rib_bot_cut).solids()[0]
    return grille_half


def _wall_x_at(solid: bd.Solid, y: float, z: float, x_min: float = 325.0, x_max: float = 376.0, fallback: float = 358.0) -> float:
    """Return the exact inboard +X surface coordinate of solid along a horizontal ray at (y, z)."""
    ray = bd.Edge.make_line((x_min, y, z), (x_max, y, z))
    hit = solid & ray
    if hit is None:
        return fallback
    vs = hit.vertices()
    if not vs:
        return fallback
    return min(v.X for v in vs)


def _tangent_cove_face(
    pln: bd.Plane,
    u0: float,
    v0: float,
    u1: float,
    v1: float,
    r: float,
    anchor_u: float = 5.5,
    anchor_v: float = 1.8,
) -> bd.Face:
    """Build a 2D concave fillet face of exact radius r tangent to v=0 and the line (u0,v0)->(u1,v1)."""
    du, dv = u1 - u0, v1 - v0
    seg_len = math.hypot(du, dv)
    n2_u, n2_v = -dv / seg_len, du / seg_len
    u_corner = u0 - v0 * (du / dv)
    s = r * (1.0 - n2_v) * seg_len / dv
    cu = u_corner + r * n2_u + s * (du / seg_len)
    cv = r
    p1 = (cu, 0.0)
    p2 = (cu - r * n2_u, cv - r * n2_v)
    bu, bv = -n2_u, -(1.0 + n2_v)
    bl = math.hypot(bu, bv)
    pm = (cu + r * bu / bl, cv + r * bv / bl)
    u_out = max(u_corner, p2[0]) + anchor_u
    with bd.BuildSketch(pln) as sk:
        with bd.BuildLine():
            bd.Polyline(p1, (p1[0], -anchor_v), (u_out, -anchor_v), (u_out, p2[1]), p2)
            bd.ThreePointArc(p2, pm, p1)
        bd.make_face()
    return sk.sketch.faces()[0]


@memo
def grille_with_cheek_half(
    wall: float,
    bot_d: float,
    divider_w: float,
    rib_w: float,
    m6_d: float,
    setback: float,
    grille_r: float,
    rib_r: float,
) -> bd.Solid:
    """Fuse +X grille bucket with cheek close and add uniform surface-matched R=2.0 mm concave coves."""
    grille_half = finish_grille_bucket_half(
        wall, bot_d, divider_w, rib_w, m6_d, setback, grille_r, rib_r
    )
    cheek_r = build_grille_cheek_close_half(1.0)
    combined = (grille_half + cheek_r).solids()[0]
    r = 2.0

    # 1. Top upper_shelf underside seam (Z = 37.0): uniform R=2.0 mm following exact cheek_r X(Y).
    secs_top = []
    for y in (-16.0, -14.5, -13.0, -11.5, -9.0, -4.0, 2.0, 10.0, 15.5, 18.5):
        yq = min(y, 10.0)
        u0 = _wall_x_at(cheek_r, yq, 36.85) + 0.03
        u1 = _wall_x_at(cheek_r, yq, 35.0) + 0.03
        z_top = 37.0 if y >= -14.5 else 37.0 + 0.6 * ((-14.5 - y) / 1.5)
        pln = bd.Plane(origin=(0.0, y, z_top), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
        secs_top.append(_tangent_cove_face(pln, u0, 0.15, u1, 2.0, r))
    cove_top = bd.loft(secs_top, ruled=True).solids()[0]

    # 2. Rear vertical grille_wall seam (Y = 17.5, Z = -21.0 .. 37.5): uniform R=2.0 mm along flat cheek side wall.
    secs_rear = []
    rear_zs = [-21.0 + i * (58.5 / 16.0) for i in range(17)]
    for z in rear_zs:
        xw = _wall_x_at(cheek_r, 10.0, z) + 0.05
        pln = bd.Plane(origin=(0.0, 17.55, z), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, -1.0))
        secs_rear.append(_tangent_cove_face(pln, xw, 0.15, xw, 2.0, r))
    cove_rear = bd.loft(secs_rear, ruled=True).solids()[0]
    assert cove_rear.volume > 50.0, f"cove_rear collapsed: vol={cove_rear.volume}"

    # 3. Continuous lower_step perimeter cove: top (Z=-20.5, Y=18.5..4.5) -> R=1.5 mm front-top arc -> front (Y=3.0, Z=-22.0..-31.0).
    step_pts = [(y, -20.5, 0.0, 1.0) for y in (18.5, 15.5, 12.0, 8.5, 6.0, 4.5)]
    for deg in range(100, 180, 10):
        rad = math.radians(deg)
        ny, nz = math.cos(rad), math.sin(rad)
        step_pts.append((4.5 + 1.5 * ny, -22.0 + 1.5 * nz, ny, nz))
    for z in (-22.0, -24.5, -27.5, -31.0):
        step_pts.append((3.0, z, -1.0, 0.0))

    secs_step = []
    for yp, zp, ny, nz in step_pts:
        yq0 = min(yp + 0.15 * ny, 10.0) if nz > 0.9 else yp + 0.15 * ny
        yq1 = min(yp + 2.0 * ny, 10.0) if nz > 0.9 else yp + 2.0 * ny
        u0 = _wall_x_at(cheek_r, yq0, zp + 0.15 * nz) + 0.03
        u1 = _wall_x_at(cheek_r, yq1, zp + 2.0 * nz) + 0.03
        pln = bd.Plane(origin=(0.0, yp, zp), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -nz, ny))
        secs_step.append(_tangent_cove_face(pln, u0, 0.15, u1, 2.0, r, anchor_v=1.2))
    cove_step = bd.loft(secs_step, ruled=True).solids()[0]

    for name, cove in (("cove_top", cove_top), ("cove_rear", cove_rear), ("cove_step", cove_step)):
        prev_vol = combined.volume
        solids = (combined + cove).solids()
        assert len(solids) == 1 and solids[0].volume > prev_vol + 5.0, (
            f"{name} fuse failed: n={len(solids)}, prev={prev_vol:.1f}"
        )
        combined = solids[0]
    assert combined.is_valid, "grille_with_cheek_half failed validity after cove fusion"
    return combined


@model
def starlet_frame_master():
    """Phase 2C continuous full-span parametric B-Rep master of the Starlet foglight frame."""
    outer_full = build_outer_frame_full(WALL_THICKNESS, TOP_RAIL_DEPTH, BOT_SILL_DEPTH, BEZEL_FILLET)
    grille_half = grille_with_cheek_half(
        WALL_THICKNESS, BOT_SILL_DEPTH, CENTER_DIVIDER_W, LOWER_RIB_W, M6_BORE_D, UPPER_GRILLE_SETBACK, GRILLE_FILLET, RIB_FILLET
    )
    top_tabs_half = build_top_tabs_half(TAB_THICKNESS, INNER_TAB_BORE_D)
    lower_brackets_half = build_lower_brackets_half()

    grille_left = bd.mirror(grille_half, bd.Plane.YZ)
    sym_feats_r = top_tabs_half + lower_brackets_half
    sym_feats_l = [bd.mirror(f, bd.Plane.YZ) for f in sym_feats_r]

    center_up_tab, center_lo_tab = build_center_asymmetric_tabs(TAB_THICKNESS)
    full = (outer_full + grille_half + grille_left).solids()[0]
    for feat in sym_feats_r + sym_feats_l + [center_up_tab]:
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
    # Extend only the thin floor with a contoured bridge matching cheek_r -> sill.
    lip_stock = lower_lip_bridge()
    full = full + lip_stock + bd.mirror(lip_stock, bd.Plane.YZ)
    full = full - [hollow_r, hollow_l]
    full = full - [edge_trim, bd.mirror(edge_trim, bd.Plane.YZ)]
    under_cut = underside_level_cut()
    full = full - [under_cut, bd.mirror(under_cut, bd.Plane.YZ)]
    bot_fillet = bottom_rear_fillet_half(TOP_RAIL_DEPTH, BOT_SILL_DEPTH, 0.80)
    full = full - bot_fillet
    full = full - bd.mirror(bot_fillet, bd.Plane.YZ)
    full = full + center_lo_tab
    extension = flush_cheek_stock() - hollow_r
    extension = extension - lamp_opening_cutter_right()
    full = full + extension + bd.mirror(extension, bd.Plane.YZ)
    for rib in build_rear_support_ribs_half(1.0) + build_rear_support_ribs_half(-1.0):
        full = full + rib

    # Phase 2CC keeps the lower sill solid above the new relief.
    pockets = lamp_rail_pockets()[:4] + upper_corner_pockets()
    full = full - pockets - [bd.mirror(p, bd.Plane.YZ) for p in pockets]
    backing, hood_trim = hood_tools()
    full = (full + backing) - hood_trim
    finish = rear_land_finish()
    full = full - [finish, bd.mirror(finish, bd.Plane.YZ)]
    relief = lower_recess()
    full = full - [relief, bd.mirror(relief, bd.Plane.YZ)]
    full_solids = full.solids()
    assert len(full_solids) == 1, (
        f"Expected 1 solid after full fuse, got {len(full_solids)}: "
        + str([(round(s.volume, 3), tuple(s.bounding_box().min), tuple(s.bounding_box().max)) for s in full_solids])
    )
    part = full_solids[0]
    assert part.is_valid, "Phase 2C solid failed OCCT validity check"
    part.label = "starlet_foglight_frame"
    part.material = plastics.asa(process=fdm(layer_height_mm=0.2))
    part.color = "#8b95a2"
    return part


if __name__ == "__main__":
    starlet_frame_master()
