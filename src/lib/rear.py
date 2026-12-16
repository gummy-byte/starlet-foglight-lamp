"""OEM rear-end hollowing (inner headlamp cheek pocket) and rear stiffening ribs."""

from __future__ import annotations

import build123d as bd
from cad.build123d import memo

from lib.datums import bow_profile_at, fit_bow_curves, load_bow_table, z_top_at


@memo
def build_rear_cheek_hollow_cutter_half(side: float = 1.0) -> bd.Solid:
    """Loft a smooth rear (+Y) hollowing pocket cutter for the inner headlamp cheek with >=6 mm remaining walls."""
    if side < 0:
        return bd.mirror(build_rear_cheek_hollow_cutter_half(1.0), bd.Plane.YZ)

    # Stations: (z, x_in, x_out, y_front_in, y_front_out)
    # Maintains >= 6.0 mm front wall, >= 6.0 mm lamp-opening wall, >= 6.5 mm grille-side wall,
    # and stays strictly outboard of grille_wall / M6 stud bores (|X| <= 348) above Z = -36.
    stations = [
        (-62.0, 345.0, 386.0, -33.6, -30.9),
        (-52.0, 346.0, 384.0, -36.4, -33.9),
        (-44.0, 348.5, 378.0, -38.1, -36.2),
        (-35.0, 353.0, 375.5, -38.5, -36.9),
        (-22.0, 353.0, 376.5, -36.5, -34.7),
        (-8.0,  353.0, 379.5, -31.4, -29.4),
        (6.0,   353.0, 383.5, -24.5, -22.2),
        (20.0,  353.0, 388.0, -17.1, -14.4),
        (34.0,  353.0, 392.5, -12.1,  -9.0),
        (46.0,  353.0, 397.0,  -8.1,  -4.5),
        (56.0,  353.0, 402.0,  -3.9,   0.2),
        (62.0,  353.0, 405.0,  -1.4,   3.0),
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

    solids = bd.loft(secs, ruled=False).solids()
    assert len(solids) == 1 and solids[0].is_valid, "Failed to loft rear cheek hollow cutter"
    return solids[0]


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

    # 4. Continuous swept R=3.8 mm top-rear fillet along M6 strip + diagonal step + outer wall (X = 84.55..355.0):
    # Path corner radius (4.2 mm) > r (3.8 mm) guarantees zero self-intersection.
    with bd.BuildLine() as path_ln:
        bd.Polyline((84.55, 13.45, 42.0), (113.5, 13.45, 42.0), (120.5, 22.55, 42.0), (355.0, 22.55, 42.0))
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
        (-36.0, 350.0, 381.0, -40.5, -2.0),
        (-8.0,  350.0, 384.0, -33.5,  8.0),
        (20.0,  350.0, 393.0, -19.0, 12.0),
    ]
    for zc, xi, xo, yf, yr in cheek_ribs:
        box = bd.Box(
            xo - xi,
            yr - yf,
            rib_t,
            align=(bd.Align.MIN, bd.Align.MIN, bd.Align.CENTER),
        ).translate((xi, yf, zc))
        ribs.append(box)

    return ribs
