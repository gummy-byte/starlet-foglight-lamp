"""Under-lamp relief, in the original scan coordinates (+Y rear, +Z up)."""
import build123d as bd
from cad.build123d import memo
from lib.headlamp import build_lower_lamp_sill_half, lamp_rail_pockets


@memo
def sill_inserts():
    # Recover only the four old rear-open voids. The new recess passes
    # through their former floors, leaving a continuous roof above it.
    sill = build_lower_lamp_sill_half()
    return [(sill & tool).solids()[0] for tool in lamp_rail_pockets()[4:]]


@memo
def lower_recess():
    # X, forward edge of the ledge, underside Z. End stations run off
    # the rear of the sill before reaching either bracket root.
    stations = [
        (428.5, 6.0,-62.4), (430, .2,-62.35), (435,-5.3,-62.3),
        (440,-9.0,-62.25), (445,-10.6,-62.2), (450,-10.8,-62.1),
        (460,-9.6,-61.85), (475,-7.9,-61.4), (490,-6.1,-60.95),
        (505,-4.5,-60.48), (520,-2.7,-59.95), (530,-1.3,-59.61),
        (540,1.0,-59.28), (545,3.4,-59.12), (550,6.7,-58.95),
        (555,10.5,-58.82), (560,15.0,-58.7), (564,20.0,-58.62)]
    sections = []
    # Rear-most Y at successive scan heights reveals an undercut behind
    # the lip. Vary its reach along X and round both ends of the return.
    reach = [3.0,3.7,4.7,4.8,4.9,4.7,3.5,3.7,4.6,5.0,4.0,2.5,2.0,2.3,2.7,2.9,2.8,2.6]
    for (x,y,z),r in zip(stations,reach,strict=True):
        with bd.BuildSketch(bd.Plane.YZ.offset(x)) as sk:
            with bd.BuildLine():
                bd.Line((y-3,-84),(y-3,z-10.5))
                bd.Bezier((y-3,z-10.5),(y-.5,z-9.5),(y,z-9.2),(y,z-7.1))
                bd.Bezier((y,z-7.1),(y,z-4.9),(y-r,z-3.4),(y-r,z-1.75))
                bd.Bezier((y-r,z-1.75),(y-r,z-.45),(y-r+.85,z),(y-r+2,z))
                bd.Polyline((y-r+2,z),(30,z),(30,-84),(y-3,-84))
            bd.make_face()
        sections.append(sk.sketch.faces()[0])
    return bd.loft(sections).solids()[0]


def recess_pair(full):
    inserts = sill_inserts()
    tool = lower_recess()
    # The lower bracket footprints end at 428 and start again at 566.
    # Test actual B-rep extents, including any loft overshoot, before fusing.
    assert len(inserts) == 4
    for item in [*inserts, tool]:
        box = item.bounding_box()
        assert box.min.X > 428 and box.max.X < 566 and box.max.Z < -50, box
    for insert in inserts:
        full = full + insert + bd.mirror(insert,bd.Plane.YZ)
    return full - [tool,bd.mirror(tool,bd.Plane.YZ)]
