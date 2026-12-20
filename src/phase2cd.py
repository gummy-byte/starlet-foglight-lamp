"""Lower lamp rail front return. All dimensions in scan coordinates, mm."""
from pathlib import Path
import build123d as bd
from cad import model, xbf

# X, Y near lip, Z at bottom, fade into divider and end cap.
STATIONS = [
    (374,-38.4,-72,0),(388,-37.5,-72.25,.45),(405,-36.2,-72.45,.91),
    (420,-34.73,-72.25,1),(450,-31.95,-71.37,1),(480,-28.56,-70.57,1),
    (510,-24.97,-69.69,1),(540,-21.13,-68.31,1),(565,-17.57,-67.05,1),
    (585,-14.37,-65.5,1),(605,-10.9,-64.75,1),(620,-8.1,-64,.88),
    (632,-5.6,-63,.36),(641,-3.7,-63,0)]

def front_trim():
    faces = []
    for x,y,z,fade in STATIONS:
        # Retreat the cutter outside the part at each end.
        y -= 10*(1-fade)
        with bd.BuildSketch(bd.Plane.YZ.offset(x)) as sk:
            with bd.BuildLine():
                bd.Polyline((y-14,z-6),(y+10,z-6),(y+10,z-1))
                bd.Bezier((y+10,z-1),(y+9,z+.1),(y+6.4,z+3.9),(y+5,z+5.8))
                bd.Bezier((y+5,z+5.8),(y+3.6,z+7.7),(y-.5,z+7.7),(y-.8,z+10))
                bd.Polyline((y-.8,z+10),(y-14,z+10),(y-14,z-6))
            bd.make_face()
        faces.append(sk.sketch.faces()[0])
    return bd.loft(faces)

@model
def phase2cd():
    base = xbf.read(Path(__file__).resolve().parents[1]/'tmp/cc_proto_base.xbf').solids()[0]
    trim = front_trim()
    body = base - [trim, bd.mirror(trim, bd.Plane.YZ)]
    assert body.is_valid and len(body.solids()) == 1
    part = body.solids()[0]
    part.label = 'Starlet Phase 2CD'
    part.color = '#8b95a2'
    return part

if __name__ == '__main__':
    phase2cd()
