"""Prototype 2CG. Protect the original pillar radius from the sill crown cut."""
from pathlib import Path
import build123d as b
from cad import model, xbf
from phase2ce import rail_tools, tab_tools
from phase2cf import modular_frame

def crown_lead():
    # A rising stop on the inboard end of the cutter, in vehicle XZ.
    # Enter on the shallow part of the 2CC radius, then clear the
    # scan-matched cutter before the 2CC headlamp recess starts.
    with b.BuildSketch(b.Plane.XZ) as sk:
        with b.BuildLine():
            b.Bezier((390,-49),(398,-58),(406,-58.4),(413,-59.2))
            b.Bezier((413,-59.2),(420,-60),(423,-65),(427,-71))
            b.Polyline((427,-71),(427,-90),(370,-90),(370,-49),(390,-49))
        b.make_face()
    return b.extrude(sk.sketch,amount=65,both=True)

@model
def phase2cg():
    body=xbf.read(Path(__file__).resolve().parents[1]/'tmp/cc_proto_base.xbf').solids()[0]
    front,roof=rail_tools()
    # Exclude the pillar entirely, including the high wall above Z -49.
    stop=crown_lead()+b.Box(40,130,45).translate((370,0,-35))
    roof=roof-stop
    # Round the cutter ridge to ease the runout into the scanned crown.
    ridge=[e for e in roof.edges() if 410 < e.center().X < 422 and e.center().Z < -59 and e.bounding_box().size.Y > 4 and e.bounding_box().size.X < 9]
    assert ridge
    roof=b.fillet(ridge,8)
    for tool in [front,roof]+tab_tools():
        body=body.cut(tool,b.mirror(tool,b.Plane.YZ))
    assert body.is_valid and len(body.solids())==1
    return modular_frame(body.solids()[0],'2CG')

if __name__=='__main__':
    phase2cg()
