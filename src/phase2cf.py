"""Prototype only. Pull pins towards centre, then slide tabs rearward (+Y).
All lengths in mm. Pin cylinders represent removable 1.75 mm filament.
"""
import build123d as b
from cad import model
from phase2ce import phase2ce

CLEARANCE = .20   # per flank, shoulder and end
BORE = 2.05
# name, X, shoulder Y, key width, Z window, shoulder limits in X,
# pin Z, drilling limits, installed pin limits (positive half)
JOINTS = [
    ('upper_inner',390.7,40,20,78,90,355,427,82.35,354,429,362,420),
    ('upper_outer',621,68,13,83.6,92,602,634.8,85.75,594,632,600,631),
    ('lower_inner',404.75,21,13,-85,-66,383,426,-69.75,382,428,392,418),
    ('lower_outer',588.25,40,12,-75,-57,567,610,-60.05,566,611,577,599),
]

def key(x,y,w,z0,z1,left,right,g):
    a,bx=x-w/2-g,x+w/2+g
    with b.BuildSketch(b.Plane.XY.offset(z0-g)) as sk:
        b.Polygon((left-g,110),(left-g,y-g),(a,y-g),(a,y-10-g),
                  (bx,y-10-g),(bx,y-g),(right+g,y-g),(right+g,110),align=None)
    return b.extrude(sk.sketch,amount=z1-z0+2*g)

def rod(lo,hi,y,z,d):
    return b.Cylinder(d/2,hi-lo,rotation=(0,90,0)).translate(((lo+hi)/2,y,z))

@model
def phase2cf():
    return modular_frame(phase2ce().shape.solids()[0])

def modular_frame(original, revision="2CF"):
    parts=[]
    tools=[]
    for name,x,y,w,z0,z1,left,right,z,start,end,lo,hi in JOINTS:
        mask=key(x,y,w,z0,z1,left,right,0)
        pocket=key(x,y,w,z0,z1,left,right,CLEARANCE)
        drill=rod(start,end,y-5,z,BORE)
        # Inboard pull tail for pliers, including the blind corner bore.
        pin=rod(lo-4,hi,y-5,z,1.75)
        for side in ('positive','negative'):
            if side=='negative':
                mask,pocket,drill,pin=[b.mirror(t,b.Plane.YZ) for t in (mask,pocket,drill,pin)]
            tab=(original & mask) - drill
            assert len(tab.solids())==1 and tab.is_valid, (name,side,len(tab.solids()))
            tab=tab.solids()[0]
            tab.label=f'{side}_{name}'
            tab.color='#008a97' if name.startswith('upper') else '#ed9342'
            pin=pin.solids()[0]
            pin.label=f'{side}_{name}_pin'
            pin.color='#c94e67'
            parts.extend([tab,pin])
            tools.extend([pocket,drill])
    frame=original.cut(*tools)
    assert len(frame.solids())==1 and frame.is_valid, len(frame.solids())
    frame=frame.solids()[0]
    frame.label='reusable_frame'
    frame.color='#98a6b3'
    return b.Compound(children=[frame]+parts,label=f'Phase {revision} modular fit gauge')

if __name__=='__main__':
    phase2cf()
