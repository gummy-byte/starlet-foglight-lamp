from cad import model,xbf
import build123d as bd
from pathlib import Path
@model
def lamp_fit_r3():
    frame=xbf.read(Path(__file__).resolve().parents[3]/'tmp'/'cc_proto_base.xbf').solids()[0]
    lamp=(frame & bd.Box(330,200,200).translate((515,30,0))).solids()[0]
    # Relieve only the grille-side backing. Keep the lamp-facing return,
    # upper and lower rail connections, 2CC recess and all four mount pads.
    sections=[]
    for z,x,y in [(-52,376,-26),(-40,376,-34),(-22,378,-31),(-8,381,-27),
                  (6,385,-20),(20,389,-12),(34,394,-7),(46,399,-3),(54,403,2)]:
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            bd.Polygon((330,y),(x,y),(x,38),(330,38),align=None)
        sections.append(sk.sketch.faces()[0])
    tool=bd.loft(sections,ruled=True)
    result=lamp-tool
    assert result.is_valid and len(result.solids())==1
    return result.solids()[0]
if __name__=='__main__': lamp_fit_r3()
