"""2CE. Paired scan-profile sills and photo-derived retention features, mm."""
import build123d as b
from cad import model, xbf
from pathlib import Path
from phase2cd import STATIONS

# Nominal 2CC roof and relief at the scanned crown. Extra end stations
# run the cutter out of the lamp opening. +Y is aft.
ROOF = [
 (382,-38,-58, -4),(400,-37,-58.4,-.4),(420,-35.3,-58.4,1.1),
 (450,-32.2,-58.2,1.1),(480,-28.9,-57.6,.95),(500,-26.4,-57.1,.84),
 (520,-23.9,-56.6,.7),(540,-21.3,-56,.62),(565,-17.7,-55,.65),
 (585,-14.5,-53.6,.75),(605,-11,-52,1.36),(615,-9.3,-51.7,1.25),
 (622,-8,-51.5,.2),(630,-6,-51,-5)]

def rail_tools():
    front,roof=[],[]
    for x,y,z,f in STATIONS:
        # Match registered world Z at the lip rather than aligning the
        # bottoms independently. The lower edge is kept at the 2CC height.
        y -= 10*(1-f)
        y -= .45 if x<=420 else (.25 if x<570 else .55)
        with b.BuildSketch(b.Plane.YZ.offset(x)) as sk:
            with b.BuildLine():
                b.Polyline((y-14,z-5),(y+9,z-5),(y+9,z-1))
                b.Bezier((y+9,z-1),(y+7.4,z+1),(y+5.8,z+3.4),(y+4,z+5))
                b.Bezier((y+4,z+5),(y+2.2,z+6.6),(y-.7,z+7.7),(y-.85,z+9.6))
                b.Polyline((y-.85,z+9.6),(y-14,z+9.6),(y-14,z-5))
            b.make_face()
        front.append(sk.sketch.faces()[0])
    for x,y,z,r in ROOF:
        # Limit rear trim above the existing lamp undercut.
        h=z-r
        rear=h-(.55 if x<570 else 1.1)
        with b.BuildSketch(b.Plane.YZ.offset(x)) as sk:
            with b.BuildLine():
                b.Bezier((y-3,h-5),(y+.5,h-.45),(y+6,h),(y+11,h))
                b.Bezier((y+11,h),(y+19,h),(y+28,rear),(y+44,rear))
                b.Polyline((y+44,rear),(y+49,rear+5),(y+49,z+14),(y-3,z+14),(y-3,h-5))
            b.make_face()
        roof.append(sk.sketch.faces()[0])
    return [b.loft(front),b.loft(roof)]

def tab_tools():
    # Join the original cross slot and the two relief bores, retaining
    # their axes. The tongue remains anchored at the distal bridge.
    tools=[]
    for x in (616.7,625):
        with b.BuildSketch(b.Plane.XY.offset(76)) as sk:
            b.SlotCenterToCenter(18,2.2,rotation=90)
        tools.append(b.extrude(sk.sketch,amount=20).translate((x,81.6,0)))
    # Ramp on the free tongue ending at the original seating height.
    with b.BuildSketch(b.Plane.YZ.offset(617.4)) as sk:
        b.Polygon((73,85.9),(83,87.8),(83,95),(73,95),align=None)
    tools.append(b.extrude(sk.sketch,amount=6.9))
    # Shoulders step down to a narrow blade as in the rear photograph.
    # Preserve terminal footprint, central web, height and centerline.
    for x,end,z in [(404.75,63.5,-71.5),(588.25,67.8,-61.8)]:
        for sign in (-1,1):
            pts=[(x+sign*u,end+v) for u,v in
                 [(12,-30),(9,-21),(5.25,-17),(5.25,3),(20,3),(20,-30)]]
            with b.BuildSketch(b.Plane.XY.offset(z-1)) as sk:
                b.Polygon(*pts,align=None)
                b.fillet(sk.vertices().sort_by_distance((x+sign*5.25,end-17,z-1))[:1],2)
            tools.append(b.extrude(sk.sketch,amount=6))
    return tools

@model
def phase2ce():
    base=xbf.read(Path(__file__).resolve().parents[1]/'tmp/cc_proto_base.xbf').solids()[0]
    body=base
    for tool in rail_tools()+tab_tools():
        body=body.cut(tool,b.mirror(tool,b.Plane.YZ))
        assert len(body.solids())==1 and body.is_valid
    part=body.solids()[0]
    part.label='Starlet Phase 2CE'
    part.color='#8b95a2'
    return part

if __name__=='__main__':
    phase2ce()
