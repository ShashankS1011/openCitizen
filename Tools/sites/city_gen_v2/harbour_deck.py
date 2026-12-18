"""Replace the bare carrier aprons with a graded, inset deck.

Each face belongs to exactly one fitted land, joint, bezel or drain. Heights
never cross the ship plane. The simulation uses the independent original
octagon. Existing clamps, lamps and approach rings remain above the deck.
"""
from __future__ import annotations

from math import cos, hypot, pi, sin


def _rect(x0, x1, y0, y1, z, cut=0.):
    if cut == 0.:
        return [(x0,y0,z), (x1,y0,z), (x1,y1,z), (x0,y1,z)]
    return [(x0+cut,y0,z), (x1-cut,y0,z), (x1,y0+cut,z), (x1,y1-cut,z),
            (x1-cut,y1,z), (x0+cut,y1,z), (x0,y1-cut,z), (x0,y0+cut,z)]


class _Deck:
    def __init__(self, mesh, slots, pt):
        self.mesh, self.pt, self.quarter = mesh, pt, 0
        self.alloy = slots["mn_rail_deck"]
        self.iron = slots["mn_drain_grate"]
        self.seal = slots["mer_seam_dark"]
        self.slate = slots["door_titanium_frame"]
        self.granite = slots["mer_plaza_granite"]
        self.ballast = slots["mer_industrial_deck"]
        self.pearl = slots["mn_sidewalk_curb"]
        self.lamp = slots["sub_emi_cyan"]
        self.amber = slots["sub_emi_warm"]
        self.brass = slots["mer_gold_trim"]
        self.paint = slots["accent_teal"]
        self.chalk = slots["mn_stair_stone"]

    def face(self, points, slot):
        c,s = ((1,0),(0,1),(-1,0),(0,-1))[self.quarter]
        self.mesh.face([self.pt(c*x-s*y,s*x+c*y,z) for x,y,z in points],slot,collide=False)

    def band(self, outer, inner, slot):
        """Inset a ring without a polygon covering the space inside it."""
        if len(outer)==4 and len(inner)==8:
            outer = [p for p in outer for _ in range(2)]
            outer = outer[1:]+outer[:1]
        if len(outer)!=len(inner):
            raise ValueError("Incompatible rims")
        for i,b in enumerate(outer):
            a = outer[i-1]
            self.face(([a,b] if a!=b else [b])+[inner[i],inner[i-1]], slot)

    def plate(self,x0,x1,y0,y1,coat,*,cut=.09,cover=False,lip=None):
        outer = _rect(x0,x1,y0,y1,-.013)
        first = _rect(x0+.011,x1-.011,y0+.011,y1-.011,-.013,cut)
        top = _rect(x0+.028,x1-.028,y0+.028,y1-.028,0.,cut-.01)
        self.band(outer,first,self.seal)
        self.band(first,top,self.iron if lip is None else lip)
        if not cover:
            self.face(top,coat)
            return
        # Captive socket inside a bevelled access plate. The yellow metal
        # key is below the surface, with two opposed shoulders to grip it.
        x,y = (x0+x1)*.5,(y0+y1)*.5
        def port(r,c,z):
            return _rect(x-r,x+r,y-r,y+r,z,c)
        last = top
        for material,corners in ((coat,port(.37,.207,0.)), (self.alloy,port(.326,.177,-.008)),
                                 (self.seal,port(.292,.160,-.018)), (self.slate,port(.247,.136,-.003)),
                                 (self.iron,port(.135,.071,-.003))):
            self.band(last,corners,material)
            last=corners
        self.face(last,self.brass)

    def intaglio(self,x0,x1,y0,y1,finish,flag,*,rail=False):
        """A flush recessed guide vent. All of the fins sit inside the panel."""
        mid = .5*(x0+x1)
        side = 1 if mid>0. else -1
        width,depth = x1-x0,y1-y0
        xc = mid + side*.063*width
        yc = y0+depth*(.39 if rail else .5)
        w = width*(.272 if rail else .305)
        h = .186 if rail else .267
        def inset(a,b,z,c):
            return _rect(xc-a,xc+a,yc-b,yc+b,z,c)
        prev = _rect(x0,x1,y0,y1,-.013)
        for end,coat in (
            (_rect(x0+.013,x1-.013,y0+.013,y1-.013,-.013,.212),self.seal),
            (_rect(x0+.033,x1-.033,y0+.033,y1-.033,0.,.201),self.iron),
            (inset(w+.16,h+.16,0.,.195),finish),
            (inset(w+.123,h+.123,-.008,.166),self.iron),
            (inset(w+.103,h+.103,-.008,.151),self.seal),
            (inset(w+.083,h+.083,0.,.136),self.alloy),
            (inset(w+.028,h+.028,0.,.081),self.slate if rail else self.brass),
            (inset(w,h,-.018,.055),self.iron)):
            self.band(prev,end,coat)
            prev=end
        # Fan out in both directions from a plain unbroken throat.
        a,b = xc-w,xc+w
        u,v = yc-h,yc+h
        self.face([(a+.055,u,-.018),(b-.055,u,-.018),
                   (b,u+.055,-.018),(a,u+.055,-.018)],self.seal)
        self.face([(a,v-.055,-.018),(b,v-.055,-.018),
                   (b-.055,v,-.018),(a+.055,v,-.018)],self.seal)
        size = (b-a)/15.
        points = [a+i*size for i in range(16)]
        for j,(left,right) in enumerate(zip(points,points[1:])):
            port = j if side>0 else 14-j
            field = _rect(left,right,u+.055,v-.055,-.018)
            if port in (0,1,14):
                self.face(field,self.iron if port else flag)
            elif port==2:
                self.face(field,self.seal)
            else:
                inset_face = _rect(left+.029,right-.029,u+.069,v-.069,-.005)
                self.band(field,inset_face,self.seal if port%4 else self.iron)
                self.face(inset_face,self.alloy if port%4 else self.slate)

    def stripe(self,a,b,y,finish):
        """A structural colour strip with a three-bar anticipation mark."""
        # Long diagonals are solid paint edges, never coplanar overlays.
        side = -1 if (a+b)<0 else 1
        for i,(dx,dy,coat) in enumerate(((0.,.044,self.slate),(.044,.105,finish),
                                         (.105,.367,self.slate),(.367,.42,self.iron))):
            u,v=y+dx,y+dy
            if i!=2:
                self.face(_rect(a,b,u,v,-.013),coat)
                continue
            x = a+.22 if side<0 else b-1.604
            pos=[(a,a),(x,x+side*.133)]
            inks=[self.slate]
            for j in range(3):
                x+=.202
                pos.append((x,x+side*.133))
                x+=.121
                pos.append((x,x+side*.133))
                inks.extend((self.pearl if j<2 else finish,self.slate))
            pos.append((b,b))
            inks.append(self.slate)
            for ((l0,l1),(r0,r1)),ink in zip(zip(pos,pos[1:]),inks):
                self.face([(l0,u,-.013),(r0,u,-.013),(r1,v,-.013),(l1,v,-.013)],ink)

    def thrust(self,h):
        """Round replaceable refractory tiles bounded by the service grid."""
        rim = .4*h
        sides = 96
        a = [-pi*.25+2.*pi*j/sides for j in range(sides)]
        circle = [(cos(q),sin(q)) for q in a]
        edge = [(x*rim/max(abs(x),abs(y)),y*rim/max(abs(x),abs(y)),-.013) for x,y in circle]

        def ring(radius,height):
            return [(x*radius,y*radius,height) for x,y in circle]

        for r,z,coat in ((.388*h,0.,self.ballast),(.377*h,0.,self.alloy),(.369*h,-.012,self.iron),
                         (.344*h,-.012,self.slate),(.337*h,0.,self.iron),(.321*h,0.,self.alloy),
                         (.296*h,0.,self.ballast),(.285*h,-.013,self.iron),(.082*h,-.013,self.slate),
                         (.072*h,0.,self.alloy),(.068*h,0.,self.slate)):
            inside = ring(r,z)
            if r==.082*h:
                # Replaceable carbon staves dovetail into the central grid.
                # Offset adjacent courses to avoid one continuous radial seam.
                for j,(radius,layer,depth) in enumerate((
                    (.273,self.iron,-.002),(.258,self.slate,-.002),(.251,self.iron,-.011),
                    (.227,self.slate,-.001),(.219,self.iron,-.014),(.195,self.slate,0.),
                    (.186,self.iron,-.012),(.152,self.slate,0.),(.142,self.iron,-.013),
                    (.130,self.alloy,-.006),(.113,self.slate,-.006),(.082,self.iron,-.013))):
                    next_edge = ring(radius*h,depth)
                    for i,b in enumerate(edge):
                        k = (i+j//2%2)%12
                        slot = layer
                        if j in (1,3,5,7,10):
                            if not k%4:
                                slot=self.seal
                            elif k in (1,2) and j==1:
                                slot=self.brass
                            elif k in (6,7):
                                slot=self.iron
                        self.face([edge[i-1],b,next_edge[i],next_edge[i-1]],slot)
                    edge=next_edge
            elif r==.344*h:
                for i,b in enumerate(edge):
                    index=i%12
                    slot=(self.seal if index in (0,11) else self.paint if index in (4,5) else coat)
                    self.face([edge[i-1],b,inside[i],inside[i-1]],slot)
            else:
                self.band(edge,inside,coat)
            edge = inside
        self.face(edge,self.iron)

    def registration(self,h,berth):
        """Bed the ceramic digits in a graphite and steel keel."""
        from .landing_marks import registration
        inner, panels = registration(berth)
        for face, ink in panels:
            self.face([(x*h, y*h, 0.) for x, y in face], self.chalk if ink else self.seal)

        # Cut off the corners where diagonal service runs step out to the
        # hull, and keep two bright lead-in strips well outside the glyphs.
        rect = _rect(-.4,.4,-1.,-.4,-.013)
        prev = [(x*h,y*h,z) for x,y,z in rect]
        bevel = _rect(-.4,.4,-1.,-.4,0.,.092)
        for blend, z, layer in ((.00,-.013,self.seal),(.04,0.,self.iron),(.28,0.,self.slate),
                                 (.31,-.011,self.iron),(.39,-.011,self.seal),(.41,0.,self.iron),
                                 (.88,0.,self.seal),(.91,-.009,self.iron),(.95,-.009,self.seal),
                                 (1.,0.,self.seal)):
            edge = [(h*(x+(u-x)*blend),h*(y+(v-y)*blend),z)
                    for (x,y,_),(u,v) in zip(bevel,inner)]
            if blend == .39:
                for i,b in enumerate(prev):
                    mat = self.lamp if i in (3,7) else self.brass if i%2==0 else layer
                    self.face([prev[i-1],b,edge[i],edge[i-1]],mat)
            else:
                self.band(prev,edge,layer)
            prev = edge

    def landing(self,half,berth):
        # Register ten maintenance rows to the existing hard points. The
        # centre is a round, heat-stained thrust apron, the corners are lighter.
        self.thrust(half)
        self.registration(half,berth)
        pitch = half/5.
        for i in range(-5,5):
            x = i*pitch
            for j in range(-5,5):
                y = j*pitch
                if -2<=i<2 and j<2:
                    continue
                r = hypot(i+.5,j+.5)
                # Dark perimeter shoulders restore contrast to the guidance
                # ring. Keep lighter removable bays between the two bands.
                face = self.granite if r>=5.88 else self.ballast
                if 4.25 <= r < 5.88 or (i in (-1,0) and j>=2):
                    face = self.seal if r>=4.65 else self.iron
                flip = (i<0) != (j<0)
                stripe = pitch*(.65 if flip else .35)
                split = x+stripe
                if (i+j+berth)%5:
                    if j in (-4,-3,2,3) and i in (-4,-1,0,3):
                        broad = (x,split) if flip else (split,x+pitch)
                        small = (split,x+pitch) if flip else (x,split)
                        self.plate(*small,y,y+pitch,self.slate,cut=.212)
                        self.intaglio(*broad,y,y+pitch,face,self.paint)
                    else:
                        self.plate(x,split,y,y+pitch,face,cut=.179)
                        self.plate(split,x+pitch,y,y+pitch,face,cut=.179)
                else:
                    seam = y+pitch*.5
                    small = (split,x+pitch) if flip else (x,split)
                    main = (x,split) if flip else (split,x+pitch)
                    self.plate(*main,y,y+pitch,face,cut=.184)
                    self.plate(*small,y,seam,self.iron,cut=.141,cover=True,lip=self.alloy)
                    self.plate(*small,seam,y+pitch,face,cut=.141)

    def drain(self,a,b,y,light):
        # An almost flush grate with real depth and brass expansion joints.
        def key(x0,x1,coat):
            lo = _rect(x0,x1,y,y+.227,-.013)
            hi = _rect(x0+.008,x1-.008,y+.016,y+.211,-.003)
            self.band(lo,hi,self.slate)
            self.face(hi,coat)
        key(a,a+.046,self.brass)
        key(b-.046,b,self.brass)
        n = max(3,round((b-a-.092)/.168))
        pitch = (b-a-.092)/n
        for i in range(n):
            x = a+.046+i*pitch
            self.face(_rect(x,x+pitch*.48,y,y+.227,-.013),self.seal)
            key(x+pitch*.48,x+pitch,light if i in (1,2) else self.iron)

    def apron(self,h,berth):
        pitch = h/5.
        tint = self.brass if berth%3==0 else self.paint
        for i in range(-5,5):
            a,b = i*pitch,(i+1)*pitch
            # Leave the buffed alloy run directly under the landing guides.
            self.plate(a,b,h,h+1.06,self.slate,cut=.132,lip=self.alloy)
            if i in (-5,-2,1,4):
                self.intaglio(a,b,h+1.06,h+2.79,self.alloy,tint)
            else:
                self.plate(a,b,h+1.06,h+2.79,self.ballast,cut=.204)
            self.stripe(a,b,h+2.79,tint)
            # A single recessed row along the perimeter points to the piers.
            self.drain(a,b,h+3.21,self.amber if self.quarter%2 else self.lamp)
            p = h+3.437
            for j in range(2):
                x = a+j*pitch*.5
                x1 = a+(j+1)*pitch*.5
                route = self.quarter==0 and -2.5<(x+x1)*.5<2.5
                self.plate(x,x1,p,h+5.792,self.pearl if route else self.granite,
                           cut=.173,lip=self.brass if route else self.iron)
            if i in (-4,-1,0,3):
                self.intaglio(a,b,h+5.792,h+6.98,self.slate,self.amber if i in (-4,3) else tint,rail=True)
            else:
                self.plate(a,b,h+5.792,h+6.98,self.slate,cut=.151)
        # The original perimeter lip covers most of this outer service strip.
        self.face(_rect(-h,h,h+6.98,h+10.,-.013),self.iron)

    def bevel(self,h):
        # Cut the last course of the 2 m grid exactly along the diagonal
        # edge. Half squares at x+y=12 m are their own convex triangles.
        for i in range(5):
            x = h+2.*i
            for j in range(5-i):
                y = h+2.*j
                coat = self.slate if i==j or i+j>=4 else self.ballast
                self.plate(x,x+2.,y,y+2.,coat,cut=.16,cover=i==j==1)
            if i:
                y = h+2.*(5-i)
                self.face([(x,y,-.013),(x+2.,y,-.013),(x,y+2.,-.013)],self.iron)


def build(mesh, slots, pt, berth):
    h = berth["size"]*.5
    if h<22.:
        raise ValueError("Recheck maintenance clearances on a narrower pad")
    deck = _Deck(mesh, slots, pt)
    deck.landing(h, berth["number"])
    for i in range(4):
        deck.quarter = i
        deck.apron(h, berth["number"])
        deck.bevel(h)
