"""Passage of the terns, a layered enamel and gilt relief for the narrow return.

A coloured reduction in the reading cradle is drawn from the same forms.
Measures use the centre of the panel. X is across the arch, Y is up,
positive Z towards the visitor. All the artwork is solid or applied
relief in the established library palette. It has no separate bitmap.
"""
from __future__ import annotations

import math

from Tools.world.orbital_decks.parts import Part

from ..reading.forms import bezier, face, stripe, sweep, washer
from ..reading.tide import relief


def arch(r,base,centre,z,n=36):
    bottom=[(-r,base+.099),(-r+.099,base),(r-.099,base),(r,base+.099)]
    return [(x,y,z)for x,y in bottom]+[
        (r*math.cos(math.pi*i/n),centre+r*math.sin(math.pi*i/n),z)for i in range(n+1)]


def frame(m,small):
    # Curved top, clipped lower corners and an inset cove at the glass line.
    n=16 if small else 44
    def edge(r,z):
        return arch(r,-.982-r,1.082,z,n)
    m.loft([edge(1.166,-.043),edge(1.199,.011),edge(1.199,.147),
            edge(1.148,.178)],m.wood)
    m.loft([edge(1.147,.143),edge(1.147,.214),edge(1.102,.231),
            edge(1.073,.216),edge(1.073,.179),edge(1.147,.143)],
           m.brass,caps=False)
    m.loft([edge(1.071,.155),edge(1.071,.210),edge(1.009,.192),
            edge(1.008,.096),edge(1.071,.155)],m.bronze,caps=False)
    m.loft([edge(1.009,.188),edge(1.009,.205),edge(.997,.211),
            edge(.997,.182),edge(1.009,.188)],m.warm,caps=False)
    m.face(arch(1.,-1.982,1.082,.202,n),m.cobalt)
    if small:
        return
    for side in (-1.,1.):
        q=m.moved(side=side)
        q.box(1.184,-.402,.122,.086,2.944,.172,m.bronze,cut=.039,segments=3)
        q.box(1.188,-.399,.224,.026,2.713,.036,m.brass)
        for j in range(5):
            y=-1.732+j*.681
            q.box(1.194,y,.203,.098,.041,.092,m.cobalt,cut=.012)
            washer(q,1.189,y,.248,.019)
        q.box(.446,-2.092,.226,.736,.013,.009,m.hull)


class Tile:
    def __init__(self,m,small):
        self.m=m
        self.small=small

    def band(self,a,b,z,slot,depth=.0,edge=None):
        # Front is cut between two Beziers. Edge facets follow the cut,
        # independently of the number of points along the silhouette.
        m=self.m
        def closed(seq):
            area=sum(x*yy-xx*y for (x,y),(xx,yy) in zip(seq,seq[1:]+seq[:1]))
            return seq if area>0. else seq[::-1]
        for i in range(1,len(a)):
            row=closed([a[i-1],a[i],b[i],b[i-1]])
            m.face([(x,y,z)for x,y in row],slot)
        if not self.small:
            # No shapes float on an invisible pane. Return each piece
            # to the enamel bed, even where a side view opens a gap.
            path=closed(a+b[::-1])
            depth=max(depth,z-.199)
            m.band([(x,y,z-depth) for x,y in path],[(x,y,z) for x,y in path],
                   edge if edge is not None else slot)

    def plume(self,upper,lower,z,slot,thickness=.0,edge=None,count=11):
        n=5 if self.small else count
        self.band(bezier(*upper,n),bezier(*lower,n),z,slot,thickness,edge)

    def disc(self,x,y,r,z,slot,t=.006):
        n=20 if self.small else max(12,min(64,round(r*129.)))
        if self.small:
            self.m.face([(x+r*math.cos(math.tau*i/n),y+r*math.sin(math.tau*i/n),z)
                         for i in range(n)],slot)
            return
        t=max(t,z-.199)
        self.m.drum(x,y,z-t*.5,r,r,t,slot,n=n)

    def stroke(self,a,w,z,slot):
        if self.small:
            stripe(self.m,[(x,y,z)for x,y in a],w,slot)
            return
        left=[]
        right=[]
        for i,(x,y) in enumerate(a):
            x0,y0=a[max(i-1,0)]
            x1,y1=a[min(i+1,len(a)-1)]
            s=w*.5/math.hypot(x1-x0,y1-y0)
            left.append((x-s*(y1-y0),y+s*(x1-x0)))
            right.append((x+s*(y1-y0),y-s*(x1-x0)))
        self.band(left,right,z,slot,edge=self.m.bronze)

    def portrait(self):
        m=self.m
        self.disc(-.217,1.071,.659,.212,m.brass,.018)
        self.disc(-.217,1.071,.627,.219,m.warm,.011)
        self.disc(-.217,1.071,.594,.224,m.sand,.008)
        # A cold moon in front of the warm disc. The point where the
        # wing cuts the crescent stays dark even under a bright skylight.
        self.disc(-.393,1.277,.461,.231,m.cobalt,.009)
        if not self.small:
            sweep(m,-.217,1.071,.222,.736,.012,17.,188.,m.brass,48)
            ticks=[(.571,1.771),(.427,1.822),(.0,1.942),(-.346,1.866),
                   (-.219,1.672),(-.428,1.394),(-.765,1.292)]
            self.stroke(ticks,.005,.235,m.brass)
            for j,(x,y) in enumerate(ticks):
                self.disc(x,y,.016 if j%2 else .025,.237,m.wall if j%3 else m.warm)
        # Long cloud tails showing through the two wings.
        for j,(x,y,w,h) in enumerate(((-.699,.982,.44,.052),(.716,.946,.405,.044),
                                     (.806,.871,.255,.027),(-.832,.298,.254,.046))):
            self.plume(((x-.5*w,y),(x-.12*w,y+1.38*h),(x+.15*w,y+.66*h),(x+.5*w,y)),
                       ((x-.5*w,y),(x-.15*w,y-.15*h),(x+.26*w,y-.11*h),(x+.5*w,y)),
                       .232+j*.001,m.brass if j in (0,3) else m.wall)
        self.roadstead()
        self.channel()
        self.tern()

    def tern(self):
        # Projected bank of the two wings. Primaries separate at the
        # trailing edge, with a fine, warm return on the side of the cut.
        m=self.m
        self.plume(((-.183,.701),(-.372,.947),(-.451,1.232),(-.826,1.56)),
                   ((.086,.646),(-.175,1.069),(-.24,1.241),(-.826,1.56)),
                   .284,m.blue,.055,m.bronze,16)
        self.plume(((-.163,.724),(-.389,1.096),(-.531,1.382),(-.826,1.56)),
                   ((-.11,.762),(-.279,1.081),(-.53,1.384),(-.826,1.56)),.287,m.wall)
        self.plume(((.117,.661),(.315,.625),(.583,.671),(.895,.838)),
                   ((.176,.563),(.336,.522),(.681,.581),(.895,.838)),.283,m.wall,.039,m.brass)
        self.plume(((.139,.588),(.302,.575),(.498,.484),(.803,.427)),
                   ((.11,.552),(.243,.466),(.465,.329),(.803,.427)),.302,m.hull,.04,m.brass)
        self.plume(((.192,.549),(.358,.495),(.579,.441),(.803,.427)),
                   ((.192,.54),(.4,.425),(.61,.387),(.803,.427)),.306,m.blue)
        # Wings fold behind the bird's breast. The tiny black cap and red
        # bill break the white silhouette without a dark outline over it.
        self.plume(((-.524,.648),(-.441,.85),(-.224,.764),(-.09,.711)),
                   ((-.524,.637),(-.422,.541),(-.429,.459),(-.09,.451)),
                   .319,m.wall,.084,m.brass,18)
        self.plume(((-.09,.711),(.012,.666),(.171,.623),(.351,.606)),
                   ((-.09,.451),(.09,.441),(.213,.474),(.351,.606)),
                   .319,m.wall,.084,m.brass)
        self.plume(((-.442,.566),(-.187,.413),(.084,.499),(.323,.586)),
                   ((-.442,.566),(-.232,.365),(.129,.407),(.323,.586)),
                   .322,m.hull)
        self.plume(((-.542,.644),(-.45,.821),(-.219,.795),(-.143,.723)),
                   ((-.536,.633),(-.445,.719),(-.373,.575),(-.143,.723)),
                   .327,m.graphite,.014,m.bronze,15)
        self.plume(((-.858,.541),(-.792,.577),(-.612,.63),(-.492,.668)),
                   ((-.858,.541),(-.681,.583),(-.581,.56),(-.492,.619)),
                   .332,m.red,.047,m.bronze)
        self.disc(-.409,.699,.024,.336,m.brass)
        self.disc(-.409,.699,.016,.338,m.black)
        if not self.small:self.disc(-.416,.707,.005,.34,m.white)
        # Separate enamel feather cuts make the upper wing legible
        # through the olive canopy from the west aisle.
        self.plume(((-.211,.611),(.036,1.094),(.166,1.395),(.798,1.683)),
                   ((.203,.612),(.405,.825),(.416,1.238),(.798,1.683)),
                   .359,m.wall,.118,m.brass,19)
        self.plume(((-.15,.612),(.184,.621),(.372,1.104),(.688,1.521)),
                   ((.184,.597),(.353,.711),(.515,1.155),(.688,1.521)),
                   .365,m.hull)
        for i in range(4 if self.small else 8):
            u=i/(3. if self.small else 7.)
            x,y=.795-u*.411,1.695-u*.683
            start=(.187-.21*u,.821-.168*u)
            self.plume((start,(.282-.067*u,.932),(.359-.124*u,1.195-.385*u),(x,y)),
                       ((start[0]+.014,start[1]),
                        (.314-.048*u,.84),(.459-.161*u,1.173-.406*u),(x,y)),
                       .37+.002*i,m.blue if i%2==0 else m.wall)
        if not self.small:
            crest=bezier((-.192,.69),(.118,1.154),(.18,1.306),(.736,1.653),26)
            self.stroke(crest,.011,.39,m.brass)
            self.stroke([(-.5,.64),(-.571,.607),(-.735,.575)],.004,.343,m.bronze)

    def roadstead(self):
        m=self.m
        for layer,(elevations,slot) in enumerate((
            ((.461,.449,.306,.424,.317,.386,.512,.417,.284,.311,.429,.353,.606,.515,.463),m.hull),
            ((.341,.293,.206,.278,.212,.17,.266,.289,.207,.126,.281,.219,.295,.381,.342),m.blue),
            ((.174,.132,.124,.121,.068,.012,.071,.021,-.012,.029,.118,.154,.106,.116,.165),m.cobalt))):
            # Staggered edges read as separate cuts from the side.
            r=.998-.006*layer
            row=[(r*(-1.+i/7.),h)for i,h in enumerate(elevations)]
            z=.239+.009*layer
            self.band(row,[(x,-.31+.003*layer)for x,_ in row],z,slot,.017,slot)
        # Spires of the city follow the distant bank. Each near pylon
        # is split longitudinally so it reads as an arch in silhouette.
        if not self.small:
            for j in range(17):
                x=-.951+.117*j
                h=.152+.097*math.sin(x*17.41)+.043*math.cos(x*31.)
                face(m,x,.5*h-.026,.252,.072,h+.162,m.bronze if j%3 else m.wall)
                if j%4:
                    face(m,x,.144+h*.38,.254,.019,.119,m.brass)
        for x,h,b,width in ((-.649,.149,-.239,.042),(.484,.37,-.327,.057)):
            for sign in (-1.,1.):
                peak=(x+.024*sign,h)
                foot=(x+.078*sign,b)
                self.stroke([foot,(x+.045*sign,-.018),peak],width,.284,m.bronze)
                if not self.small:
                    self.stroke([foot,(x+.045*sign,-.018),peak],.011,.288,m.brass)
            self.disc(x,h,.061,.292,m.brass)
            self.disc(x,h,.031,.302,m.warm)
        main=bezier((-.649,.144),(-.345,-.089),(.0,-.138),(.484,.371),13)
        self.stroke(main,.023,.298,m.graphite)
        self.stroke([(-1.,-.027),(-.654,.161)],.019,.298,m.graphite)
        self.stroke([(.475,.37),(.999,.053)],.021,.299,m.graphite)
        for i,(x,y) in enumerate(main[1:-1]):
            rail=(x*.047)-.095
            if y-rail>.033 and (i%2 or not self.small):
                face(m,x,.5*(rail+y),.284,.009 if not self.small else .017,y-rail,m.bronze)
        self.stroke([(-1.,-.144),(1.,-.05)],.081,.307,m.graphite)
        self.stroke([(-1.,-.119),(1.,-.025)],.016,.31,m.brass)
        for j in range(7 if not self.small else 3):
            x=-.946+j*.245
            face(m,x,-.048+x*.047,.313,.113,.022,m.warm)



    def channel(self):
        m=self.m
        # The lower leaf is a rake of shifting tidal bands.
        face(m,.0,-1.113,.266,1.982,1.735,m.cobalt)
        for j,(slot,depth) in enumerate(((m.blue,.009),(m.cobalt,.008),
                                        (m.darkport,.021),(m.blue,.016))):
            z=.276+j*.014
            pts=[(x,-.227-.373*j+.12*math.sin(x*3.47+j*.9)+.087*x)
                 for x in ((i/20.-1.)*(1.-.005*j)for i in range(41))]
            self.band(pts,[(x,-1.822+j*.007+.055*math.sin(17*x))for x,_ in pts],
                      z,slot,depth,m.bronze)
            self.stroke(pts,.017,z+.004,m.wall if j==1 else m.brass)
        # Reflected eclipse. The lengths, offsets and breaks vary all
        # the way down. A soft line of ripples passes behind the launch.
        for j in range(19 if not self.small else 11):
            f=j/(18. if not self.small else 10.)
            y=-.263-1.457*f
            w=.082+.14*f+.07*abs(math.sin(j*1.973))
            x=-.214+.144*f+.05*math.cos(j*1.43)
            pts=[(x+w*(k-5.)*.17,y+.007*math.sin(k*.48+j))for k in range(11)]
            self.stroke(pts,.023+.021*(j%2),.329,
                        m.brass if j%3 else m.warm if j<5 else m.hull)
            if not self.small and j%2:
                self.stroke([(x+.941*w,y+.03),(x+1.35*w,y+.022)],.012,.331,m.wall)
        boat=((-1.,.0,.091),(-.737,-.122,.086),(.192,-.144,.093),(.639,-.096,.122),
              (.899,.006,.184),(1.,.156,.219))
        f=m.moved(.112,-.889,.344)
        # Same dark hull and deck humps as the large scale model.
        relief(f,.0,.0,.0,[(x*.528,b*.528,h*.528)for x,b,h in boat],.031,m.graphite)
        face(f,-.084,.093,.033,.714,.116,m.bronze)
        face(f,-.078,.156,.043,.803,.037,m.hull)
        face(f,-.213,.186,.037,.182,.049,m.graphite)
        for j in range(6):
            face(f,-.367+.114*j,.088,.038,.081,.058,m.warm if j%3 else m.wall)
        stripe(f,[(-.468,.04,.049),(.212,.047,.049),(.39,.058,.049),(.518,.104,.049)],
               .014,m.brass)
        # A hairline foamy wake extending behind the bow.
        a=bezier((.637,-.834),(.091,-.956),(-.429,-.875),(-.981,-1.177),17)
        b=bezier((.637,-.834),(.236,-.989),(-.216,-.946),(-.981,-1.177),17)
        self.band(a,b,.411,m.hull)
        self.stroke([(-.884,-1.169),(-.554,-1.077),(-.29,-1.04)],.014,.415,m.brass)
        # Crossing reeds in front of the water. Only the foreground leaves
        # project past the level of the boat, with dark roots inside the sill.
        for side in (-1.,1.):
            for j in range(4 if not self.small else 2):
                x=(.699+.071*j)*side
                ht=.612+.283*math.sin(.837*j+.494*side)
                y=-1.925+ht
                x1=x-side*(.115+.113*math.cos(j+side))
                x2=x-side*(.243+.177*math.cos(j*.68-.74))
                a=(x,-1.931)
                self.plume((a,(x,-1.692),(x1,y-.374),(x2,y)),
                           ((x-.077*side,-1.931),(x-.039*side,-1.63),
                            (x1-.149*side,y-.095),(x2,y)),
                           .427+j*.011,m.brass if j%3==1 else m.graphite,.041,m.bronze)
                if not self.small and j%3!=1:
                    self.stroke(bezier(a,(x-.04*side,-1.665),(x1-.036*side,y-.273),
                                       (x2,y),13),.009,.43+j*.011,m.brass)
        self.stroke([(-.972,-1.929),(.972,-1.929)],.026,.468,m.bronze)


def panel(m,small=False):
    frame(m,small)
    inset=Part(m.mesh,lambda x,y,z:m.pt(.972*x,.974*y,z),m.flip)
    Tile(inset,small).portrait()


def reduction(m):
    panel(Part(m.mesh,lambda x,y,z:m.pt(.066*x,.066*y,.028*z),m.flip),True)


def build(m):
    # Opaque limestone at x=-13.960 behind this recess. Both framed
    # archive returns and the projecting upper valance remain intact.
    base=m.moved(-13.946,4.768,4.814,yaw=90.).elevation()
    q=Part(m.mesh,lambda x,y,z:base.pt(x,y,.537*z),m.flip)
    panel(q)
    # The hardware extends into the actual wall. The curved transom,
    # the deep sill below and twin hold-down fittings carry the weight.
    for s in (-1.,1.):
        for z in (-1.903,.928):
            x=1.194*s
            q.box(x,z,.013,.17,.411,.119,m.bronze,cut=.051)
            q.box(x,z,.066,.176,.323,.076,m.cobalt,cut=.052)
            washer(q,x,z+.12,.106,.027)
    q.box(.0,-2.239,.069,2.452,.181,.239,m.wood,cut=.043,segments=3)
    q.box(.0,-2.244,.197,2.493,.056,.065,m.brass,cut=.022)
    q.box(.0,-2.216,.228,2.425,.014,.02,m.warm)
    # Lamellar footing folds into the timber plinth. Ends short of
    # the west bookcases on the south and the corner planter north.
    for j in range(14):
        x=(j-6.5)*.16
        h=.982-.208*math.sin(j*.82)**2
        q.box(x,-2.283-h*.5,.025,.131,h,.111,m.wood,cut=.026)
        q.box(x,-2.412,.086,.017,.163,.029,m.brass)
    q.box(.0,-3.286,.031,2.318,.136,.157,m.bronze,cut=.041)
