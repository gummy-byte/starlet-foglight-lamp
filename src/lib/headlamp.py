"""Sculpted headlamp inner shroud, slim swept outer vertical pillar, and true opening cutter."""

from __future__ import annotations

import math

import build123d as bd
from cad.build123d import memo

from lib.rear import underside_z_at


def outer_fascia_pre_trim_right() -> bd.Solid:
    """Pre-trim outer fascia thin lower sill (X>=380, Z<=-45) and outer tail (X>=632) before fusing solid surround."""
    lower_trim = bd.Box(
        280.0, 220.0, 52.0, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MAX)
    ).translate((380.0, 0.0, -45.0))
    outer_end = bd.Box(
        28.0, 220.0, 175.0, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.CENTER)
    ).translate((632.0, 0.0, 7.5))
    return (lower_trim + outer_end).solids()[0]


def lamp_opening_cutter_right() -> bd.Solid:
    """Create the smooth 2-part G1-tangent XZ headlamp opening cutter (X=382..643.5) so upper and lower rims fillet independently."""
    upper_pts = [
        (643.5, 10.0),
        (643.5, 20.0),
        (642.8, 48.0),
        (641.0, 68.5),
        (636.0, 76.2),
        (628.0, 77.9),
        (585.0, 75.9),
        (525.0, 73.6),
        (468.0, 70.9),
        (442.0, 68.8),
        (425.0, 63.5),
        (413.0, 55.0),
        (404.0, 42.5),
        (396.0, 24.0),
        (388.0, 0.0),
        (383.5, -20.0),
    ]
    lower_pts = [
        (383.5, -20.0),
        (382.2, -35.0),
        (385.0, -46.0),
        (395.0, -55.5),
        (414.0, -58.4),
        (455.0, -58.2),
        (520.0, -56.6),
        (580.0, -54.1),
        (626.0, -51.6),
        (638.0, -50.6),
        (643.5, -43.0),
        (643.5, -12.0),
        (643.5, 10.0),
    ]
    pln = bd.Plane.XZ.offset(-110.0)
    with bd.BuildSketch(pln) as sk:
        with bd.BuildLine():
            bd.Spline(*upper_pts, tangents=((0.0, 1.0), (-0.15, -0.99)))
            bd.Spline(*lower_pts, tangents=((-0.15, -0.99), (0.0, 1.0)))
        bd.make_face()
    return bd.extrude(sk.sketch, amount=220.0).solids()[0]


@memo
def build_inner_pillar_shroud_half(side: float = 1.0) -> bd.Solid:
    """Loft the solid inner headlamp bezel cheek extending past the opening cutter for a single unbroken carved wall."""
    # Stations: (z, xg, xl, yf_g, yf_l, yr)
    # Trims the inboard join plane cleanly at xg_join=374.5 (strictly outboard of bay_cut 350->373 and grille_wall 374.0)
    # while linearly preserving the exact original front surface slope into the lamp opening.
    xg_join = 374.5
    stations = [
        (-66.0, 356.0, 406.0, -38.90, -34.95, -4.0),
        (-60.0, 356.0, 406.0, -40.75, -36.85, -3.5),
        (-55.2, 356.0, 406.0, -42.20, -38.24, -3.0),
        (-51.0, 356.0, 406.0, -43.35, -39.40, -3.5),
        (-45.5, 356.0, 404.0, -44.65, -40.95, -4.5),
        (-38.0, 356.0, 400.0, -45.50, -42.50, -5.0),
        (-26.0, 356.0, 400.0, -44.5, -41.5,  2.0),
        (-12.0, 356.0, 403.0, -40.0, -36.5, 10.0),
        (2.0,   356.0, 407.0, -33.5, -29.5, 12.0),
        (16.0,  356.0, 412.0, -25.5, -21.0, 12.5),
        (28.0,  356.0, 418.0, -20.5, -14.8, 13.0),
        (38.0,  356.0, 424.0, -17.8,  -9.8, 13.8),
        (48.0,  356.0, 432.0, -14.2,  -5.5, 15.5),
        (58.0,  356.0, 442.0,  -9.8,   0.5, 18.0),
        (70.0,  356.0, 455.0,  -4.8,   8.5, 22.0),
        (77.0,  356.0, 465.0,  -1.2,  14.5, 24.0),
    ]
    secs = []
    for z, xg, xl, yfg, yfl, yr in stations:
        yfg_j = yfg + (yfl - yfg) * (xg_join - xg) / (xl - xg)
        xg_s, xl_s = xg_join * side, xl * side
        pln = bd.Plane.XY.offset(z)
        pts = [(xg_s, yr), (xg_s, yfg_j), (xl_s, yfl), (xl_s, yr)]
        if side < 0:
            pts.reverse()
        with bd.BuildSketch(pln) as sk:
            with bd.BuildLine():
                bd.Polyline(*pts, close=True)
            bd.make_face()
        secs.append(sk.sketch.faces()[0])

    for ruled in (False, True):
        try:
            shroud = bd.loft(secs, ruled=ruled).solids()
            if len(shroud) == 1 and shroud[0].is_valid:
                return shroud[0]
        except Exception:
            continue
    raise RuntimeError("Failed to loft inner pillar shroud")


@memo
def build_grille_cheek_close_half(side: float = 1.0) -> bd.Solid:
    """Close the lower-outer grille corner and bridge the grille-cheek wall with a G2-smooth ruled=False loft matching shroud slope at X=356."""
    if side < 0:
        return bd.mirror(build_grille_cheek_close_half(1.0), bd.Plane.YZ)
    # Stations: (z, xi, y_356, slope_dydx, yr)
    # Front face runs from (xi, y_356 - slope*(356-xi)) to (356.0, y_356), matching
    # build_inner_pillar_shroud_half and build_lower_lamp_sill_half with G1 continuity
    # at X=356.0, then steps back internally to (359.0, y_356 + 2.5) for a clean overlap
    # with zero coplanar front-face overlap.
    # Stays strictly outboard of M6 stud bores (cut_stud_u at X=337.2, cut_stud_l at X=326.5) above Z=-31.
    stations = [
        (-72.25, 334.5, -37.289, 0.068,  4.5),
        (-69.50, 334.7, -38.007, 0.068,  4.5),
        (-66.00, 335.0, -38.921, 0.068,  4.5),
        (-64.00, 335.4, -39.445, 0.070,  4.55),
        (-60.00, 336.8, -40.488, 0.073,  4.6),
        (-55.20, 338.5, -41.742, 0.076,  4.9),
        (-51.00, 340.2, -42.840, 0.078,  5.4),
        (-45.50, 342.4, -44.200, 0.076,  6.4),
        (-38.00, 345.0, -45.500, 0.068,  9.2),
        (-26.00, 348.7, -44.500, 0.068, 19.6),
        (-12.00, 353.0, -40.000, 0.074, 19.8),
        (2.00,   357.8, -33.500, 0.078, 20.0),
        (16.00,  362.0, -25.500, 0.080, 20.0),
        (28.00,  365.0, -20.500, 0.092, 20.0),
        (38.00,  364.5, -17.800, 0.114, 20.0),
        (39.80,  364.5, -17.150, 0.117, 20.0),
    ]
    secs = []
    for z, xi, y356, slope, yr in stations:
        # Smoothly transition outboard join from lower_lamp_sill (X=356 at Z<=-64) to inner_pillar_shroud (X=374.5 at Z>=-51).
        if z <= -64.0:
            xo_join = 356.0
        elif z >= -51.0:
            xo_join = 374.5
        else:
            t = (z - (-64.0)) / 13.0
            xo_join = 356.0 + 18.5 * (t * t * (3.0 - 2.0 * t))
        xo_tuck = xo_join + 3.5
        xo_back = xo_join + 4.5
        y_fi = y356 + slope * (xi - 356.0) - 0.01
        y_join = y356 + slope * (xo_join - 356.0) - 0.01
        # Keep the internal overlap tongue strictly behind sill/shroud front faces.
        y_tuck = y356 + slope * (xo_tuck - 356.0) + 0.50
        pts = [
            (xi, yr),
            (xi, y_fi),
            (xo_join, y_join),
            (xo_tuck, y_tuck),
            (xo_back, yr),
        ]
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            with bd.BuildLine():
                bd.Polyline(*pts, close=True)
            bd.make_face()
            bd.fillet(min(sk.vertices(), key=lambda v: (v.X - xi) ** 2 + (v.Y - y_fi) ** 2), radius=6.5)
            r_rear = 3.5 if z < -40.0 else (2.75 if z < -30.0 else 2.0)
            bd.fillet(min(sk.vertices(), key=lambda v: (v.X - xi) ** 2 + (v.Y - yr) ** 2), radius=r_rear)
        secs.append(sk.sketch.faces()[0])

    solids = bd.loft(secs, ruled=False).solids()
    assert len(solids) == 1 and solids[0].is_valid, "Failed to loft grille cheek close"
    solid = solids[0]

    # Round only the exposed front-bottom bullnose (Y < -35) matching lower_lamp_sill's exact
    # slope (-5.72/21.90) and Z_bot=-71.900 at X=356 (0.03 mm below underside_level_cut so the
    # cut intersects cleanly without waviness or an X=356 step).
    slope_front = -5.72 / 21.90
    hyp = math.hypot(1.0, slope_front)
    nx, nz = 1.0 / hyp, -slope_front / hyp
    ang_wall = math.degrees(math.atan2(-nz, -nx))
    if ang_wall < 0:
        ang_wall += 360.0
    arc_deg = ang_wall - 270.0
    if arc_deg > 0:
        arc_deg -= 360.0

    front_secs = []
    # Constant X slope (no X=356 kink) and smooth underside tracking prevent spline waviness,
    # while flaring the upper escape forward (-Y) avoids shaving a facet into cheek above zt.
    for x, r_f in ((334.0, 2.8), (338.0, 3.0), (342.5, 3.0), (347.0, 3.0), (351.5, 3.0), (356.0, 3.0), (360.0, 3.0)):
        z0 = underside_z_at(x) - 0.025
        yf = -37.38 - 0.068 * (356.0 - x) + slope_front * (z0 - (-71.900)) - 0.01
        yc = yf + r_f * (slope_front + hyp)
        zc = z0 + r_f
        yt = yc - r_f * nx
        zt = zc - r_f * nz
        pln = bd.Plane.YZ.offset(x)
        with bd.BuildSketch(pln) as sk_f:
            with bd.BuildLine():
                bd.CenterArc((yc, zc), r_f, 270.0, arc_deg)
                bd.Polyline(
                    (yt, zt),
                    (yt - 2.0, zt + 3.0),
                    (yf - 8.0, zt + 3.0),
                    (yf - 8.0, z0 - 2.0),
                    (yc, z0 - 2.0),
                    (yc, z0),
                )
            bd.make_face()
        front_secs.append(sk_f.sketch.faces()[0])
    front_bull = bd.loft(front_secs, ruled=False).solids()[0]
    solid = (solid - front_bull).solids()[0]
    return solid


@memo
def build_lower_lamp_sill_half(side: float = 1.0) -> bd.Solid:
    """Loft the thick, rounded scan-matched headlamp lower sill beam (X=356.0..650)."""
    # Stations: (x, y_ft, y_fb, y_rear, z_bot, z_top, r_fb)
    stations = [
        (356.0, -43.10, -37.38, -3.0, -71.90, -50.0, 3.0),
        (368.0, -42.15, -36.55, -1.0, -72.05, -50.0, 3.0),
        (388.0, -39.67, -35.15,  0.5, -72.25, -55.2, 3.0),
        (404.0, -38.40, -34.00,  1.5, -72.45, -55.2, 3.0),
        (418.0, -36.6, -33.0,  2.0, -72.30, -55.2, 3.0),
        (435.0, -34.8, -32.0,  2.6, -71.80, -55.1, 3.0),
        (460.0, -31.8, -29.6,  3.6, -71.10, -54.8, 3.0),
        (490.0, -28.3, -26.3,  6.0, -70.30, -54.2, 3.0),
        (520.0, -24.5, -22.7,  9.5, -69.30, -53.3, 3.0),
        (550.0, -20.5, -18.8, 12.5, -67.80, -52.1, 3.0),
        (580.0, -15.8, -14.3, 21.0, -66.00, -50.8, 3.0),
        (600.0, -12.3, -11.0, 25.0, -64.90, -49.8, 2.8),
        (612.0, -10.1,  -8.9, 26.5, -63.80, -49.2, 2.5),
        (620.0,  -8.4,  -7.4, 26.7, -59.30, -48.7, 2.2),
        (625.0,  -7.3,  -6.4, 28.0, -60.20, -48.4, 2.3),
        (632.0,  -6.0,  -5.0, 30.2, -63.80, -48.0, 2.6),
        (638.0,  -3.5,  -2.5, 30.2, -63.80, -47.6, 2.6),
        (642.5,   6.0,   6.5, 30.3, -61.50, -47.4, 2.4),
        (646.5,  18.5,  18.8, 30.8, -57.80, -47.2, 2.2),
        (650.0,  22.5,  22.8, 33.0, -55.50, -46.5, 2.0),
    ]
    secs = []
    for x, yft, yfb, yr, zb, zt, r_fb in stations:
        pln = bd.Plane.YZ.offset(x * side)
        pts = [(yfb, zb), (yr, zb), (yr, zt), (yft, zt)]
        with bd.BuildSketch(pln) as sk:
            with bd.BuildLine():
                bd.Polyline(*pts, close=True)
            bd.make_face()
            v_fb = min(sk.vertices(), key=lambda v: (v.X - yfb) ** 2 + (v.Y - zb) ** 2)
            bd.fillet(v_fb, radius=r_fb)
            v_rb = min(sk.vertices(), key=lambda v: (v.X - yr) ** 2 + (v.Y - zb) ** 2)
            bd.fillet(v_rb, radius=1.8)
        secs.append(sk.sketch.faces()[0])

    for ruled in (False, True):
        try:
            solids = bd.loft(secs, ruled=ruled).solids()
            if len(solids) == 1 and solids[0].is_valid:
                return solids[0]
        except Exception:
            continue
    raise RuntimeError("Failed to loft lower lamp sill")


@memo
def build_upper_lamp_rail_half(side: float = 1.0) -> bd.Solid:
    """Loft the solid upper headlamp rail backing and seamless outer top corner wrap (X=385..649.2)."""
    # Stations: (x, y_tf, y_bf, y_rear, z_bot, z_top, r_tf, r_bf)
    stations = [
        (385.0,  2.54, -14.25, 22.0, 38.0, 84.13, 2.40, 2.00),
        (400.0,  4.52,  -8.70, 26.0, 48.0, 84.30, 2.40, 2.00),
        (415.0,  6.55,  -3.09, 28.5, 58.0, 84.48, 2.40, 2.00),
        (435.0,  9.35,   1.99, 33.0, 64.5, 84.73, 2.40, 2.00),
        (460.0, 13.00,   6.43, 38.0, 67.0, 85.06, 2.40, 2.00),
        (495.0, 18.36,  12.34, 43.2, 69.0, 85.55, 2.40, 2.00),
        (530.0, 24.00,  18.33, 48.0, 70.5, 86.07, 2.40, 2.00),
        (565.0, 29.88,  24.48, 53.0, 71.8, 86.64, 2.40, 2.00),
        (595.0, 35.09,  29.98, 59.0, 73.1, 87.15, 2.40, 2.00),
        (618.0, 39.19,  34.33, 64.2, 74.2, 87.55, 2.40, 2.00),
        (631.5, 41.43,  36.70, 67.3, 74.8, 87.80, 3.00, 2.00),
        (634.0, 41.80,  37.50, 68.8, 74.6, 87.80, 4.00, 2.20),
        (637.5, 45.50,  42.20, 71.0, 73.8, 87.55, 3.80, 2.40),
        (641.5, 51.50,  49.00, 72.8, 72.2, 86.20, 3.40, 2.40),
        (645.0, 57.50,  55.80, 73.0, 69.0, 82.80, 2.80, 2.40),
        (647.5, 60.40,  59.40, 72.6, 63.5, 77.20, 2.40, 2.20),
        (649.2, 61.20,  60.40, 72.2, 58.0, 70.50, 2.20, 2.00),
    ]
    secs = []
    for x, ytf, ybf, yr, zb, zt, r_tf, r_bf in stations:
        pln = bd.Plane.YZ.offset(x * side)
        pts = [(ybf, zb), (yr, zb), (yr, zt), (ytf, zt)]
        with bd.BuildSketch(pln) as sk:
            with bd.BuildLine():
                bd.Polyline(*pts, close=True)
            bd.make_face()
            v_tf = min(sk.vertices(), key=lambda v: (v.X - ytf) ** 2 + (v.Y - zt) ** 2)
            bd.fillet(v_tf, radius=r_tf)
            v_bf = min(sk.vertices(), key=lambda v: (v.X - ybf) ** 2 + (v.Y - zb) ** 2)
            bd.fillet(v_bf, radius=r_bf)
            v_rt = min(sk.vertices(), key=lambda v: (v.X - yr) ** 2 + (v.Y - zt) ** 2)
            bd.fillet(v_rt, radius=1.8)
            v_rb = min(sk.vertices(), key=lambda v: (v.X - yr) ** 2 + (v.Y - zb) ** 2)
            bd.fillet(v_rb, radius=2.0)
        secs.append(sk.sketch.faces()[0])

    for ruled in (False, True):
        try:
            solids = bd.loft(secs, ruled=ruled).solids()
            if len(solids) == 1 and solids[0].is_valid:
                return solids[0]
        except Exception:
            continue
    raise RuntimeError("Failed to loft upper lamp rail")


@memo
def build_outer_lamp_pillar_half(side: float = 1.0) -> bd.Solid:
    """Loft the continuous wraparound outer vertical headlamp pillar (side=+1 right, -1 left)."""
    stations = [
        ((646.2, 66.4, 68.0), (0.12, -0.22, -0.97), 12.2, 6.8, 2.4),
        ((647.5, 62.8, 55.0), (0.07, -0.34, -0.94), 12.5, 7.0, 2.4),
        ((649.4, 54.1, 30.0), (0.04, -0.34, -0.94), 12.4, 6.9, 2.4),
        ((650.2, 43.5, 0.0), (0.01, -0.34, -0.94), 12.3, 6.9, 2.4),
        ((650.3, 34.8, -25.0), (0.00, -0.34, -0.94), 12.4, 7.0, 2.4),
        ((650.6, 29.5, -40.0), (0.00, -0.32, -0.95), 12.4, 6.8, 2.4),
        ((650.6, 27.4, -48.0), (-0.15, -0.25, -0.95), 12.0, 6.8, 2.4),
        ((648.0, 25.5, -53.0), (-0.70, -0.40, -0.58), 14.5, 8.2, 2.5),
        ((640.0, 21.0, -56.0), (-0.96, -0.28, -0.05), 18.0, 9.5, 2.6),
    ]
    ref_y = bd.Vector(0.0, 1.0, 0.0)
    secs = []
    for orig, tang, wy, tx, rad in stations:
        t_vec = bd.Vector(tang[0] * side, tang[1], tang[2]).normalized()
        u_vec = (ref_y - t_vec * ref_y.dot(t_vec)).normalized()
        pln = bd.Plane(origin=bd.Vector(orig[0] * side, orig[1], orig[2]), x_dir=u_vec, z_dir=t_vec)
        with bd.BuildSketch(pln) as sk:
            bd.RectangleRounded(wy, tx, radius=rad)
        secs.append(sk.sketch.faces()[0])

    pillar = bd.loft(secs, ruled=True)
    solids = pillar.solids()
    assert len(solids) == 1 and solids[0].is_valid, f"Invalid outer pillar: {len(solids)}"
    return solids[0]


@memo
def lamp_rail_pockets():
    """Rear-open bays following the trimmed aperture, with full-depth transverse webs."""
    # X, lower and upper Z limits of the finished rail, forward Y at the
    # lower and upper edges. Keep the cutters clear of all four tab roots.
    brow = [
        (435,67.2,84.77,2,9.35), (445,69.23,84.9,4,10.8),
        (455,70.29,85.04,5.6,12.3), (465,70.76,85.17,7.3,13.8),
        (485,71.68,85.45,10.7,16.8), (505,72.69,85.74,14,20),
        (525,73.6,86.04,17.5,23.2), (545,74.22,86.36,21,26.5),
        (565,74.88,86.68,24.5,29.9), (575,75.34,86.85,26.3,31.6),
        (585,75.9,87.02,28.1,33.4)]
    sill = [
        (435,-71.8,-58.41,-32,-34.8), (455,-71.23,-58.2,-30,-32.4),
        (475,-70.7,-57.78,-28,-30.1), (495,-70.15,-57.27,-25.7,-27.7),
        (515,-69.49,-56.73,-23.3,-25.1), (535,-68.55,-56.19,-20.8,-22.5),
        (555,-67.56,-55.55,-18,-19.7), (565,-67.06,-55.11,-16.6,-18.2)]
    tools = []
    for stations, end in ((brow,585), (sill,560)):
        for i in range(4):
            pitch = (end - 435 + 3.2) / 4
            start = 435 + i * pitch
            sections = []
            for j in range(5):
                x = start + (pitch - 3.2) * j / 4
                a,b = next((a,b) for a,b in zip(stations,stations[1:]) if a[0] <= x <= b[0])
                t = (x-a[0])/(b[0]-a[0])
                lo,hi,y0,y1 = [u+t*(v-u) for u,v in zip(a[1:],b[1:])]
                # Small allowance for spline curvature between measured stations.
                wall = 3.35
                taper = 6*(j/4)**2 if i == 3 else 0
                depth = 3.85 + taper
                slope = (y1-y0)/(hi-lo)
                with bd.BuildSketch(bd.Plane.YZ.offset(x)) as sk:
                    bd.Polygon((y0+depth+wall*slope,lo+wall), (85,lo+wall),
                               (85,hi-wall), (y1+depth-wall*slope,hi-wall), align=None)
                sections.append(sk.sketch.faces()[0])
            tools.append(bd.loft(sections).solids()[0])
    return tools


@memo
def upper_corner_pockets():
    """Open the cheek into the brow, leaving webs at 416 and 431.8 mm."""
    # The inboard bay is now part of the continuous cheek loft.
    with bd.BuildSketch(bd.Plane.XZ.offset(-46)) as profile:
        with bd.BuildLine():
            bd.Spline((419.2, 65.1), (420, 65.5), (425, 67.7), (431.8, 70.2))
            bd.Polyline((431.8, 70.2), (431.8, 78.5), (419.2, 78.5), (419.2, 65.1))
        bd.make_face()
    blank = bd.extrude(profile.sketch, amount=50)
    # Rake the back of the front skin with the brow, keeping the tab intact.
    sections = []
    for x in (399, 433):
        y = 1.6 + .14*(x-400)
        with bd.BuildSketch(bd.Plane.YZ.offset(x)) as sk:
            bd.Polygon((y, 52), (48, 52), (48, 80), (y+11.5, 80), align=None)
        sections.append(sk.sketch.faces()[0])
    return list((blank & bd.loft(sections)).solids())
