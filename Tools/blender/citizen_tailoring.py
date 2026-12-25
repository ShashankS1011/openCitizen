"""Street clothing for assembled residents. Measurements use centimetres.

Run from build_orbital_workwear.py with --roles trader,merchant,heavysetmale.
Keep the body material's hand UVs and finger weights intact, and let the
underlying knit sleeves and the trousers handle the full arm and leg swing.
"""
from __future__ import annotations

from math import atan2, cos, exp, hypot, pi, sin, sqrt, tau
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

X, Y, Z = V((1., 0., 0.)), V((0., 1., 0.)), V((0., 0., 1.))
FRONT = -Y


def smooth(x, a, b):
    t = max(0., min((x-a)/(b-a), 1.))
    return t*t*(3.-2.*t)


def mix(a, b, w):
    result = {k: x*(1.-w) for k, x in a.items()}
    for k, x in b.items():
        result[k] = result.get(k, 0.) + x*w
    return result


def sew(work, face):
    if work.line == "frontier":
        from frontier_tailoring import Frontier
        Frontier(work, face).make()
        return
    cut = Street(work, face)
    if cut.department:
        from port_tailoring import Department
        cut.dresser = Department(cut)
        cut.dresser.coat()
    else:
        cut.coat()
        cut.neckline()
    cut.hands()
    if cut.department:
        cut.dresser.finish()
        cut.dresser.check_shoulders()
        cut.footwear()
        return
    if cut.traveller:
        from transit_tailoring import travel_coat
        travel_coat(cut)
    elif cut.caravan:
        cut.sash()
    elif cut.exchange:
        cut.receipts()
    elif work.role == "officer":
        cut.watch()
    elif work.role.startswith("host_"):
        cut.service()
    else:
        cut.pockets()
        if work.role.startswith("packet_"):
            cut.packet()
    cut.footwear()
    cut.sleeve()


class Street:
    def __init__(self, garment, face):
        self.g = garment
        self.s = garment.s
        self.w = garment.width
        self.line = garment.line
        self.knit = garment.fabric["chest"]
        self.short = self.line == "street"
        self.formal = self.line in ("court", "wrap")
        self.full = garment.heavy
        self.host = garment.role.startswith("host_")
        self.caravan = garment.role.startswith("caravan_")
        self.exchange = garment.role.startswith("exchange_")
        self.traveller = garment.role.startswith("transit_")
        from orbital_fabrics import PORT_FORMS
        self.department = garment.role.partition("_")[0]
        if self.department not in PORT_FORMS:
            self.department = ""
        self.face = face

    def torso(self, t, angle, offset):
        # Skin from the inside to avoid picking up the near sleeve. Keep
        # ease at the hem, where the sweater is tucked into the trousers.
        g, s = self.g, self.s
        center = g.org.lerp(g.neck, t)
        direction = X*sin(angle) - Y*cos(angle)
        top = smooth(t, .68, 1.)
        lower = 1.-smooth(t, .01, .32)
        extra = (1.-top) * (1. if self.full else 0.)
        width = (18.6 - 3.4*top + 1.4*lower + 4.7*extra)*(.50*s+.50*self.w)
        depth = ((15.7 if cos(angle) > 0. else 13.) + 7.8*extra - 4.7*top)*s
        r = 1. / sqrt((direction.x/width)**2 + (direction.y/depth)**2)
        # The inside seam of a tucked T-shirt crosses the stomach on a
        # fuller cut. Let a shaped waist support the pocket and buttons
        # there instead of tracing the hidden shirt's abrupt fold.
        waist = r
        _, _, _, m = self.knit.bvh.ray_cast(center, direction, 34.*s)
        if m is not None:
            # Ease toward the armscye to avoid a square corner on the sleeve.
            limit = 1.11 - .14*smooth(t,.59,.84)*sin(angle)**2
            radial = min(r*limit, max(m, r*(.84+.16*lower)))
            side = smooth(abs(sin(angle)), .76,.96)
            r = radial*(1.-side) + r*(.94-.12*top)*side
        if (self.exchange or self.department) and self.full:
            blend = (1.-smooth(t,.393,.613)) * smooth(cos(angle),-.4,.53)
            ease = .953 + .094*smooth(t,.03,.295) - .087*smooth(t,.36,.59)
            r += (waist*ease-r)*blend
        # Side compression, two diagonal tugs below the arms and a
        # shallow drape from the lowest fastening into the hem.
        folds = .18*sin(angle*12.+t*5.) + .11*sin(angle*19.-t*4.)
        bias = sin(angle)
        seam = t + .20*abs(bias) + .09*bias
        folds += (.70*exp(-((seam-.533)*24.)**2) - .52*exp(-((seam-.575)*22.)**2)
                  +.6*exp(-((seam-.414)*18.)**2))*(.15+.85*abs(bias))
        folds += .27*sin(t*16.-3.*bias)*sin(angle*5.)
        # A fan of shallow folds from each armhole, across the underarm
        # dart and into the front of the coat. Leave the fastener straight.
        underarm = smooth(t,.36,.61)*(1.-smooth(t,.70,.88))*smooth(abs(bias),.24,.86)
        pinch = .19*sin(51.*t - 6.*abs(bias)) + .24*sin(36.*t - 4.*abs(bias)+bias)
        folds += underarm*pinch + .06*sin(angle*29.+t*15.)*sin(t*pi)
        gather = (.4+.45*sin(73.*t + 4.*angle)) * (1.-smooth(t,.17,.41))
        if self.traveller or self.department == "shop":
            # Bias pulls radiate from the lower fastening. The heavy
            # collar is eased into the body instead of following the belt.
            warp = smooth(t,.02,.179)*(1.-smooth(t,.48,.771))
            # (Whole turns only: with 2.1 the two ends of the ring missed each other and the back stood open.)
            cross = t*56. + 5.*sin(angle*2.+t) - 1.4*sin(1.8+angle*3.-t*9.)
            folds += warp*(.366*sin(cross)+.089*sin(cross*2.+.81))*smooth(abs(angle),.06,1.29)
        return center + direction*(r + s*(offset + folds + gather))

    def binding(self, p):
        # Keep the side seam on the trunk when the nearer triangle is a
        # sleeve. At the hem the cloth follows the pelvis, not the legs.
        g = self.g
        t, close = (p.z-g.org.z)/g.span, None
        if -.04 < t < .90:
            # Every layer goes with the cloth right below it. Taken where each lies, straps and belts sank into the coat when somebody bent.
            d = p-g.org.lerp(g.neck, t)
            if abs(d.x)+abs(d.y) > 2.*self.s:
                q = self.torso(t, atan2(d.x, -d.y), 1.17)
                far = hypot(d.x, d.y)-hypot(q.x-p.x+d.x, q.y-p.y+d.y)
                if -4.*self.s < far < 12.*self.s:
                    p, close = q, (t, atan2(d.x, -d.y))
        body = self.knit.skin(p)
        if close:
            # Taken from the cloth around the point too: where the nearest thread changed from hip to back, a sash tore in steps.
            h, a = close
            near = [self.knit.skin(self.torso(h+i, a+j, 1.17)) for i, j in ((-.035, 0.), (.035, 0.), (0., -.13), (0., .13))]
            body = mix(body, mix(mix(near[0], near[1], .5), mix(near[2], near[3], .5), .5), .75)
        side = smooth(abs(p.x), 9.*self.w, 15.5*self.w)*(1.-smooth(t,.51,.88))
        low = 1.-smooth(t,.09,.29)
        spine = mix({"spine_03":1.}, {"spine_04":1.}, smooth(t,.44,.70))
        seam = mix({"spine_04":1.},{"clavicle_l" if p.x>0 else "clavicle_r":1.},smooth(t,.57,.85))
        yoke = smooth(abs(p.x),10.*self.w,15.7*self.w)*smooth(t,.57,.86)
        jacket = mix(mix(mix(body,spine,.79*side),seam,yoke),{"pelvis":1.},low*.85)
        # The thigh raises the front panel when sitting or kneeling. Blend
        # continuously across the fastener so the two sides stay together.
        front = smooth(g.org.y-p.y, 2.*self.s, 10.*self.s)
        left = smooth(p.x, -7.*self.w, 7.*self.w)
        lap = {"thigh_l":left, "thigh_r":1.-left}
        gather = (.36 if self.full else .30)*front*(1.-smooth(t,.0,.23))
        if self.host or self.exchange or self.department:
            # Pull up both layers together over the outside of the knee.
            # The inner edge is free to fold between the two raised legs.
            lap_front = smooth(g.org.y-p.y, -3.*self.s, 6.*self.s)
            # Limit the gradient so that this panel cannot turn back on
            # itself at a 90 degree bend on the two deepest figures.
            gather = (.425 if self.full else .383)*lap_front*(1.-smooth(t,-.021,.536 if self.full else .392))
            if (self.exchange or self.department) and self.full:
                # Spread the lap crease across the whole front. A steep
                # falloff left the lower closure crossing the risen thigh.
                gather = .435*lap_front*(1.-smooth(t,.035,.563))
        return mix(jacket,lap,gather)


    def coat(self):
        g, s = self.g, self.s
        t0 = .058 if self.short else .011 if self.formal else .023
        base = "Drill" if self.formal else "Second"
        contrast = "Second" if self.formal else "Drill"

        def bias(t, a, u, v):
            back = smooth(-cos(a), -.6, .9)
            edge = (.016 if self.short else .044) * (back + .5*sin(a + .82))
            return t - edge*(1.-v), a

        g.segment(self.torso, t0, .841, 1.17, base, self.binding, thick=1.9, cols=72, rows=36, bias=bias)
        # Shoulder ease and a two-piece waist. A soft band sits on the bomber,
        # while the three longer cuts have faced hems with a single turned edge.
        if self.short:
            for j in range(4):
                g.segment(self.torso, -.015+j*.018, .003+j*.018, 1.53, "Knit", self.binding,
                          thick=1.18, cols=64, rows=1)
        else:
            g.segment(self.torso, t0, t0+.032, 1.48, contrast, self.binding,
                      thick=1., cols=72, rows=2, bias=lambda t,a,u,v:bias(t,a,u,v*.04))

        # Two cut fronts with an overlapping closure. The placket follows a
        # curve from the right clavicle to the opposite side of the waist.
        sweep = {"court":.29, "street":.07, "carrier":.20, "wrap":.76, "ranger":.43}[self.line]
        def lapel(t):
            return sweep*(.52-1.36*smooth(t,.23,.94)) - .032

        def edge(t, a, u, v):
            return t, lapel(t) + a*(1.+.71*smooth(t,.53,.82))

        width = .165 if self.formal else .078
        g.segment(self.torso, t0+.006, .824, 1.64, contrast, self.binding,
                  thick=1.03, u0=-width, u1=width, cols=6, rows=25, bias=edge)
        for side in (-1,1):
            seam = []
            for i in range(42):
                t = t0+.016+(.80-t0)*i/41
                seam.append(self.torso(*edge(t,side*width*.89,0,0), 1.76))
            g.duct(seam, (.13 if self.formal else .091)*s, "Accent" if side == 1 else "Web", self.binding, 5)

        if self.short or self.line == "ranger":
            # Continuous zipper with a single brushed pull at the chest.
            g.segment(self.torso, t0+.01,.761,1.85,"Web",self.binding,
                      thick=.55,u0=-.027,u1=.027,cols=2,rows=30,bias=edge)
            for i in range(22):
                t = t0+.025 + .030*i
                g.segment(self.torso,t,t+.009,1.947,"Metal",self.binding,
                          thick=.29,u0=-.013,u1=.013,cols=1,rows=1,bias=edge)
            p = self.torso(.754,lapel(.754),2.)
            g.plate(p,1.44*s,2.32*s,.58*s,"Metal",self.binding,bevel=.28*s)
            g.plate(p+V((0.,-.36*s,-1.37*s)),.94*s,2.*s,.3*s,"Leather",self.binding,bevel=.22*s)
        else:
            for t in (.137,.286,.435,.584,.733):
                a = lapel(t)
                normal = X*sin(a) - Y*cos(a)
                p = self.torso(t,a,1.82)
                g.drum(p,normal,.48*s,.676*s,.676*s,"Leather",self.binding,n=14)
                g.drum(p+normal*.225*s,normal,.33*s,.53*s,.53*s,"Metal",self.binding,n=14)
                g.drum(p+normal*.398*s,normal,.052*s,.305*s,.305*s,"Accent",self.binding,n=10)

        # Split rear yoke and a stitched side seam, visible from behind when a character leans over a counter or reaches for a panel.
        for side in (-1.,1.):
            lo,hi = sorted((1.78*side, (pi+.03)*side))      # (the halves lap at the back)
            g.segment(self.torso,.54,.835,1.66,contrast,self.binding,thick=.91,
                      u0=lo,u1=hi,cols=14,rows=7,
                      bias=lambda t,a,u,v:(t+.09*(1.-v)*smooth(abs(a),pi,2.),a))
            # Underarm dart stitching. (An inset of the other cloth here sank into the folds and looked like a torn scrap.)
            g.duct([self.torso(.074+(.021 if self.caravan else .027)*i,side*(1.26+.12*sin(i*pi/20)),1.62)
                    for i in range(21)],.086*s,"Web",self.binding,5)

    def neckline(self):
        # The assembled face includes a patch extending over both clavicles.
        # Drape the continuous fabric over that patch AND the upper sweater.
        g,s = self.g, self.s
        neck = g.neck
        surface = BVHTree.FromPolygons(self.face.points, [f for f in self.face.faces
            if max(self.face.points[i].z for i in f) < neck.z + 1.65*s])
        w = .60*s + .40*self.w
        # Close the collar on the actual jacket envelope. Independent
        # ellipses intersect the chest on heavier bodies, particularly in
        # the crossed closure at the clavicle. Fit the top to both layers.
        jacket = BVHTree.FromPolygons(g.p, g.f)
        # Yoke and collar have one seam line. The soft roll starts from a
        # measured point on the yoke instead of entering through the chest.
        wide = self.line in ("carrier","ranger","wrap")
        depth = 1.22 if self.full else 0.
        width = (7.52 if g.role == "officer" else 8.27) + depth
        stand = 1.28 if wide else .77
        def collar(t,a,d):
            low = {"carrier":.734, "court":.813, "wrap":.763, "ranger":.774, "street":.801}[self.line]
            low += .056*sin(a)**2
            if self.line in ("wrap","carrier"):
                low += .066*sin(a)*cos(a)
            outer = self.torso(low,a,2.07 if self.formal else 2.49)
            inner = neck + V(((width+.46)*w*sin(a), -(width+.52)*w*cos(a), 1.68*s))
            p = outer.lerp(inner, t**1.43 if t >= 0. else t)
            z = outer.z + (inner.z-outer.z)*(1.-(1.-t)**1.93)
            for tree in (surface, jacket):
                touch = tree.ray_cast(V((p.x,p.y,neck.z+7.*s)), -Z, 29.*s)[0]
                if touch:
                    z = max(z, min(touch.z + .78*s, neck.z+2.3*s))
            ripple = .42*sin(8.*a+2.*t)*sin(pi*t)+.16*sin(17.*a-5.*t)
            if self.line in ("carrier","ranger"):
                ripple += .29*sin(27.*t+1.78*cos(a)+.52*sin(a))
            # Dampen the yoke folds as they run into the binding.
            seam = smooth(t, .66, 1.)
            z = z*(1.-seam) + (neck.z + s*(1.85-.54*cos(a)))*seam
            p.z = z+s*(d+(.29*sin(pi*t)+ripple)*(1.-seam))
            p += (X*sin(a)-Y*cos(a))*(1.-smooth(t,0.,.64))*d*s
            return p

        def yoke(p):
            sleeve = smooth(abs(p.x),6.*w,17.*w)
            bone = "clavicle_l" if p.x > 0 else "clavicle_r"
            wt = mix({"spine_05":1.},{bone:1.},sleeve)
            wt = mix(wt,self.knit.skin(p),.31*(1.-smooth(p.z,neck.z-8.*s,neck.z)))
            return mix(wt,{"neck_01":1.},.42*smooth(p.z,neck.z-3.*s,neck.z+2.*s))

        g.segment(collar,0.,1.,.16,"Drill",yoke,thick=1.94,cols=76,rows=12)
        g.segment(collar,.015,.082,.36,"Second",yoke,thick=.84,cols=76,rows=2)
        if self.line in ("carrier","ranger"):
            # A reinforced seam, slim bound edge and two small placket studs.
            for lo,hi,d,material in ((.124,.152,.48,"Web"),(.164,.239,.43,"Second"),(.197,.205,.53,"Piping")):
                g.segment(collar,lo,hi,d,material,yoke,thick=.62,cols=76,rows=2)
            for side in (-1.,1.):
                a = side*.71
                p = collar(.183,a,.63)
                normal = (X*sin(a)-Y*cos(a)+Z*.79).normalized()
                g.drum(p,normal,.29*s,.48*s,.48*s,"Leather",yoke,n=12)
                g.drum(p+normal*.17*s,normal,.18*s,.34*s,.34*s,"Metal",yoke,n=12)
        if self.short:
            # Split quilted epaulettes and a small badge on the left side.
            for side in (-1,1):
                a,b = sorted((.62*side,2.7*side))
                for j in range(3):
                    t = .04+j*.16
                    g.segment(collar,t,t+.148,.71,"Second",yoke,thick=1.37,u0=a,u1=b,cols=16,rows=3)
        if self.formal and not self.caravan and not self.exchange:
            for side in (-1.,1.):
                lo,hi = sorted((.08*side,1.89*side))
                def lapel(t,a,u,v):
                    return t-.162*(1.-v)*smooth(abs(a),.74,.12),a+side*v*.24
                g.segment(collar,.093,.717,.78,"Second",yoke,thick=1.12,u0=lo,u1=hi,cols=18,rows=11,bias=lapel)
                g.segment(collar,.088,.116,.94,"Accent",yoke,thick=.6,u0=lo,u1=hi,cols=18,rows=1,
                          bias=lambda t,a,u,v:lapel(t,a,u,v*.045))

        if g.role == "officer":
            # Stiffened shoulder boards. The braid is a pair of loose
            # counterwound strands following the shoulder, not a decal.
            for side in (-1., 1.):
                lo,hi = sorted((side*1.086,side*1.87))
                for a,b,d,mat in ((.043,.598,1.08,"Leather"),(.064,.58,1.28,"Insert"),
                                  (.084,.537,1.44,"Second")):
                    g.segment(collar,a,b,d,mat,yoke,thick=.91,u0=lo,u1=hi,cols=11,rows=12)
                for j in range(3):
                    t = .11 + j*.080
                    g.segment(collar,t,t+.036,1.61,"Accent",yoke,thick=.35,u0=lo+.016,u1=hi-.016,
                              cols=9,rows=2)
                for half in (0.,pi):
                    braid = []
                    for i in range(54):
                        turn = half + pi*i/3.
                        braid.append(collar(.083+.436*i/53., side*(1.11+.012*sin(turn)), 1.65+.095*cos(turn)))
                    g.duct(braid,.103*s,"Accent",yoke,5)
                g.drum(collar(.461,side*1.41,1.57),Z,.48*s,.78*s,.78*s,"Metal",yoke,n=16)
        # Build a curved, rolled edge. Both layers share the same profile
        # and weighting at t=0 even when the head turns toward a visitor.
        def roll(t,a,d):
            radial = X*sin(a) - Y*cos(a)
            front = .5+.5*cos(a)
            start = collar(.805,a,.15)
            r = width + .11*sin(3.*a+1.4*t)
            upper = neck + radial*(r*w)
            upper.z += s*((5.44 if wide else 4.64) - 2.16*front + .18*sin(2.*a+.34))
            h = max((upper.z-start.z),.64*s)
            k = smooth(t,-.10,.95)
            p = start.lerp(upper, .68*k+.32*t)
            p.z = start.z + h*t + s*(.07*sin(4.*a+2.*t)+.07*sin(6.*a))*sin(t*pi)
            p += radial*(.32*s*sin(t*pi)*stand)
            # Panel thickness follows the outward normal through the turn.
            angle = .5*pi*smooth(t,-.05,.71)
            return p + (Z*cos(angle) + radial*sin(angle))*d*s

        def band(p):
            w2 = smooth(p.z,neck.z+1.45*s,neck.z+4.5*s)
            return mix(yoke(p),{"neck_01":1.},w2*.42)

        material = "Second" if wide else "Knit"
        g.segment(roll,0.,1.,.39,material,band,thick=1.12,cols=76,rows=9)
        # Fly front, a rolled collar and a single contrasting line under
        # the welt catch the light. Padding sits proud of the stitched edge.
        g.segment(roll,.24,.38,.49,"Drill" if wide else "Second",band,thick=.44,cols=76,rows=2)
        g.segment(roll,.66,1.028,.53,"Knit",band,thick=3.32,cols=76,rows=4)
        g.segment(roll,.72,.81,.642,"Accent" if self.formal else "Web",band,thick=.4,cols=76,rows=2)
        g.loft([[roll(t,i*tau/76,-2.7) for i in reversed(range(76))] for t in (.58,.85,1.015)],band,"Knit")

        if self.traveller:
            from transit_tailoring import collar_parts
            collar_parts(self, collar, roll, yoke, band)
            return

        if self.exchange:
            self.facing(collar, roll, band)
            return

        if self.caravan:
            self.mantle(collar, roll, band)
            return

        # Twin rows of stitching at the shoulder seam. Avoid geometry
        # overlap with the lapels, epaulettes and heavy straps.
        if not self.short:
            for t in (.038,.068):
                pts = [collar(t,-pi+tau*i/96,.47) for i in range(97)]
                g.duct(pts,.054*s,"Piping" if t < .05 else "Web",yoke,count=4,capped=False)

    def hands(self):
        g,s = self.g,self.s
        for sign,side in ((1.,"l"),(-1.,"r")):
            wrist = g.j["hand_"+side]
            elbow = g.j["lowerarm_"+side]
            axis = (wrist-elbow).normalized()
            tangent = axis.cross(FRONT).normalized()
            region = {i for i,p in enumerate(g.body.points)
                      if p.x*sign > 22.*s and (p-wrist).dot(axis) > -5.7*s and (p-wrist).length < 26.*s}
            if len(region) < 300 or not g.body.uv:
                raise ValueError(f"Missing skin on {side} hand")
            keep = {i:g.vert(g.body.points[i],g.body.skin[i]) for i in sorted(region)}
            for j,poly in enumerate(g.body.faces):
                if all(k in keep for k in poly):
                    g.hands[len(g.f)] = g.body.uv[j]
                    g.face([keep[k] for k in poly],"Knit")
            # Rolled cuffs conceal the wrist seam without covering knuckles.
            cuff = self.knit.skin(wrist-axis*3.4*s)
            g.drum(wrist-axis*3.9*s,axis,7.1*s,4.76*s,4.63*s,"Drill",cuff,tangent,28)
            for i in range(4):
                z = (-3.8+.89*i)*s
                g.drum(wrist+axis*z,axis,1.28*s,(4.98-i*.14)*s,(4.82-i*.14)*s,
                       "Knit" if not self.formal else "Second",cuff,tangent,24)
            g.drum(wrist-axis*.89*s,axis,1.56*s,4.73*s,4.29*s,"Web" if self.formal else "Knit",cuff,tangent,26)
            if self.caravan:
                for t,m in ((-4.84,"Web"),(-4.12,"Accent"),(-3.39,"Shell")):
                    g.drum(wrist+axis*t*s,axis,.47*s,5.24*s,5.10*s,m,cuff,tangent,36)
            if sign < 0. and not self.formal:
                g.drum(wrist-axis*4.8*s,axis,2.21*s,5.43*s,5.17*s,"Leather",cuff,tangent,30)
                normal = (tangent if tangent.z > 0. else -tangent)
                center = wrist-axis*4.8*s+normal*5.30*s
                g.drum(center,normal,1.26*s,1.83*s,1.83*s,"Metal",cuff,axis,24)
                g.drum(center+normal*.66*s,normal,.24*s,1.55*s,1.55*s,"Panel",cuff,axis,24)
                g.plate(center+normal*.789*s,1.12*s,.24*s,.1*s,"Signal",cuff,normal,axis,bevel=.06)

    def facing(self, collar, roll, weights):
        """The exchanger's coat rolls back to reveal a standing inner
        collar. The front edge picks up the placket beside the third stud."""
        g,s = self.g,self.s

        def bind(p):
            return mix(self.binding(p), weights(p), smooth(p.z, g.neck.z-14.*s, g.neck.z-5.*s))

        def flap(t, a, d):
            side = -1. if a < 0. else 1.
            edge = max(0.,abs(a)-.04)
            line = smooth(t,.0,1.)
            # The lapel turns into the neck band as the welt goes over
            # the shoulder. Ease in a stitched gorge below the turn.
            low = .093 + .22*line + .11*t + .155*smooth(t,.34,.93)
            notch = .202 * max(0.,1.-abs(t-.594)/.086)
            hi = .48 + .51*smooth(t,.042,.555) - notch
            sweep = 1.92*smooth(t,.70,1.)
            angle = side*(low + (hi-low)*edge + sweep)
            rise = .518+.348*smooth(t,-.08,.676) + .068*edge*(.3+.7*(1.-t))
            base = self.torso(rise,angle,2.08)
            fold = .043 + .717*smooth(t,.343,1.) + (.16-.412*edge)*smooth(t,.354,.79)
            neck = collar(min(.973,max(.041,fold)),angle,1.34)
            turn = smooth(t,.335,.551)
            seam = base.lerp(neck,turn)
            radial = X*sin(angle)-Y*cos(angle)
            n = (radial*(1.-.79*turn)+Z*(.166+.79*turn)).normalized()
            ease = .56*sin(edge*pi)*sin(t*pi) + .135*sin(edge*3.7*pi)
            wave = .089*cos(17.*t+6.*edge) + .09*sin(39.*t-9.*edge)
            return seam + n*s*(.53+ease+wave+d)

        for side in (-1.,1.):
            def panel(low,high,d,mat,thick,cols):
                a,b = sorted(((.04+low)*side,(.04+high)*side))
                g.segment(flap,0.,1.,d,mat,bind,thick=thick,u0=a,u1=b,cols=cols,rows=38)
            panel(.0,1.,.28,"Second",1.52,13)
            panel(.0,.168,.42,"Leather",.61,3)
            panel(.776,1.,.41,"Drill",.63,4)
            for u,r,mat in ((.177,.118,"Shell"),(.809,.081,"Accent"),(.976,.127,"Second")):
                pts = [flap(j/68,(u+.04)*side,.48) for j in range(69)]
                g.duct(pts,r*s,mat,bind,5)
            # A fine running stitch, stopping at the seam of the notch.
            for i in range(22):
                t = .045 + .024*i
                g.duct([flap(t,side*.966,.489),flap(t+.014,side*.966,.489)],
                       .057*s,"Accent",bind,4)

        # Enamel tally. A small hammered rim with three inlaid brass
        # rays and two punched holes. A single rigid pin binds all parts.
        def point(a,t):
            return flap(t,a,.56)
        center = point(.515,.494)
        across = (point(.789,.494)-point(.261,.494)).normalized()
        upslope = point(.515,.618)-point(.515,.358)
        n = across.cross(upslope).normalized()
        tall = n.cross(across).normalized()
        samples = [point(.515+.243*cos(j*tau/20),.494+.073*sin(j*tau/20)) for j in range(20)]
        center += n*max(.09*s,max((p-center).dot(n) for p in samples))
        pin = bind(center)
        for h,depth,r,mat in ((-.369,1.63,1.78,"Shell"),(.42,.28,1.73,"Metal"),(.599,.176,1.47,"Panel")):
            g.drum(center+h*n*s,n,depth*s,r*s,r*s,mat,pin,across,n=26)
        for i in range(3):
            a = tau*i/3+.23
            u = across*cos(a)+tall*sin(a)
            p = center + s*(n*.746 + u*.71)
            g.plate(p,1.1*s,.38*s,.18*s,"Accent",pin,n,u,.124*s)
            p = center + s*(n*.83+u*1.19)
            g.drum(p,n,.13*s,.16*s,.16*s,"Signal" if i==0 else "Shell",pin,u,n=10)

    def receipts(self):
        g,s = self.g,self.s
        for side in (-1.,1.):
            a,b=sorted((side*.385, side*1.087))
            def pocket(t,q,u,v):
                return t+.059*(abs(q)-.37)+.023*cos(pi*v),q+side*(1.-v)*.06
            for low,high,level,mat,rows in ((.085,.357,1.77,"Drill",12),(.313,.375,2.06,"Leather",4),
                                            (.33,.351,2.27,"Second",2),(.369,.38,2.21,"Shell",2)):
                g.segment(self.torso,low,high,level,mat,self.binding,thick=.72,
                          u0=a,u1=b,cols=14,rows=rows,bias=pocket)
            # A turned edge and short bar tacks anchor the pocket on both
            # sides. The raised line follows the drape of the cloth.
            for q in (a+.019,b-.019):
                def tip(t):
                    return self.torso(*pocket(t,q,0.,(t-.085)/.272),1.88)
                g.duct([tip(.1+i*.013) for i in range(17)], .072*s, "Shell", self.binding, 5)
                for t in (.128, .297):
                    g.duct([tip(t),tip(t+.014)], .128*s, "Accent", self.binding, 6)
        # Folded consignment slips and two writing implements share a
        # narrow flap. Small polished ferrules interrupt the dark line.
        p = self.torso(.42,-.634,2.26)
        n = V((-.574,-.819,.06)).normalized()
        right = Z.cross(n).normalized()
        up = n.cross(right)
        fixed = self.binding(p)
        for i in range(3):
            corner = p + s*(right*(.44-.32*i)+up*(1.2-.54*i)+n*(.281+.121*i))
            g.plate(corner,3.65*s,3.37*s,.094*s,("Accent","Drill","Label")[i],fixed,n,
                    right+up*(.063-.182*i),.18*s)
        for i in range(2):
            spot = p + s*(right*(2.41+i*.755) + n*.43 + up*(1.71-.38*i))
            g.drum(spot,up,5.28*s,.31*s,.31*s,"Insert",fixed,right,n=10)
            g.drum(spot+up*2.412*s,up,.71*s,.34*s,.34*s,"Metal" if i else "Shell",fixed,right,n=12)
        g.plate(p+(.79*n-1.115*up)*s,7.32*s,2.92*s,.41*s,"Second",fixed,n,right,.3*s)
        g.plate(p+(.984*n-.244*up)*s,7.33*s,.34*s,.19*s,"Accent",fixed,n,right,.075*s)

    def mantle(self, collar, roll, neck_weights):
        """A folded market stole. A shoulder clasp lifts one side and
        pulls the pleats diagonally across the front and back panels."""
        g,s = self.g,self.s
        layer = (sum(map(ord,g.role))//3)%3
        side = -1. if layer==1 else 1.
        fasten = side*.645

        def wrap(t,a,d):
            ray = X*sin(a)-Y*cos(a)
            front = .5+.5*cos(a)
            bias = sin(a)*side
            arc = max(.0,1.-abs(sin(.5*(a-fasten)))*1.46)
            low = .763 - (.139+.138*front)*cos(a)**2 + .114*bias*cos(a) + .036*arc
            low += .018*layer + .018*sin(3.*a-.3)
            # Wrap over the measured knit and collar. Turn folds from
            # vertical on the chest into radial gathers over the yoke.
            h = smooth(t,.31,.88)
            n = (ray*(1.-.83*h) + Z*h).normalized()
            u = min(.931, low + (.835-low)*t*1.72)
            p = self.torso(u,a,2.74)
            p = p.lerp(collar(.042+.88*smooth(t,.438,.95),a,1.68),smooth(t,.405,.61))
            p = p.lerp(roll(.24+.66*smooth(t,.69,1.),a,1.18),smooth(t,.78,1.))
            # Clear the shoulder in a forward reach. Move the hem onto
            # the yoke, where the trim can remain continuous over the sleeve.
            armhole = smooth(abs(sin(a)),.695,.994)
            edge = collar(.125+.84*t,a,1.3)
            p = p.lerp(edge,armhole*(1.-smooth(t,.43,.86)))
            n = n.lerp(Z,armhole*(1.-smooth(t,.4,.86))*.81).normalized()
            k = t+.053*bias+.023*sin(a*2.+.3)+.028*sin(5.*a-2.8*t)
            ridge = (1.04*sin(7.77*pi*k) + .47*sin(15.54*pi*k-.78) + .26*sin(37.*k+a))
            ridge *= (.82+.18*cos(a))*(1.-.68*arc)*(1.-.54*armhole)
            ripple = .21*sin(11.*a+6.*t) + .11*cos(17.*a-6.*t)
            curl = (1.-smooth(t,.78,1.))*(.86+ridge+ripple)
            return p + s*(n*(curl+d) + ray*((1.01*sin(t*pi)+.37)*(1.-.77*armhole)))

        def drape(p):
            v = smooth(p.z, g.neck.z-13.*s,g.neck.z-3.*s)
            return mix(self.binding(p),neck_weights(p),v)
        g.segment(wrap,0.,1.,.11,"Second",drape,thick=1.73,cols=88,rows=54)
        for a,b,d,mat in ((.001,.044,.28,"Accent"),(.048,.146,.24,"Drill"),
                          (.154,.172,.3,"Accent"),(.188,.197,.31,"Shell"),(.935,.975,.25,"Drill")):
            g.segment(wrap,a,b,d,mat,drape,thick=.485,cols=88,rows=3)
        # A rolled fold on the bias around the high edge. The rim curls
        # forward over the main cloth on the front panel.
        def fold(t,a,d):
            h = .484+.096*sin(a)*side+.056*cos(2.*a)+.03*sin(5.*a)
            sweep = h + .115*t
            depth = (.52+.69*sin(pi*t))*(1.-.34*sin(a)**2)
            return wrap(sweep,a,depth+d)-Z*(.69*s*sin(t*pi)*cos(a)**2)
        g.segment(fold,0.,1.,.09,"Second",drape,thick=.81,cols=88,rows=8)
        g.segment(fold,.106,.214,.19,"Drill",drape,thick=.45,cols=88,rows=2)
        # A running diamond stitch, wider over the chest than at the
        # shoulder. The second thread meets the first at every crossover.
        for sign in (-1.,1.):
            pts = [wrap(.096+.034*sign*cos(i*pi/4),tau*i/192,.39) for i in range(193)]
            g.duct(pts,.073*s,"Accent",drape,4,False)
        # Two hammered rings share one cross pin with a drop of dark glass.
        p = wrap(.23,fasten,.58)
        # Fit a plane over a six-centimetre area, then push the rim clear
        # of raised pleats. Bind the rigid piece to a single weight set.
        dx = wrap(.23,fasten+.165,.34) - wrap(.23,fasten-.165,.34)
        dy = wrap(.35,fasten,.34) - wrap(.11,fasten,.34)
        n = dx.cross(dy).normalized()
        u = Z.cross(n).normalized()
        v = n.cross(u)
        bump = max((wrap(.23+.134*sin(tau*j/16),fasten+.17*cos(tau*j/16),.42)-p).dot(n)
                   for j in range(16))
        p += n*max(.08*s,bump)
        fixed = drape(p)
        g.drum(p-n*.55*s,n,1.56*s,2.78*s,2.78*s,"Leather",fixed,u,32)
        for radius,thick,mat in ((2.94,.27,"Shell"),(2.3,.118,"Accent")):
            g.duct([p+.295*n*s+s*radius*(u*cos(i*tau/36)+v*sin(i*tau/36)) for i in range(37)],
                   thick*s,mat,fixed,8,False)
        g.duct([p+(n*.35+u*k+v*k*.49)*s for k in (-3.51,3.51)],.164*s,"Metal",fixed,8)
        g.drum(p+n*.49*s,n,.45*s,1.36*s,1.36*s,"Accent",fixed,u,8)
        g.drum(p+n*.74*s,n,.22*s,.98*s,.98*s,"Panel",fixed,u,8)
        g.drum(p+n*.89*s,n,.14*s,.43*s,.43*s,"Shell",fixed,u,8)

    def sash(self):
        """Soft bias-cut belt, half-tucked return and a copper purse."""
        g,s = self.g,self.s
        def tie(t,a,d):
            h = t + .028*sin(a) + .017*sin(3.*a)
            # Keep the roll clear of the crossing placket and waist stud.
            return self.torso(h,a,d+.32+.26*sin(h*83.+2.3*sin(a)))
        bind = self.binding
        g.segment(tie,.139,.302,2.57,"Second",bind,thick=1.43,cols=68,rows=12)
        for h in (.153,.272,.287):
            g.segment(tie,h,h+.011,2.76,"Accent",bind,thick=.46,cols=68,rows=1)
        for lo,hi in ((.348,.491),(.58,.704)):
            g.segment(tie,.113,.323,2.93,"Leather",bind,thick=.76,
                      u0=lo,u1=hi,cols=4,rows=12,bias=lambda t,a,u,v:(t,a+.18*v))
        a = -.659
        n,u = X*sin(a)-Y*cos(a), X*cos(a)+Y*sin(a)
        c = tie(.202,a,3.6)
        wt = bind(c)
        g.plate(c,10.2*s,10.6*s,3.83*s,"Leather",wt,n,u,1.48*s,4)
        g.plate(c+n*1.98*s+Z*1.64*s,10.37*s,6.88*s,1.19*s,"Drill",wt,n,u,1.16*s,3)
        g.plate(c+n*2.69*s,3.33*s,4.86*s,.42*s,"Leather",wt,n,u,.32*s)
        g.drum(c+n*2.94*s,n,.49*s,1.24*s,1.24*s,"Shell",wt,u,16)
        g.drum(c+n*3.18*s,n,.21*s,.72*s,.72*s,"Accent",wt,u,16)

    def service(self):
        """Bib, rawhide cross straps, turned edges and the lounge's sun pin."""
        g, s = self.g, self.s
        bind = self.binding

        def apron(t, a, d):
            # Vertical flutes below a tied waist and a small amount of
            # diagonal tension between the two top corners and the belt.
            folds = (.24*sin(19.*a+1.7*t) + .19*sin(9.*a-3.*t)) * (1.-smooth(t,.09,.61))
            folds += .16*sin(43.*t - 6.*abs(a)) * smooth(t,.27,.56)
            if self.full:
                folds += 1.12*exp(-((t-.34)*7.4)**2)*(1.-smooth(abs(a),.52,1.26))
            return self.torso(t,a,d+folds)

        def cut(t,a,u,v):
            width = 1.38 - .835*smooth(t,.24,.619)
            return t - .031*(1.-a*a)*(v**4) + .027*a*a*(1.-v)**3, width*a

        g.segment(apron,-.031,.681,2.58,"Second",bind,thick=1.2,
                  u0=-1.,u1=1.,cols=44,rows=32,bias=cut)
        for edge in (.014,.029):
            for side in (-1.,1.):
                path = [apron(*cut(-.031+.712*i/40,side*(1.-edge),0.,i/40),2.68) for i in range(41)]
                g.duct(path,.065*s,"Piping",bind,4)
            for h in (edge,1.-edge):
                path = [apron(*cut(-.031+.712*h,i/22.,0.,h),2.68) for i in range(-22,23)]
                g.duct(path,.066*s,"Accent" if h > .5 else "Web",bind,4)

        def strap(t,a,u,v):
            return t, a+side*(.428+.42*smooth(t,.626,.91))

        def cross(t,a,u,v):
            return t, pi + a + side*(1.74*v-.99)

        # Riveted tabs on the front, with narrow crossed straps anchored
        # at the small of the back. Lapels cover the top ends.
        for side in (-1.,1.):
            g.segment(apron,.573,.88,2.98,"Leather",bind,thick=1.35,
                      u0=-.073,u1=.073,cols=4,rows=14,bias=strap)
            g.segment(self.torso,.209,.865,2.02+.16*side,"Web",bind,thick=.79,
                      u0=-.075,u1=.075,cols=4,rows=23,bias=cross)
            for offset in (-.05,.05):
                g.duct([apron(*strap(.589+.25*i/22,offset,0.,0.),3.08)
                        for i in range(23)],.047*s,"Piping",bind,4)
            for t in (.6,.652):
                _, a = strap(t,0.,0.,0.)
                n = X*sin(a)-Y*cos(a)
                p = apron(t,a,3.04)
                g.drum(p,n,.31*s,.55*s,.55*s,"Shell",bind,n=12)
                g.drum(p+n*.16*s,n,.13*s,.34*s,.34*s,"Accent",bind,n=10)

        g.segment(apron,.187,.253,3.09,"Leather",bind,thick=2.31,cols=88,rows=4)
        for h in (.197,.241):
            g.duct([apron(h,-pi+tau*i/90,3.2) for i in range(91)],.065*s,"Piping",bind,4,capped=False)

        # A narrow pen slip and folded docket sit just inside the welt.
        for lo,hi,top in ((-.793,-.047,.147),(.037,.832,.163)):
            g.segment(apron,-.007,top,3.24,"Second",bind,thick=.89,u0=lo,u1=hi,cols=18,rows=8)
            g.segment(apron,top-.016,top,3.47,"Web",bind,thick=.46,u0=lo,u1=hi,cols=18,rows=2)
        g.segment(apron,.129,.219,3.32,"Label",bind,thick=.31,u0=-.64,u1=-.327,cols=7,rows=3,
                  bias=lambda t,a,u,v:(t-.029*u,a-.035*v))
        for a in (.252,.336):
            g.duct([apron(t,a,3.32) for t in (.145,.166,.203,.231)],.31*s,
                   "Metal" if a < .3 else "Shell",bind,8)

        # Brass setting and an enamel sun rising over two parallel lines.
        a = .165
        normal, right = X*sin(a)-Y*cos(a), X*cos(a)+Y*sin(a)
        p = apron(.528,a,2.88)
        harness = bind(p)
        g.drum(p,normal,.49*s,2.43*s,2.43*s,"Shell",harness,n=24)
        g.drum(p+normal*.26*s,normal,.15*s,2.13*s,2.13*s,"Panel",harness,n=24)
        q = p + normal*.39*s
        g.duct([q + (Z*(1.23*sin(i*pi/16)-.23)+right*1.23*cos(i*pi/16))*s
                for i in range(17)],.145*s,"Accent",harness,5)
        for h,r in ((-.25,1.76),(-.85,1.29)):
            g.duct([q+Z*h*s+right*i*s*r for i in (-1.,1.)],.121*s,"Accent",harness,6)

    def watch(self):
        """Service tunic with brass collar braid, breast ribbons and key case."""
        g,s = self.g,self.s
        for sign in (-1.,1.):
            # Recessed breast-pocket slit on a diagonal welt.
            lo,hi = sorted((sign*.282,sign*.912))
            for h,k,d,cloth in ((.556,.624,1.51,"Second"),(.602,.615,1.73,"Piping"),(.593,.603,1.75,"Knit")):
                g.segment(self.torso,h,k,d,cloth,self.binding,thick=.73,u0=lo,u1=hi,cols=14,rows=2,
                          bias=lambda t,a,u,v:(t+.035*(abs(a)-.28),a))
            a = sign*.528
            p = self.torso(.698,a,2.03)
            normal = V((sin(a),-cos(a),.136)).normalized()
            u = Z.cross(normal).normalized()
            v = normal.cross(u)
            fixed = self.binding(p)
            def tag(x,z,d,w,h,depth,cloth,bevel=.11):
                g.plate(p+(u*x+normal*d+v*z)*s,w*s,h*s,depth*s,cloth,fixed,normal,u,bevel*s)
            if sign > 0.:
                tag(0.,0.,0.,7.,2.67,.81,"Leather",.32)
                tag(0.,0.,.38,6.69,2.4,.31,"Metal",.19)
                bands = ("Shell","Second","Accent","Piping","Accent","Knit","Label","Drill")
                for j in range(2):
                    for i in range(4):
                        x,z = (i-1.5)*1.555,(j-.5)*.97
                        tag(x,z,.52,1.46,.826,.18,bands[4*j+i],.045)
                        tag(x-.32,z,.598,.14,.80,.086,"Accent" if j==0 else "Piping",.03)
            else:
                # A double eclipse pin above a slim name strip.
                tag(0.,-.89,.19,6.87,.85,.6,"Metal")
                tag(.04,-.89,.49,6.24,.62,.16,"Insert")
                for x,r in ((-1.49,1.15),(1.42,.86)):
                    c = p + s*(u*x+v*1.18)
                    g.drum(c,normal,.75*s,r*s,r*s,"Accent",fixed,u,20)
                    g.drum(c+normal*.37*s,normal,.14*s,r*.68*s,r*.68*s,"Second",fixed,u,20)
                tag(0.,1.18,.491,5.95,.24,.22,"Label",.075)
        g.segment(self.torso,.173,.244,1.93,"Leather",self.binding,thick=1.49,cols=68,rows=4)
        mark = self.torso(.208,.075,2.36)
        pin = self.binding(mark)
        for bias,w,h,d,mat in ((0.,6.1,3.54,.72,"Metal"),(.32,5.67,3.12,.42,"Insert"),(.59,1.57,2.56,.22,"Accent")):
            g.plate(mark+FRONT*bias*s,w*s,h*s,d*s,mat,pin,bevel=.23*s)

    def packet(self):
        """Salt-worn asymmetric waistcoat and a clipped fare recorder."""
        g,s = self.g,self.s
        for side in (-1.,1.):
            lo,hi = sorted((.193*side,1.19*side))
            # Expose a deep taper of the lighter undershirt at the chest.
            def seam(t,a,u,v):
                outer = smooth(abs(a), .19,1.19)
                return t + .026*outer - .031*(1.-v)*outer, a+side*.374*smooth(v,.43,1.)*(1.-outer)
            g.segment(self.torso,.353,.785,1.68,"Second",self.binding,
                      thick=.79,u0=lo,u1=hi,cols=16,rows=18,bias=seam)
            a,b = sorted((.174*side,.235*side))
            g.segment(self.torso,.353,.786,1.88,"Leather",self.binding,
                      thick=.57,u0=a,u1=b,cols=3,rows=21,bias=seam)
            pts = [self.torso(*seam(.361+.415*i/36,.235*side,0.,.02+.955*i/36),1.985) for i in range(37)]
            g.duct(pts,.079*s,"Piping",self.binding,5)
        center = self.torso(.64,-.465,3.25)
        n = V((-.45,-.89,.16)).normalized()
        right = (Z.cross(n) - Z*.442).normalized()
        fixed = self.binding(center)
        for d,w,h,length,mat in ((0.,4.16,5.62,1.0,"Leather"),(.63,3.69,5.11,.75,"Metal"),
                                 (1.01,3.36,4.79,.38,"Insert"),(1.31,2.59,2.84,.31,"Panel")):
            g.plate(center+n*d*s,w*s,h*s,length*s,mat,fixed,n,right,.37*s)
        for j in range(3):
            c = center + s*(n*1.51+n.cross(right)*(.56-.57*j))
            g.plate(c,(1.95-.47*j)*s,.19*s,.13*s,"Signal" if j==0 else "Label",fixed,n,right,.05*s)

    def pockets(self):
        g,s=self.g,self.s
        if not self.formal and not g.role.startswith("packet_"):
            for side in (-1.,1.):
                if side > 0. and self.line in ("carrier", "ranger"):
                    continue
                a,b = sorted((side*.379,side*1.128))
                def patch(t,q,u,v):
                    return t-.037*smooth(abs(q),.83,1.14),q+side*(1.-v)*.131
                g.segment(self.torso,.068,.343,1.94,"Drill",self.binding,
                          thick=1.21,u0=a,u1=b,cols=12,rows=12,bias=patch)
                g.segment(self.torso,.268,.362,2.37,"Second",self.binding,
                          thick=1.18,u0=a,u1=b,cols=12,rows=5,
                          bias=lambda t,q,u,v:patch(t,q,u,.74+v*.26))
                g.segment(self.torso,.276,.288,2.54,"Web",self.binding,thick=.52,u0=a,u1=b,cols=12,rows=1,
                          bias=lambda t,q,u,v:patch(t,q,u,.76+v*.031))
                p = self.torso(*patch(.298,side*.732,.50,.82),2.67)
                normal = V((side*.65,-.76,0.))
                g.drum(p,normal,.38*s,.57*s,.57*s,"Metal",self.binding,n=12)
        if g.role.startswith("packet_"):
            # On the full cut, keep this pocket low and inset. A raised
            # second bag rim would pass through the reaching forearm.
            for (lo,hi,d,mat) in ((.163,.276,1.63,"Leather"),(.20,.26,1.89,"Second"),
                                  (.26,.274,1.91,"Web")):
                g.segment(self.torso,lo,hi,d,mat,self.binding,thick=.83,u0=-.977,u1=-.288,
                          cols=14,rows=4,bias=lambda t,a,u,v:(t+.083*u,a))
        # A two-tone enamel brooch in the formal cut, or a brass transit pass
        # with a punched corner and three etched strips on a work jacket.
        a = .69
        normal = V((sin(a),-cos(a),0.))
        tang = V((cos(a),sin(a),0.))
        c = self.torso(.663,a,1.91)
        fixed = self.binding(c)
        if self.formal:
            g.drum(c,normal,.89*s,2.33*s,2.33*s,"Metal",fixed,tang,6)
            for j in range(3):
                rot = j*tau/3.
                plane = tang*cos(rot)+Z*sin(rot)
                loc = c+normal*.56*s+plane*.94*s
                g.plate(loc,1.63*s,.71*s,.44*s,"Accent" if not j else "Insert",fixed,normal,plane,bevel=.18*s)
            g.drum(c+normal*.71*s,normal,.32*s,.434*s,.434*s,"Shell",fixed,n=12)
        else:
            g.plate(c,6.74*s,4.95*s,1.07*s,"Leather",fixed,normal,tang,.7*s)
            g.plate(c+normal*.52*s,6.17*s,4.21*s,.39*s,"Shell",fixed,normal,tang,.48*s)
            for i in range(3):
                g.plate(c+normal*.75*s+Z*(1.02-1.*i)*s+tang*.66*s,3.02*s,.32*s,.13*s,
                        "Insert" if i<2 else "Accent",fixed,normal,tang,.06*s,1)
            g.drum(c+normal*.76*s-tang*1.8*s,normal,.22*s,.52*s,.52*s,"Insert",fixed,n=12)
        if self.line in ("carrier","ranger"):
            # Cross-body mailbag. The band continues over the rear yoke, and
            # follows the same weighted torso surface as the jacket.
            def bind(t,a,u,v):
                return t,a+1.32-2.23*(.5-.5*cos(pi*v))
            def rear(t,a,u,v):
                return t,pi-a-.99+1.91*(.5-.5*cos(pi*v))
            for start in (bind,rear):
                lo,hi = (-.126,.126) if start is bind else (.126,-.126)
                g.segment(self.torso,.254,.872,2.42,"Leather",self.binding,
                          thick=1.28,u0=lo,u1=hi,cols=6,rows=36,bias=start)
                for a in (-.109,.109):
                    g.duct([self.torso(*start(.254+.618*i/46,a,0.,i/46),2.574)
                            for i in range(47)],.093*s,"Piping",self.binding,5)
            center = self.torso(.337,.79,4.42)
            n = V((.781,-.624,0.))
            u = Z.cross(n)
            wt = self.binding(center)
            g.plate(center,15.5*s,13.5*s,5.74*s,"Leather",wt,n,u,1.4*s,4)
            g.plate(center+n*2.41*s,14.38*s,12.4*s,1.56*s,"Drill",wt,n,u,1.18*s,4)
            g.plate(center+n*3.29*s+Z*2.98*s,14.2*s,6.8*s,1.11*s,"Second",wt,n,u,1.02*s,4)
            for side in (-1.,1.):
                c = center+n*3.99*s+u*side*4.02*s
                g.plate(c,2.37*s,8.34*s,.64*s,"Leather",wt,n,u,.42*s)
                g.plate(c+n*.41*s,2.83*s,2.6*s,.57*s,"Metal",wt,n,u,.31*s)
                g.plate(c+n*.7*s,1.88*s,1.81*s,.16*s,"Insert",wt,n,u,.16*s)

    def footwear(self):
        g,s = self.g,self.s
        for side in ("l", "r"):
            ankle = g.j["foot_"+side]
            axis = (g.j["calf_"+side]-ankle).normalized()
            skin = g.fabric["boots"].skin
            # Keep the boot's actual laces and vamp visible. Set a flexible
            # welt that follows the boot mouth and disappears inside the leg.
            along = (X - axis * axis.x).normalized()
            front = axis.cross(along)
            boot = g.fabric["boots"].bvh
            leg = g.fabric["legs"].bvh
            def welt(t,a,extra):
                radius = (cos(a)*along + sin(a)*front)
                pt = ankle + axis * (t + .45*sin(a+.42))*s
                d = max((tree.ray_cast(pt, radius, 10.*s)[3] or 0.) for tree in (boot, leg))
                k = max(5.*s, min(d, 7.55*s))
                return pt + radius * (k + (.12*sin(4.*a+t*.7)+extra)*s)
            rim = max((p-ankle).dot(axis) / s for p in g.fabric["boots"].p if p.x*ankle.x > 0.)
            h = rim + (.38 if self.formal else 1.51)
            g.segment(welt,h-(2.76 if self.formal else 5.61),h,.39,"Leather",skin,thick=1.5,cols=32,rows=8)
            g.segment(welt,h-.8,h,.64,"Second",skin,thick=.96,cols=32,rows=2)
            if not self.formal:
                g.segment(welt,h-3.31,h-1.29,.65,"Web",skin,thick=1.16,cols=32,rows=3)
                a = .0 if side=="l" else -pi
                pos = welt(h-2.35,a,.83)
                n = along * (1. if side=="l" else -1.)
                g.plate(pos,3.57*s,2.27*s,.45*s,"Insert",skin,n,axis.cross(n),.25*s)
                g.plate(pos+n*.24*s,2.56*s,1.25*s,.19*s,"Leather",skin,n,axis.cross(n),.14*s)

    def sleeve(self):
        # A chain-stitched patch follows the actual upper sleeve in bind pose.
        # Each piece takes the same twist weights as the fabric below it.
        g,s = self.g,self.s
        side = "l" if self.line in ("carrier","court","street") else "r"
        shoulder = g.j["upperarm_" + side]
        elbow = g.j["lowerarm_" + side]
        axis = (elbow-shoulder).normalized()
        right = X if side == "l" else -X
        radial = (right-axis*axis.dot(right)).normalized()
        across = axis.cross(radial)
        def panel(t,a,d):
            p = shoulder.lerp(elbow, t)
            n = radial*cos(a) + across*sin(a)
            _,_,_,dist = self.knit.bvh.ray_cast(p,n,17.*s)
            return p + n*((dist or 6.5*s)+d*s)
        skin = self.knit.skin
        def patch(lo,hi,start,end,d,cloth,cols=8,rows=3):
            g.segment(panel,lo,hi,d,cloth,skin,thick=min(.46,d+.08),u0=start,u1=end,cols=cols,rows=rows)
        if self.formal:
            patch(.347,.561,-.34,.34,.24,"Second")
            for j in range(3 if self.line == "court" else 2):
                t = .392 + .055*j
                patch(t,t+.022,-.242,.242,.36,"Accent",6,1)
        else:
            patch(.306,.606,-.602,.602,.38,"Web",14,8)
            patch(.328,.585,-.542,.542,.47,"Drill",14,6)
            for j in range(3):
                height = (.067,.155,.108)[j]
                a = -.24+j*.22
                patch(.527-height,.527,a-.064,a+.064,.57,"Accent" if j==1 else "Piping",2,4)
            patch(.542,.553,-.421,.421,.59,"Label",10,1)
            # Small paired bar tacks secure the insignia corners.
            for a in (-.469,.469):
                for t in (.343,.56):
                    patch(t,t+.008,a-.04,a+.04,.56,"Second",1,1)
