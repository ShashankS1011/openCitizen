"""Facade shades, folded linen, and the woven tide hanging over the berth."""
from __future__ import annotations

import math


def drop(p,x,y,width,bottom,top,material,gather,seed):
    """A pleated curtain with a drawn-in waist. Keep each ribbon a closed
    pair of fabric faces so the other side is visible from the street.
    """
    n=max(13,round(width*27))
    sections=[]
    for j in range(n+1):
        t=j/n
        phase=math.tau*t*(width*4.8)+seed
        wave=.036*math.sin(phase)+.009*math.cos(phase*2.)
        hem=bottom+.012*math.sin(phase)+.022*t*t
        levels=[]
        for u,pinch in ((.0,.09),(.052,.105),(.19,.275),(.368,.516),(.461,.441),(.779,.053),(1.,.0)):
            length=width*(1.-pinch*gather)
            r=t**.931*length
            z=hem+u*(top-hem)
            a=y+wave*(1.-pinch*gather)+.009*math.cos(7.*u+1.77*seed)
            levels.append((x+r,a,z))
        sections.append(levels)
    for i,(a,b) in enumerate(zip(sections,sections[1:])):
        def ring(c,d):
            return [(c[0],c[1]-.006,c[2]),(c[0],c[1]+.006,c[2]),
                    (d[0],d[1]+.006,d[2]),(d[0],d[1]-.006,d[2])]
        for k in range(len(a)-1):
            mat=material if i<n-1 and k>0 else p.sand
            r=ring(a[k],a[k+1])
            s=ring(b[k],b[k+1])
            p.face((r[0],s[0],s[3],r[3]),mat)
            p.face((r[2],s[2],s[1],r[1]),mat)
            if i==0: p.face(r[::-1],mat)
            if i==n-1: p.face(s,mat)
            if k==0: p.face((r[1],s[1],s[0],r[0]),mat)
            if k==len(a)-2: p.face((r[3],s[3],s[2],r[2]),mat)
    if gather>.1:
        span=(1.-.502*gather)*width
        z=bottom+(top-bottom)*.369
        p.box(x+span*.5,y,z,span+.042,.148,.097,p.brass,cut=.033,segments=3)
        for dx in (-.025,.018):
            p.beam((x+span+dx,y+.051,z),(x+span+dx*.4+.04,y+.061,z-.191),.016,p.brass,n=6)
        p.drum(x+span+.04,y+.061,z-.238,.046,.046,.114,material,9)


def rail(p,left,right,z):
    mid=(left+right)*.5
    p.beam((left,.222,z),(right,.222,z),.043,p.brass,n=7)
    p.box(mid,.207,z+.069,right-left+.08,.13,.123,p.wood,cut=.046)
    p.box(mid,.279,z+.07,right-left+.033,.026,.043,p.brass)


def berth(p,shut):
    rail(p,.268,3.131,3.486)
    l,r,g=(1.387,1.411,.0) if shut else (.817,.554,1.)
    drop(p,.309,.228,l,.229,3.489,p.linen,g,.17)
    drop(p.moved(x=3.047,side=-1.),.0,.228,r,.219,3.489,p.linen,g,.63)


def suite(p,shut,accent):
    rail(p,3.287,9.456,3.494)
    drop(p,3.386,.213,.534 if not shut else 1.701,.197,3.497,accent,.786 if not shut else .0,1.)
    drop(p.moved(x=9.301,side=-1.),.0,.213,.899 if not shut else 1.316,.197,3.497,accent,.769,.4)
    for j in range(4):
        x=4.156+j*1.454
        bottom=2.854 if not shut else (2.531,1.719,1.666,2.614)[j]
        p.box(x,.109,(3.255+bottom)*.5,1.379,.046,3.255-bottom,p.linen)
        p.box(x,.117,bottom,1.379,.068,.057,p.brass)
        p.drum(x+.656,.127,bottom-.156,.013,.013,.299,p.wood,6)


def side(p,shut):
    # Broad return overlooking the next building. Flat timber louvres
    # angle down toward the street to shade the occupied suites.
    for i in range(4):
        x=-8.05+i*1.363
        count=((11,7,15,11) if shut else (6,3,2,3))[i]
        for j in range(count):
            z=3.114-.119*j
            q=p.moved(x=x,z=z)
            q.loft([[(a,.067,.039),(a,.184,-.038),(a,.191,-.022),(a,.073,.054)]
                    for a in (-.643,.643)],p.timber)
        for u in (-.393,.393):
            p.box(x+u,.139,3.199-.0595*count,.02,.02,.194+.119*count,p.hide)
        p.box(x,.149,3.144-count*.119,1.301,.098,.045,p.wood,cut=.019)


def awning(p,variant,accent):
    """A fabric canopy on curved folding arms, wholly over the apron."""
    w=5.513
    count=(13,11,9)[variant]
    for j in range(count):
        x0=-w*.5+w*j/count
        x1=-w*.5+w*(j+1)/count
        mat=accent if (j%2==0 or variant==2) else p.linen
        q=p.moved(x=(x0+x1)*.5)
        h=3.17
        # Front and back plies follow a shallow catenary below the sill.
        sections=[]
        for k in range(7):
            t=k/6.
            y=-.221-t*.671
            z=3.62-.428*t-.087*math.sin(math.pi*t)
            sections.append([(x0,y,z),(x1,y,z),(x1,y,z+.037),(x0,y,z+.037)])
        p.loft(sections,mat)
        q.box(.0,-.885,h-.019,w/count-.002,.04,.214,mat)
        q.elevation(.0,-.881,h-.118).drum(.0,.0,.0,w/count*.494,.094,.044,mat,16)
        if j%2==0:
            q.elevation(.0,-.905,h-.129).drum(.0,.0,.0,.032,.032,.012,p.brass,10)
    for x in (-w*.472,w*.472):
        p.beam((x,-.132,2.775),(x,-.832,3.151),.054,p.brass,n=6)
        p.beam((x,-.127,3.615),(x,-.848,3.134),.036,p.wood,n=6)
        p.box(x,-.141,3.162,.107,.101,.984,p.wood)
    p.beam((-w*.51,-.901,3.221),(w*.51,-.901,3.221),.052,p.brass,n=7)


def tide(p,accent):
    """Linear brass inset over woven stripes. A sun reflected in broken water."""
    q=p.elevation()
    q.box(.0,.0,.0,2.157,1.566,.083,p.wood,cut=.091,segments=4)
    q.rim(.0,.0,.031,2.138,1.548,.036,.082,.035,p.brass,4)
    q.box(.0,.0,.052,1.956,1.381,.029,p.linen,cut=.021)
    q.drum(.231,.176,.08,.343,.343,.022,p.orange,34)
    for i in range(13):
        a=math.pi*i/12.
        q.beam((.231+math.cos(a)*.349,.176+math.sin(a)*.349,.084),
               (.231+math.cos(a)*.429,.176+math.sin(a)*.429,.084),.019,p.brass,.017)
    for j in range(7):
        def pt(i):
            t=i/25.
            return (t*1.831-.916,-.086-.079*j+.086*math.sin(t*8.+j*.51),.093+.012*j)
        for i in range(25):
            a=pt(i)
            b=pt(i+1)
            mat=accent if j%2 else p.blue
            q.beam(a,b,.067,mat,.016)
            if j in (1,4):
                q.beam((a[0],a[1]+.038,a[2]),(b[0],b[1]+.038,b[2]),.015,p.brass,.016)



def pillow(p,size=1.):
    """Pinched corners, a broad crown and a stitched welt around the side."""
    def signed(v,exponent):
        return math.copysign(abs(v)**exponent,v)
    def outline(z,w,d):
        points=[]
        for j in range(28):
            t=math.tau*j/28.
            a,b=signed(math.cos(t),.44),signed(math.sin(t),.44)
            corner=(abs(a*b))**3
            points.append((w*a*(1.+.032*corner),d*b*(1.+.036*corner),
                           (z-.831)*(.991-.266*corner)+.831+.004*math.sin(5.*t)))
        return points
    q=p.moved(z=-.831)
    levels=[(.739,.189,.112),(.774,.314,.202),(.813,.39,.251),(.837,.418,.263),
            (.862,.421,.271),(.917,.397,.257),(.969,.349,.233),(1.013,.264,.163),
            (1.038,.146,.093),(1.046,.046,.035)]
    q.loft([outline(z,w*size,d) for z,w,d in levels],p.wall)
    q.loft([outline(.839,.437*size,.286),outline(.855,.441*size,.287)],p.linen)
    q.loft([outline(.845,.443*size,.291),outline(.852,.443*size,.291)],p.sand)


def turn_down(p,material):
    """A tucked cover, a soft fold and a woven runner over the feet.
    Rounded corners let both layers drop over the edges of the mattress.
    Each pair of exposed layers closes at the hem instead of using two-sided
    shading or adding collision on the fabric.
    """
    section=[(-1.063,.506),(-1.072,.695),(-1.065,.767),(-1.04,.838),(-.992,.876),(-.911,.901)]
    line=[*section,*[(j*.103,.91) for j in range(-8,9)],*[(-x,z) for x,z in section[::-1]]]

    def cloth(start,end,dz,rows,col,drop):
        ribbons=[]
        for j,t in enumerate(rows):
            y=start+t*(end-start)
            wire=[]
            for i,(x,z) in enumerate(line):
                phase=math.sin(x*12.7+y*3.572+.43)+math.cos(y*6.3-x*4.1)
                waviness=.007*phase+.009*math.sin(x*7.01+y*.33)
                edge=max(.0,(abs(x)-.92)/.148)
                r=x+edge*math.copysign(.006+dz*.456,x)+edge*waviness*.348
                h=z+dz+waviness+.024*math.sin(t*math.pi)
                if drop:
                    h+=drop*math.sin(math.pi*t)
                if start< -1.01:
                    h-=.052*math.exp(-t*34.)
                wire.append((r,y+.007*math.cos(x*8.9+y*1.73)+.026*math.sin(x+.03),h))
            ribbons.append(wire)
        def under(v):
            return v[0]*.989,v[1],v[2]-.022
        for j,(a,b) in enumerate(zip(ribbons,ribbons[1:])):
            for i in range(len(a)-1):
                slot=col[j]
                p.face((a[i],a[i+1],b[i+1],b[i]),slot)
                p.face((under(a[i]),under(b[i]),under(b[i+1]),under(a[i+1])),slot)
                if i==0:
                    p.face((a[i],b[i],under(b[i]),under(a[i])),slot)
                if i==len(a)-2:
                    p.face((a[i+1],under(a[i+1]),under(b[i+1]),b[i+1]),slot)
                if j==0:
                    p.face((a[i],under(a[i]),under(a[i+1]),a[i+1]),slot)
                if j==len(ribbons)-2:
                    p.face((b[i],b[i+1],under(b[i+1]),under(b[i])),slot)
    cloth(-1.173,.394,.0,(.0,.021,.084,.24,.43,.61,.718,.831,.94,1.),
          [p.linen]*9,.0)
    cloth(.101,.409,.039,(.0,.061,.269,.528,.868,.957,1.),
          [p.linen,p.wall,p.wall,p.wall,p.wall,p.sand],.031)
    cloth(-1.023,-.448,.038,(.0,.12,.161,.21,.487,.773,.817,.878,1.),
          [material,p.hide,p.sand,material,material,p.sand,p.hide,material],.006)

