"""Transfer trusses tying the upper gallery to the walls of the four mills."""
from ..nightlane.metal import cubic
from math import ceil, hypot


def ferrule(p,r,mat=None,studs=8):
    # Along the fitting's +Z axis. Flanges capture the rolled tube and
    # each pair of bolts has a return plate on the far side.
    p.drum(0.,0.,0.,r*1.434,r*1.434,r*.548,p.graphite if mat is None else mat,16)
    p.drum(0.,0.,0.,r*1.46,r*1.46,r*.157,p.bronze,16)
    for i in range(studs):
        p.moved(yaw=360*i/studs).drum(1.21*r,0,0,.123*r,.123*r,.712*r,p.steel,6)


def beam_arc(p,knots,width,thick,material):
    # In a vertical plane along local X, turned to lie across each bent.
    rows=[]
    end=len(knots)-1
    for i,(x,y,z) in enumerate(knots):
        a=knots[max(0,i-1)]
        b=knots[min(end,i+1)]
        length=hypot(b[2]-a[2],b[0]-a[0])
        u,v=(b[0]-a[0])/length,(b[2]-a[2])/length
        rows.append([(x-v*t,y+w,z+u*t)
                     for w,t in ((-width/2,-thick/2),(width/2,-thick/2),
                                 (width/2,thick/2),(-width/2,thick/2))])
    p.loft(rows,material)


def bent(p,depth,head,left):
    """A pair of return trusses. The curve comes from the line of force
    between the shroud on the facade and a bearing on the distributor."""
    sill=11.526
    height=head+3.256
    # Full-height machine shoe against the occupied host. Penetrate the
    # weatherproofing to the depth of the concrete service wall.
    q=p.moved(depth,0.,0.)
    q.box(.866,0.,height*.5+1.97,3.952,4.427,height-2.651,q.graphite,cut=.586,segments=3)
    q.box(-.978,0.,height*.5+1.86,.875,3.797,height-1.87,q.slate,cut=.311,segments=3)
    q.box(-1.431,0.,height*.5+1.848,.307,2.696,height-2.849,q.tire,cut=.139)
    q.box(-1.623,0.,height+.177,.771,3.937,2.318,q.armour,cut=.351)
    q.box(-1.938,0.,height+.473,.719,2.237,1.161,q.graphite,cut=.243)
    # The thermal indicator reads as a single recessed strip at distance.
    for s in (-1,1):
        q.box(-1.527,s*1.654,.503*height+2.23,.266,.319,height-3.367,q.bronze)
        q.box(-1.621,s*1.648,.533*height+2.231,.173,.184,height-4.43,q.honey)
        q.box(-.556,s*2.24,head*.462+2.743,1.449,.489,head-1.83,q.graphite,cut=.144)
        q.box(-.583,s*2.526,head*.617+2.103,1.077,.272,.422*head,q.orange)
        q.box(-1.476,s*1.364,height+.733,1.04,.459,1.943,q.slate,cut=.196)
    for i in range(ceil((head-2.15)/1.513)):
        q.box(-1.644,0.,3.62+1.366*i,.399,2.359,.311,q.slate,cut=.069)
    # The arch hangs entirely inboard of the railing clearance. It splits
    # at the head into separate compression chords with copper cap strips.
    for side in (-1,1):
        o=p.moved(y=side*.883)
        span=depth-1.364-sill
        lower=(sill,0.,3.18)
        a=(sill+.038,0.,head*.724)
        b=(sill+span*.427,0.,head-.236)
        z=(depth-1.34,0.,head-.236)
        base=cubic(lower,a,b,z,n=15)
        cap=cubic((sill-.124,0,4.187),(sill-.358,0.,head*.952),
                  (sill+span*.46,0.,head+2.189),(depth-1.063,0.,head+2.189),n=15)
        beam_arc(o,base,.422,.627,p.slate)
        beam_arc(o,cap,.28,.397,p.graphite)
        beam_arc(o.moved(y=side*.213),base,.078,.182,p.bronze)
        beam_arc(o.moved(y=side*.161),cap,.112,.121,p.armour)
        for i in range(1,len(base)-1):
            o.beam(base[i],cap[i],.198,p.graphite,.279)
            o.beam(base[i],cap[i+1],.12,p.steel,.131)
            if i%4==0:
                c=o.along(base[i],base[i+1])
                c.box(0.,0.,0.,.667,.871,.168,p.tire,cut=.067)
        o.box(sill,0.,1.34,.568,.733,5.716,o.graphite,cut=.168,segments=2)
        o.box(sill-.248,0.,1.392,.263,.478,4.121,o.armour,cut=.128)
        o.box(sill-.38,0.,1.579,.056,.133,2.746,o.orange)
        o.box(sill-.421,0.,2.43,.061,.088,.882,o.honey)
        o.box(sill+.267,0.,-1.282,1.303,.872,1.346,o.slate,cut=.248)
        for h in (-.67,.36,3.08):
            o.box(sill,0.,h,.887,.936,.296,o.graphite,cut=.217)
            o.box(sill-.434,0.,h,.108,.475,.158,o.steel)
    # Curved insulated lines with parallel runs, held on U-shaped yokes.
    # A drooping feed hangs below the paired rigid pressurised lines.
    for side in (-1,1):
        path=cubic((sill+.287,.302*side,3.742),(sill+.352,.302*side,head*.692),
                      (sill+span*.497,.302*side,head-1.08),
                      (depth-.456,.302*side,head-1.08),n=18)
        at_side=p.moved()
        at_side.cable(path,.53,p.bronze if (side>0)==left else p.slate,14)
        for j in (1,5,10,14):
            ferrule(p.along(path[j],path[j+1]),.266)
        p.drum(sill+.287,.302*side,1.522,.265,.265,4.453,p.bronze,12)
        p.drum(sill+.287,.302*side,3.358,.359,.359,.797,p.graphite,12)
    p.solid(11.61,0.,1.27,1.11,2.592,3.24,cut=.114)
    for t in (0.,.498,1.):
        i=int(t*(len(base)-2))
        p.beam((base[i][0],-.894,base[i][2]),(base[i][0],.894,base[i][2]),.26,p.slate,.243)
    for k in range(3):
        u=(k-1)*.149
        p.cable(cubic((sill,-.591+u,5.27),(sill+.949,-.529+u,3.27-.39*k),
                      (depth-2.643,-.512+u,3.21-.40*k),(depth-1.168,-.513+u,head-1.95),14),
                .059 if k else .106,p.tire if k else p.bronze,7)


BENTS=((13.,22.62,15.3),(123.,22.07,12.77),(166.,20.57,9.7),
       (241.,24.64,8.78),(308.,28.16,10.263))


def feet(centre):
    from .plans import Axis
    for angle,_,_ in BENTS:
        yield Axis(*centre,angle).subframe(11.61,0.)


def vault(m):
    p=m.moved(141.,40.)
    # At each of these bearings the chord is rooted in an existing tower.
    # Rise and pitch follow each tower's actual height and setback.
    for j,(angle,reach,height) in enumerate(BENTS):
        bent(p.moved(yaw=angle),reach,height,j in (0,3))

