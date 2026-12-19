"""Compare the sill ledge, cross sections and mounting surfaces in mm."""
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from check_hood import ROOT, section, hits


def load(path):
    t = trimesh.load(ROOT/path, process=False).triangles
    # Keep all mounting hardware and both rails.
    return t,t[:,:,0].min(1),t[:,:,0].max(1)


def mount_checks(old,new):
    # x span, y span. Include lower bracket roots, upper seats and center lugs.
    regions = [(383,428,-12,64),(566,610,8,68),(358,426,34,66),
               (596,638,68,99),(-56,11,4,47)]
    for a,b,c,d in regions:
        maximum = 0
        count = 0
        for sign in ([1,-1] if a>0 else [1]):
            for x in np.arange(a+.13,b,.75):
                before,after = [section(m,x*sign) for m in (old,new)]
                for y in np.arange(c+.17,d,.75):
                    u,v = hits(before,y),hits(after,y)
                    assert len(u)==len(v),(x,y,u,v)
                    if len(u):
                        maximum = max(maximum,max(abs(u-v)))
                        count += 1
        print('mount X',a,b,'rays',count,'max change',round(maximum,6))
        assert maximum < .05


def plot(scan,old,new):
    im = Image.new('RGB',(1400,850),'#eef3f7')
    draw = ImageDraw.Draw(im)
    def label(x,y,t,n=23,color='#163355'):
        draw.text((x,y),t,font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',n),fill=color)
    label(32,23,'Phase 2CC    /    Under-lamp recess',35)
    label(32,80,'Front at left    •    Rear at right    •    5 mm grid    •    Both scan halves overlaid')
    colors = ['#99a6b6','#dd752a','#dd752a','#006958']
    for i,name in enumerate(['2CB','Original scan','2CC']):
        x = 805+i*190
        draw.line((x,45,x+35,45),colors[[0,1,3][i]],5)
        label(x+43,30,name)
    for i,(x,y) in enumerate([(435,-14),(460,-13),(510,-7),(550,-3)]):
        l,t = 24+690*(i%2),130+350*(i//2)
        draw.rounded_rectangle((l,t,l+661,t+335),16,'white')
        label(l+26,t+15,f'{x} mm from center',24)
        layer = Image.new('RGB',(610,255),'white')
        pen = ImageDraw.Draw(layer)
        for j in range(5,611,60):
            pen.line((j,0,j,255),'#dce4eb')
        for j in range(10,255,60):
            pen.line((0,j,610,j),'#dce4eb')
        for k,(m,u) in enumerate([(old,x),(scan,x),(scan,-x),(new,x)]):
            for line in section(m,u):
                uv = (line-[y,-65])*[12,-12]+[305,130]
                pen.line(list(map(tuple,uv)),colors[k],[3,2,2,5][k])
        im.paste(layer,(l+25,t+61))
    im.save(ROOT/'docs/renders/phase2cc_sections.png')


def main():
    scan,old,new = map(load,['scans/cover_lampu_V3alt.stl','tmp/phase2cb_check.stl','tmp/phase2cc_check.stl'])
    plot(scan,old,new)
    errors,thickness,steps,edges = [],[],[],[]
    wall = []
    for sign in [-1,1]:
        for x in range(430,561):
            lines = [section(m,sign*x) for m in (scan,old,new)]
            z0 = min(lines[0][:,:,1].flat)
            z1 = min(lines[2][:,:,1].flat)
            if 435 <= x <= 550:
                for h in range(2,9):
                    u = hits(lines[0][:,:,::-1],z0+h)
                    v = hits(lines[2][:,:,::-1],z1+h)
                    if len(u) and len(v):
                        wall.append(abs(u[0]-v[0]))
            front = [[],[]]
            for y in np.arange(-14,17,.25):
                vals = [hits(a,y) for a in lines]
                if any(not len(v) or v[-1]>-50 for v in vals):
                    continue
                s,b,n = [v[-1] for v in vals]
                if s>z0+6:
                    front[0].append(y)
                    errors.append((abs(b-s),abs(n-s)))
                if n>z1+6:
                    front[1].append(y)
                    # A vertical ray at the rear silhouette grazes the edge.
                    # Measure the ledge at least 0.5 mm inside its rear edge.
                    back = hits(lines[2], y+.5)
                    if len(back) and back[-1] < -50 and len(vals[2][vals[2]<-50]) == 2 and vals[2][-2] > -60:
                        thickness.append((vals[2][-2]-n,x,y))
                    steps.append(n-z1)
            if all(front):
                edges.append(abs(front[0][0]-front[1][0]))
    print('paired scan shelf points',len(errors),'median/p90 before, after',np.percentile(errors,[50,90],axis=0))
    print('ledge edge Y median/p90/max',np.percentile(edges,[50,90,100]),len(edges))
    print('rear wall depth error median/p90',np.percentile(wall,[50,90]))
    print('vertical roof min',min(thickness),'step median',np.median(steps))
    mount_checks(old,new)


if __name__ == "__main__":
    main()
