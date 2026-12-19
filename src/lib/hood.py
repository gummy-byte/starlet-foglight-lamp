"""Phase 2CB hood ledge. Coordinates relative to the existing bowed top datum."""
import build123d as bd
from cad.build123d import memo
from lib.datums import bow_profile_at, load_bow_table, fit_bow_curves


@memo
def hood_tools():
    # Symmetric averages of the two scanned lands, sampled 8-12 mm
    # behind y_front_top. End relief runs into the rolled outer corners.
    drops = [2.55, 2.7, 3.1, 3.55, 3.9, 4.2, 4.3, 4.4, 4.4,
             4.35, 4.55, 4.55, 4.0, 3.4, 3.15, 2.65, 2.45]
    bow = load_bow_table()
    fit = fit_bow_curves(bow)
    stock, trims = [], []
    for x in [-660, *range(-640, 641, 40), 660]:
        datum = bow_profile_at(bow, x, coeffs=fit)
        y, z = datum['y_front_top'], datum['z_top']
        depth = drops[abs(x)//40]
        def point(d, h):
            return (y+d, z+h)
        plane = bd.Plane.YZ.offset(x)
        if abs(x) <= 600:
            # Back the lowered land before machining the top. Ramp the
            # underside back into the existing roof ahead of the tab seats.
            with bd.BuildSketch(plane) as pad:
                with bd.BuildLine():
                    bd.Polyline(point(-1.6,-2), point(-1.6,-depth-4),
                                point(12,-depth-4), point(19,-4.1),
                                point(19,-2), close=True)
                bd.make_face()
            stock.append(pad.sketch.faces()[0])
        with bd.BuildSketch(plane) as tool:
            with bd.BuildLine():
                start = point(-5.4,-14)
                land = point(8,-depth)
                end = point(21,.12)
                bd.Bezier(start, point(-3.7,-9.6), point(-1.5,-depth), point(3,-depth), land)
                bd.Line(land, point(11,-depth))
                bd.Bezier(point(11,-depth), point(15,-depth), point(15,-.1), end)
                bd.Polyline(end, point(21,12), point(-16,12), point(-16,-14), start)
            bd.make_face()
        trims.append(tool.sketch.faces()[0])
    return bd.loft(stock).solids()[0], bd.loft(trims).solids()[0]


@memo
def rear_land_finish():
    """Skim the overlapping fascia and lamp roofs to one arch between the tabs."""
    bow = load_bow_table()
    fit = fit_bow_curves(bow)
    sections = []
    for x, relief in [(413,.22),(425,.015),(435,-.10),(450,-.14),
                      (480,-.14),(510,-.14),(540,-.14),(570,-.14),
                      (590,-.12),(596,-.085),(605,.025),(615,.23)]:
        datum = bow_profile_at(bow, x, coeffs=fit)
        y = datum['y_front_top']
        z = datum['z_top'] + relief
        with bd.BuildSketch(bd.Plane.YZ.offset(x)) as section:
            with bd.BuildLine():
                bd.Polyline((y+16,z),(y+26,z))
                bd.Bezier((y+26,z),(y+29,z),(y+30,z+.4),(y+31,z+1))
                bd.Polyline((y+31,z+1),(y+31,z+6),(y+16,z+6),(y+16,z))
            bd.make_face()
        sections.append(section.sketch.faces()[0])
    return bd.loft(sections).solids()[0]
