"""OEM rear-end hollowing (inner headlamp cheek pocket) and rear stiffening ribs."""

from __future__ import annotations

import build123d as bd
from cad.build123d import memo

from lib.datums import bow_profile_at, fit_bow_curves, load_bow_table, z_top_at


@memo
def build_rear_cheek_hollow_cutter_half(side: float = 1.0) -> bd.Solid:
    """Loft a smooth rear (+Y) hollowing pocket cutter for the inner headlamp cheek with a continuous upper return."""
    if side < 0:
        return bd.mirror(build_rear_cheek_hollow_cutter_half(1.0), bd.Plane.YZ)

    # Keep the inside wall flush with the ramp and the rounded rear panel.
    # Stations: (z, x_in, x_out, y_front_in, y_front_out)
    # The lower pocket keeps its original wall offsets
    # and stays strictly outboard of grille_wall / M6 stud bores (|X| <= 348) above Z = -36.
    stations = [
        (-62.0, 352.75, 386.0, -33.6, -30.9),
        (-52.0, 352.75, 384.0, -36.4, -33.9),
        (-44.0, 352.75, 378.0, -38.1, -36.2),
        (-35.0, 352.75, 375.5, -38.5, -36.9),
        (-22.0, 352.75, 376.5, -36.5, -34.7),
        (-8.0,  352.75, 379.5, -31.4, -29.4),
        (6.0,   352.75, 383.5, -24.5, -22.2),
        (20.0,  352.75, 388.0, -17.1, -14.4),
        (34.0,  352.75, 392.5, -12.1,  -9.0),
        (46.0,  352.75, 397.0,  -8.1,  -4.5),
        (56.0,  352.75, 402.0,  -3.9,   0.2),
        (62.0,  352.75, 405.0,  -1.4,   3.0),
        # Start the replacement loft inside the horizontal web. A single
        # rounded section follows the lamp curve up to the upright rib.
        (20.0, 352.75, 388.0, -17.1, -14.4),
        (34.0, 352.75, 392.5, -12.1, -9.0),
        (44.0, 352.75, 396.7, -8.8, -5.1),
        (52.0, 352.75, 401.5, -5.6, -1.3),
        (58.0, 352.75, 407.3, -3.1, 1.8),
        (64.0, 352.75, 415.8, -0.7, 5.0),
        (71.0, 352.75, 425.0, 1.6, 8.6),
        (78.5, 352.75, 433.0, 4.2, 12.4),
        (80.5, 352.75, 435.0, 4.9, 13.4),
    ]
    y_rear = 45.0
    secs = []
    for z, xi, xo, yfi, yfo in stations:
        pts = [(xi, y_rear), (xi, yfi), (xo, yfo), (xo, y_rear)]
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            with bd.BuildLine():
                bd.Polyline(*pts, close=True)
            bd.make_face()
            bd.fillet(min(sk.vertices(), key=lambda v: (v.X - xi) ** 2 + (v.Y - yfi) ** 2), radius=4.0)
            bd.fillet(min(sk.vertices(), key=lambda v: (v.X - xo) ** 2 + (v.Y - yfo) ** 2), radius=4.0)
        secs.append(sk.sketch.faces()[0])

    # Reuse the original lower loft without perturbing its stations.
    lower = bd.loft(secs[:12], ruled=False).split(bd.Plane.XY.offset(20), keep=bd.Keep.BOTTOM)
    upper = bd.loft(secs[12:-1], ruled=False) + bd.loft(secs[-2:], ruled=True)
    # Retain the upper stations exactly. Below the web the scan flares
    # toward the grille and turns into a thin, open lower return.
    lower = lower.split(bd.Plane.XY.offset(-22), keep=bd.Keep.TOP)
    floor_sections = []
    for z, xi, xo, yi, yo in [
        (-68.2, 340.0, 383.0, -31.6, -29.6),
        (-63, 340.2, 385.0, -33.2, -31.4),
        (-58, 340.7, 384.5, -35.3, -34.4),
        (-52, 341.4, 381.0, -37.0, -36.5),
        (-45, 342.6, 377.8, -38.4, -37.7),
        (-38, 345.5, 375.8, -39.0, -38.7),
        (-31, 350.0, 375.4, -38.8, -38.1),
        (-26, 352.2, 375.9, -37.5, -36.3),
        (-22, 352.75, 376.5, -36.5, -34.7)]:
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            bd.Polygon((xi,45), (xi,yi), (xo,yo), (xo,45), align=None)
            bd.fillet([v for v in sk.vertices() if v.Y < 0], radius=4)
        floor_sections.append(sk.sketch.faces()[0])
    bowl = bd.loft(floor_sections)
    bottom = [e for e in bowl.edges() if abs(e.center().Z + 68.2)<.001
              and e.center().Y < 40]
    bowl = bd.fillet(bottom, radius=3.5)
    pocket = lower + upper + bowl
    assert len(pocket.solids()) == 1 and pocket.is_valid
    return pocket.solids()[0]


@memo
def build_rear_shelf_blend_half(side: float = 1.0) -> tuple[list[bd.Solid], list[bd.Solid]]:
    """Build flush rear-shelf fillers and one continuous full-span swept R=3.8 mm top-rear fillet + R=1.8 mm flush overhang trims."""
    if side < 0:
        fills_r, cuts_r = build_rear_shelf_blend_half(1.0)
        return (
            [bd.mirror(f, bd.Plane.YZ) for f in fills_r],
            [bd.mirror(c, bd.Plane.YZ) for c in cuts_r if c.center().X > 10.0],
        )

    fillers: list[bd.Solid] = []
    cutters: list[bd.Solid] = []

    # 1. Outer + diagonal ramp filler (X = 113.5..354.0, Z = 37.5..42.0):
    # Closes the stair-step between upper_shelf and grille_wall including the (113.5, 13.4)->(120.5, 22.5) diagonal step.
    with bd.BuildSketch(bd.Plane.XY) as sk_fill:
        with bd.BuildLine():
            bd.Polyline(
                (113.5, 10.0),
                (113.5, 13.4),
                (120.5, 22.5),
                (354.0, 22.5),
                (354.0, 17.5),
                (120.5, 17.5),
                (113.5, 10.0),
                close=True,
            )
        bd.make_face()
        v_step = [v for v in sk_fill.vertices() if 112.0 < v.X < 122.0 and v.Y > 12.0]
        bd.fillet(v_step, radius=1.8)
    fillers.append(bd.extrude(sk_fill.sketch, amount=4.5).translate((0.0, 0.0, 37.5)).solids()[0])

    # 2. Full-span center + M6-strip rear overhang trim (built once for side > 0, X = -120.5..+120.5):
    # Follows grille_wall's exact R=1.8 mm filleted rear contour (+0.05 mm offset to avoid coplanar subtraction)
    # so zero sliver remains at |X| = 84.5 or |X| = 113.5..120.5 at either top or bottom.
    with bd.BuildSketch(bd.Plane.XY) as sk_trim:
        with bd.BuildLine():
            bd.Polyline(
                (-120.5, 26.0),
                (-120.5, 22.55),
                (-113.5, 13.45),
                (-84.55, 13.45),
                (-84.55, 20.05),
                (84.55, 20.05),
                (84.55, 13.45),
                (113.5, 13.45),
                (120.5, 22.55),
                (120.5, 26.0),
                close=True,
            )
        bd.make_face()
        v_inner = [v for v in sk_trim.vertices() if v.Y < 24.0]
        bd.fillet(v_inner, radius=1.8)
    cutters.append(bd.extrude(sk_trim.sketch, amount=7.5).translate((0.0, 0.0, 36.0)).solids()[0])
    cutters.append(bd.extrude(sk_trim.sketch, amount=8.0).translate((0.0, 0.0, -37.0)).solids()[0])

    # 3. Center dual-window R=3.8 mm top-rear fillet cutter (X = -84.55..+84.55, built once for side > 0):
    # Meets the full-span sk_trim boundary at |X|=84.55 cleanly with zero sliver.
    r = 3.8
    yc_c, zc_c = 20.05 - r, 42.0 - r
    with bd.BuildSketch(bd.Plane.YZ.offset(-84.55)) as sk_c:
        with bd.BuildLine():
            bd.Line((yc_c, 42.0), (26.0, 44.0))
            bd.Line((26.0, 44.0), (26.0, zc_c))
            bd.Line((26.0, zc_c), (20.05, zc_c))
            bd.CenterArc((yc_c, zc_c), r, 0.0, 90.0)
        bd.make_face()
    cutters.append(bd.extrude(sk_c.sketch, amount=169.1).solids()[0])

    # 4. Continuous swept R=3.8 mm top-rear fillet along M6 strip + diagonal step + outer wall (X = 84.55..340.0):
    # Path corner radius (4.2 mm) > r (3.8 mm) guarantees zero self-intersection.
    with bd.BuildLine() as path_ln:
        bd.Polyline((84.55, 13.45, 42.0), (113.5, 13.45, 42.0), (120.5, 22.5, 42.0), (340.0, 22.5, 42.0))
        bd.fillet(path_ln.vertices()[1:-1], radius=4.2)
    path_wire = path_ln.wire()
    pln_sw = bd.Plane(origin=(84.55, 13.45, 42.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    with bd.BuildSketch(pln_sw) as sk_sw:
        with bd.BuildLine():
            bd.Line((-r, 0.0), (2.5, 1.5))
            bd.Line((2.5, 1.5), (2.5, -r))
            bd.Line((2.5, -r), (0.0, -r))
            bd.CenterArc((-r, -r), r, 0.0, 90.0)
        bd.make_face()
    swept_cut = bd.sweep(sk_sw.sketch.faces()[0], path=path_wire).solids()[0]
    cutters.append(swept_cut)

    return fillers, cutters


@memo
def build_rear_support_ribs_half(side: float = 1.0, rib_t: float = 3.2) -> list[bd.Solid]:
    """Build OEM upper-brow vertical trough stiffening ribs and inner-cheek horizontal pocket ribs."""
    if side < 0:
        return [
            bd.mirror(r, bd.Plane.YZ)
            for r in build_rear_support_ribs_half(1.0, rib_t)
            if r.center().X > 1.0
        ]

    bow = load_bow_table()
    coeffs = fit_bow_curves(bow)
    ribs: list[bd.Solid] = []

    # 1. Upper-brow vertical stiffening ribs along the rear trough (Z = 40..z_top-3.5).
    # Scan-measured symmetric stations: X = 0 (built once for side > 0) and |X| = 42, 82, 129, 173, 218, 263, 312.
    rib_xs = [0.0, 42.0, 82.0, 129.0, 173.0, 218.0, 263.0, 312.0]
    for rx in rib_xs:
        prof = bow_profile_at(bow, rx, coeffs=coeffs)
        y_fu = prof["y_front_upper"]
        y_ft = prof["y_front_top"]
        z_t = z_top_at(rx)
        # OEM-style L-gusset rib hugging the inner brow wall and running cleanly to the shelf fillet tangent.
        y_shelf_end = 18.0 if rx >= 120.0 else 15.5
        pts = [
            (y_fu + 3.5, 39.5),
            (y_shelf_end, 39.5),
            (y_shelf_end, 44.5),
            (y_fu + 14.0, 56.0),
            (y_ft + 18.0, z_t - 10.0),
            (y_ft + 18.0, z_t - 3.5),
            (y_ft + 3.5, z_t - 3.5),
        ]
        pln = bd.Plane.YZ.offset(rx - rib_t / 2.0)
        with bd.BuildSketch(pln) as sk:
            with bd.BuildLine():
                bd.Polyline(*pts, close=True)
            bd.make_face()
        rib = bd.extrude(sk.sketch, amount=rib_t).solids()[0]
        ribs.append(rib)

    # 2. Inner-cheek horizontal stiffening ribs spanning the hollowed cheek pocket.
    # Stations: (z_center, x_in, x_out, y_front, y_rear)
    cheek_ribs = [

        (-8.0,  350.0, 384.0, -33.5, 22.5),
        (20.0,  350.0, 393.0, -19.0, 22.5),
    ]
    for zc, xi, xo, yf, yr in cheek_ribs:
        box = bd.Box(
            xo - xi,
            yr - yf,
            rib_t,
            align=(bd.Align.MIN, bd.Align.MIN, bd.Align.CENTER),
        ).translate((xi, yf, zc))
        ribs.append(box)

    # Brace the mounting tab from the front skin with open bays between ribs.
    for x, root in ((368, -7.0), (399, -3.5)):
        with bd.BuildSketch(bd.Plane.YZ.offset(x - rib_t / 2)) as gusset:
            with bd.BuildLine():
                bd.Polyline((root - 1, 49), (root, 49), (22.5, 78.5),
                            (22.5, 81.4), (root + 12, 81.4), close=True)
            bd.make_face()
        ribs.append(bd.extrude(gusset.sketch, amount=rib_t).solids()[0])
    return ribs


@memo
def rear_panel_finish() -> tuple[bd.Solid, bd.Solid]:
    """Extend the shelf into the cheek before hollowing and roll the exposed rear edges."""
    # Overlap the existing shelf and carry its top plane to the cheek wall.
    patch = bd.Box(5, 11, 3).translate((354.5, -9, 40.5))
    # Bridge the thin brow to the thicker cheek inside the upper trough.
    # The existing pocket cutter finishes the outboard end of this land.
    sections = []
    for z, rear_y in [(41, -9.5), (42, -9.15), (52, -5.2),
                      (65, 0.05), (75, 3.38), (79.4, 5.0)]:
        base = -11.98 + .419*(z-42)
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            with bd.BuildLine():
                bd.Polyline((336, base-4), (359, base-2), (359, rear_y+1.1))
                bd.Bezier((359, rear_y+1.1), (353, rear_y+.65),
                          (348, base-1.2), (336, base-2.55))
                bd.Line((336, base-2.55), (336, base-4))
            bd.make_face()
        sections.append(sk.sketch.faces()[0])
    patch = patch + bd.loft(sections)
    # Round the panel outline first to keep the rear roll free of a spherical pole.
    # The cutter only reaches the outer 2 mm of the 5 mm panel.
    envelope = bd.Box(239.75, 42, 77.5).translate((232.875, 1.5, 3.25))
    corner = bd.Vector(352.75, 22.5, -35.5)
    edges = [e for e in envelope.edges() if any(
        (v.center() - corner).length < 1e-5 for v in e.vertices())]
    rounded = bd.fillet([e for e in edges if abs(e.center().Y - 22.5) > 1], radius=2.5)
    # Follow the shelf roll around the top corner with the same side radius.
    top = [e for e in rounded.edges() if abs(e.center().Y - 22.5) < 0.01
           and abs(e.center().Z - 42) < 0.01]
    rounded = bd.fillet(top, radius=3.8)
    rear = [e for e in rounded.edges() if abs(e.center().Y - 22.5) < 0.01
            and abs(e.center().X - 352.75) < 0.01 and e.length > 67]
    rounded = bd.fillet(rear, radius=2.2)
    # Keep the bottom cut behind the fins.
    region = bd.Box(242, 7, 80).translate((236, 21, 2.5))
    side = bd.Box(6, 16, 79).translate((354, 16.5, 3.0))
    region = region + side
    trim = (region - rounded).solids()[0]
    lead = [e for e in trim.edges() if abs(e.center().X - 352.75) < 0.01
            and abs(e.center().Y - 8.5) < 0.01 and e.length > 67]
    trim = bd.fillet(lead, radius=4.0)
    # Round both ends of the cap cutter into the recessed cheek.
    cap = bd.Box(22, 30, 22).translate((346, 9.5, 31)) - rounded
    ends = [e for e in cap.edges() if abs(e.center().X - 352.75) < 0.01
            and (abs(e.center().Y + 5.5) < 0.01 or abs(e.center().Z - 20) < 0.01)]
    cap = bd.fillet(ends, radius=1.5)
    trim = trim + cap
    return patch.solids()[0], trim.solids()[0]


@memo
def lower_cheek_ramp() -> bd.Solid:
    """Support the rear shelf from the cheek with a 0.8 mm rise in Y per mm of Z."""
    with bd.BuildSketch(bd.Plane.YZ.offset(341.5)) as profile:
        with bd.BuildLine():
            bd.Polyline((1, -60), (6, -60), (9, -52), (10.4, -49), (22.5, -33.875), (22.5, -31),
                        (1, -31), close=True)
        bd.make_face()
        bd.fillet([v for v in profile.vertices() if abs(v.Y + 33.875) < 0.01], radius=3)
    wedge = bd.extrude(profile.sketch, amount=11.25).solids()[0]
    # Carry the panel radius around the tangent crest and down the slope.
    outer = [e for e in wedge.edges() if abs(e.center().X - 352.75) < 0.001
             and abs(e.center().Y - 22.5) < 0.001]
    return bd.fillet(outer, radius=2).solids()[0]


@memo
def sill_transition_trim() -> bd.Solid:
    # Straight sill land with a tangent chamfer into the centre rail.
    # Clear the pocket floor radius and stop short of the X=384 bracket.
    with bd.BuildSketch(bd.Plane.XY.offset(-74)) as sk:
        with bd.BuildLine():
            bd.Polyline((338, 4.65), (345, 4.4), (358, -2.85),
                        (383.5, 0.35), (383.5, 15), (338, 15), close=True)
        bd.make_face()
        bd.fillet([v for v in sk.vertices() if 344 < v.X < 359], radius=10)
    # Continue the ramp plane through the old shelf. A round on the cutting
    # tool gives a tangent transition from the sill into the inclined web.
    tool = bd.extrude(sk.sketch, amount=25).solids()[0]
    with bd.BuildSketch(bd.Plane.YZ.offset(330)) as slope:
        with bd.BuildLine():
            bd.Polyline((-9.6, -74), (10.4, -49), (18, -49), (18, -74), close=True)
        bd.make_face()
    clipped = (tool & bd.extrude(slope.sketch, amount=60)).solids()[0]
    join = [e for e in clipped.edges() if 350 < e.center().X < 354
            and -63 < e.center().Z < -57 and e.length > 6]
    assert len(join) == 1, [(e.center(), e.length) for e in clipped.edges()]
    return bd.fillet(join, radius=5).solids()[0]


@memo
def sill_lower_roll() -> bd.Solid:
    """Sweep the underside round along the sill, running out inside the existing rolls."""
    with bd.BuildLine() as path:
        bd.Polyline((336, 7, -72.25), (341, 4.55, -72.25), (345, 4.4, -72.25),
                    (358, -2.85, -72.25), (375, -0.7166666667, -72.25),
                    (383.5, 1.75, -72.25))
        bd.fillet([v for v in path.vertices() if 344 < v.X < 359], radius=10)
        bd.fillet([v for v in path.vertices() if v.X > 374 and v.X < 376], radius=20)
        bd.fillet([v for v in path.vertices() if abs(v.X-341)<0.01], radius=6)
    wire = path.wire()
    tangent = wire.tangent_at(0)
    plane = bd.Plane(origin=wire.position_at(0), x_dir=(-tangent.Y, tangent.X, 0), z_dir=tangent)
    with bd.BuildSketch(plane) as section:
        with bd.BuildLine():
            bd.CenterArc((-3.2, 3.2), 3.2, -90, 90)
            bd.Polyline((0, 3.2), (3, 3.2), (3, -2), (-3.2, -2), (-3.2, 0))
        bd.make_face()
    return bd.sweep(section.sketch.faces()[0], path=wire).solids()[0]


@memo
def ramp_round_runout() -> bd.Solid:
    """Continue the R2 slope edge past the sill cut, easing out before the floor."""
    # Sections normal to the slope keep both tangencies as the radius fades.
    direction = bd.Vector(0, -0.8, -1).normalized()
    start = bd.Vector(352.75, 16, -42)
    def section(origin, r):
        plane = bd.Plane(origin=origin, x_dir=(1, 0, 0), z_dir=-direction)
        with bd.BuildSketch(plane) as profile:
            with bd.BuildLine():
                bd.CenterArc((-r, -r), r, 0, 90)
                bd.Polyline((-r, 0), (-r, r), (r, r), (r, -r), (0, -r))
            bd.make_face()
        return profile.sketch.faces()[0]

    bend = start + direction * 10
    straight = bd.extrude(section(start, 2), amount=-10)
    # Move the tool clear before it closes to avoid a degenerate mesh pole.
    outward = bd.Vector(0, 1, -0.8).normalized()
    profiles = [section(bend + direction * (10 * t) + outward * (0.65 * t**8),
                        2 - 1.75 * t**2)
                for t in (0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1)]
    fade = bd.loft(profiles)
    return (straight + fade).solids()[0]


@memo
def brow_skin_trim():
    """Shave the rear ridge into a tangent transition under the brow roof."""
    # Match the grille draft at the start and the cheek floor at the end.
    # Run to the pocket ceiling so the old patch leaves no horizontal lip.
    sections = []
    for z, cheek in [(42, -8.49), (46, -6.98), (52, -4.52), (58, -2.00),
                     (65, .77), (70, 2.47), (74, 3.74), (76, 4.42), (78.5, 5.45), (80, 6.1)]:
        grille = -13.73 + .4206*(z-42)
        lead = grille + .22 + .105*max(0, z-75)**2
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            with bd.BuildLine():
                bd.Bezier((340, lead), (354, grille+1.38 + .085*max(0, z-75)**2),
                          (359, cheek-.80), (365, cheek+.09))
                bd.Polyline((365, cheek+.09), (365, 32), (340, 32), (340, lead))
            bd.make_face()
        sections.append(sk.sketch.faces()[0])
    tool = (bd.loft(sections) - cheek_roof_trim()).solids()[0]
    edge = [e for e in tool.edges() if e.center().Z > 78.6 and
            e.center().Y < 8 and e.length > 23 and abs(e.center().X-352)<5]
    assert len(edge) == 1
    return bd.fillet(edge, radius=0.8).solids()[0]


@memo
def cheek_roof_trim():
    """Continue the grille arch through the cheek up to the first upright."""
    sections = []
    for x in (335, 354, 370, 390, 405, 440):
        # Cross the existing underside gradually before the old X354 seam.
        roof = z_top_at(x) - 5 + .003*(x-351)
        with bd.BuildSketch(bd.Plane.YZ.offset(x)) as sk:
            bd.Polygon((-30,roof), (50,roof), (50,90), (-30,90), align=None)
        sections.append(sk.sketch.faces()[0])
    return bd.loft(sections).solids()[0]

@memo
def lower_lip_relief():
    """Run the grille end into the native lamp sill, retaining its rear face."""
    # Ease into the native sill just inboard of the mounting root.
    sections = []
    for x, y, bottom in [(338,4.7,-72.1), (341,4.46,-71.93),
                          (346,3.82,-71.89), (352,2.63,-71.88),
                          (360,1.05,-71.92), (368,.03,-72.02),
                          (374,-.22,-72.07), (378,-.19,-72.10),
                          (381,-.032,-72.15), (383,.22,-72.24)]:
        with bd.BuildSketch(bd.Plane.YZ.offset(x)) as sk:
            with bd.BuildLine():
                bd.CenterArc((y-1.8,bottom+1.8), 1.8, -90, 90)
                bd.Polyline((y,bottom+1.8), (y,-61), (14,-61),
                            (14,-76), (-9,-76), (-9,bottom-.18))
                bd.Bezier((-9,bottom-.18), (-8,bottom-.04),
                          (-7,bottom), (-6,bottom))
                bd.Line((-6,bottom), (y-1.8,bottom))
            bd.make_face()
        sections.append(sk.sketch.faces()[0])
    return bd.loft(sections).solids()[0]
