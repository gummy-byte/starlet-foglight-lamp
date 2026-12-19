"""Compare the two upper rail meshes against the original scan in vehicle coordinates."""
import sys
from pathlib import Path
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from lib.datums import bow_profile_at, load_bow_table


def load(path):
    mesh = trimesh.load(ROOT/path, process=False)
    triangles = mesh.triangles
    top = triangles[triangles[:,:,2].max(1)>55]
    return top, top[:,:,0].min(1), top[:,:,0].max(1)


def section(model, x):
    triangles, lo, hi = model
    a = triangles[(lo<=x)&(hi>x)]
    b = np.roll(a, 1, axis=1)
    crosses = (a[:,:,0]<=x)!=(b[:,:,0]<=x)
    a,b = a[crosses],b[crosses]
    return (a+(b-a)*((x-a[:,0])/(b[:,0]-a[:,0]))[:,None])[:,1:].reshape(-1,2,2)


def hits(lines, y):
    p,q = lines[(lines[:,0,0]<=y)!=(lines[:,1,0]<=y)].transpose(1,0,2)
    return np.sort(p[:,1]+(q[:,1]-p[:,1])*(y-p[:,0])/(q[:,0]-p[:,0]))[::-1]


def roof(lines, ys):
    return np.array([max(hits(lines,y), default=np.nan) for y in ys])


def main():
    scan,old,new = map(load,['scans/cover_lampu_V3alt.stl','tmp/phase2ca_check.stl','tmp/phase2cb_check.stl'])
    bow = load_bow_table()
    errors, walls, mounts, trace = [], [], [], []
    for x in range(-630,631,5):
        y = bow_profile_at(bow,x)['y_front_top']
        lines = [section(m,x) for m in (scan,old,new)]
        heights = np.array([roof(a,y+np.arange(2,22)) for a in lines])
        if abs(x)<=600:
            errors.extend(abs(heights[1:]-heights[0]).T)
            trace.append([x,*heights[:,8]])
        for dy in np.arange(6,20,.5):
            z = hits(lines[2], y+dy)
            if len(z)>=2:
                walls.append((z[0]-z[1],x,dy))
    e = np.array(errors)
    print('Height errors over ±600 mm, 5 mm stations, 2..21 mm behind datum')
    print('paired samples',np.isfinite(e).all(1).sum(),'of',len(e))
    print('median/p90 CA and CB', np.nanpercentile(e,[50,90],axis=0))
    print('minimum vertical land thickness, x, offset',min(walls))
    # Compare all intersections, including hole edges, on the five tab seats.
    for xc,y0,y1,r in [(-23,4,47,32)]+[(s*x,y,end,w) for s in [-1,1]
                                      for x,y,end,w in [(390.7,36,66,28),(620.8,68,99,19)]]:
        diffs = []
        for x in np.arange(xc-r+.173,xc+r,.5):
            a,b = section(old,x),section(new,x)
            for y in np.arange(y0+.137,y1,.5):
                u,v = hits(a,y),hits(b,y)
                assert len(u)==len(v),(x,y,u,v)
                if len(u):
                    diffs.append(max(abs(u-v)))
        mounts.append(max(diffs))
    print('Max tab surface change per seat (mm)',mounts)
    assert max(mounts)<.05
    im = Image.new('RGB',(1400,870),'#eff3f7')
    draw = ImageDraw.Draw(im)
    def title(x,y,t,n=22,color='#163355'):
        font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',n)
        draw.text((x,y),t,font=font,fill=color)
    title(30,22,'Phase 2CB    /    Upper rail sections',35)
    title(30,82,'Front at left    •    Rear at right    •    5 mm grid    •    Scan traces show both sides')
    colors = ['#98a5b6','#df7328','#df7328','#006859']
    for i,name in enumerate(['2CA','Original scan','2CB']):
        x = 815+i*182
        draw.line((x,43,x+38,43),colors[[0,1,3][i]],5)
        title(x+48,29,name)
    for i,x in enumerate([30,300,390,520]):
        l,t = 25+690*(i%2),130+365*(i//2)
        draw.rounded_rectangle((l,t,l+660,t+345),15,'white')
        title(l+24,t+16,f'{x} mm from center',24)
        p = bow_profile_at(bow,x)
        layer = Image.new('RGB',(600,260),'white')
        pen = ImageDraw.Draw(layer)
        for j in range(0,601,75):
            pen.line((j,0,j,260),'#dce4eb')
        for j in range(50,260,75):
            pen.line((0,j,600,j),'#dce4eb')
        for k,(m,u) in enumerate([(old,x),(scan,x),(scan,-x),(new,x)]):
            for line in section(m,u):
                uv = (line-[p['y_front_top'],p['z_top']])*[15,-15]+[150,50]
                pen.line(list(map(tuple,uv)),colors[k],[3,2,2,5][k])
        im.paste(layer,(l+30,t+61))
    im.save(ROOT/'docs/renders/phase2cb_sections.png')

    # Follow the bowed ledge, rather than slicing at a fixed world Y.
    trace = np.array(trace)
    delta = trace[:,3]-trace[:,1]
    print('Front land median / p90 / max absolute error',np.nanpercentile(abs(delta),[50,90,100]))
    print('Peak above scan and position',np.nanmax(delta),trace[np.nanargmax(delta),0])
    im = Image.new('RGB',(1400,555),'white')
    draw = ImageDraw.Draw(im)
    title(40,20,'Upper rail height along the bowed front land',34)
    title(40,77,'10 mm behind the front datum    /    X from center in mm    /    Z in mm')
    for z in range(76,89,2):
        v = 470-(z-76)*25
        draw.line((90,v,1290,v),'#dce4eb')
        title(43,v-13,str(z),20)
    for x in range(-600,601,150):
        draw.line((690+x,160,690+x,470),'#dce4eb')
        title(666+x,483,str(x),20)
    for k,name in enumerate(['Scan','2CA','2CB']):
        color = [colors[1],colors[0],colors[3]][k]
        title(960+120*k,32,name,25,color)
        for a,b in zip(trace,trace[1:]):
            if np.isfinite([a[k+1],b[k+1]]).all():
                draw.line([(690+p[0],470-(p[k+1]-76)*25) for p in (a,b)],color,4)
    im.save(ROOT/'docs/renders/phase2cb_bow.png')


if __name__ == '__main__':
    main()
