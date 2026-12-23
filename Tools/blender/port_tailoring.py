"""Service uniforms cut in the MetaHuman bind pose, measured in centimetres.

The curved fronts and facings share the weights of the underlying jacket.
Metal pins, keys and card holders each take a single set at the attachment.
"""
from __future__ import annotations
from math import sin, cos, pi, tau
from mathutils import Vector as V

from citizen_tailoring import X, Y, Z, FRONT, smooth


def radial(theta):
    return X * sin(theta) - Y * cos(theta)


def tangent(theta):
    return X * cos(theta) + Y * sin(theta)


class Department:
    def __init__(self, cut):
        self.c, self.g, self.s, self.at, self.skin = cut, cut.g, cut.s, cut.torso, cut.binding
        self.shop = cut.department == "shop"
        self.archive = cut.department == "folio"

    def seam(self, t0, t1, a, d, r, mat, num=27):
        path = []
        for j in range(num):
            t = t0 + (t1-t0)*j/(num-1)
            path.append(self.at(t, a(t) if callable(a) else a, d))
        self.g.duct(path, r*self.s, mat, self.skin, count=5)

    def strip(self, lo, hi, a, b, height, mat, bias=None, cols=10, rows=5, thick=.72):
        self.g.segment(self.at, lo, hi, height, mat, self.skin, u0=a, u1=b, bias=bias,
                       cols=cols, rows=rows, thick=thick)

    def coat(self):
        # Curved hem in back and under the arms. Pleat the two halves of
        # the yoke over the shoulder blades, like a real action back.
        self.fit()
        def hem(t, a, u, v):
            drop = .032*(1.-cos(a)) + .009*sin(3.2*a)
            return t - (1.-v)**3 * drop, a
        self.strip(.015, .997, -pi, pi, 1.23, "Drill", hem, 80, 50, 1.77)
        for t, h, d, m in ((.012,.046,1.56,"Second"),(.049,.054,1.38,"Web")):
            self.strip(t,h,-pi,pi,d,m,lambda t,a,u,v:hem(t,a,u,v*.045),80,2)
        for sign in (-1, 1):
            def rear(t,a,u,v):
                return t+.097*(1.-v)*smooth(abs(a),pi,1.71),a
            a,b = sorted((1.66*sign, (pi-.015)*sign))
            self.strip(.565,.911,a,b,1.56,"Second",rear,17,10)
            self.strip(.569,.583,a,b,1.73,"Accent" if self.shop else "Drill",
                       lambda t,a,u,v:rear(t,a,u,.043*v),17,2)
            self.seam(.066,.571,2.36*sign,1.4,.089,"Second")
            self.seam(.074,.571,2.42*sign,1.4,.065,"Web")
            # (a side panel of the other cloth sank into the folds in places: sewn seams instead)
            for a in (1.22, 1.58):
                self.seam(.066,.70,lambda t:sign*(a+.11*sin(pi*(t-.066)/.634)),1.38,.07,"Web")
        if self.shop:
            self.work_front()
        else:
            self.dress_front()
        self.collar()

    def dress_front(self):
        # Tucked shirt and folded coat fronts. Curve the notch with two
        # opposing arcs. The outer shoulder seam ends below the facing.
        def opening(t):
            return .022+.397*smooth(t,.366,.831)-.23*smooth(t,.777,1.)
        self.strip(.37,.986,-.48,.48,1.49,"Second",cols=18,rows=22)
        self.strip(.415,.987,-.034,.035,1.67,"Knit",cols=3,rows=21)
        for t in (.566,.653,.74):
            self.fastener(t,0.,1.76,.32)
        for sign in (-1, 1):
            def panel(t,a,u,v):
                # Local u always increases toward the body's left.
                f = u if sign>0 else 1.-u
                phi = (1.-f)*opening(t)+f*1.258
                return t,sign*phi
            self.strip(.042,.988,-1.,1.,1.82,"Drill",panel,26,33,1.1)
            self.seam(.056,.76,lambda t:sign*(.803+.105*sin(t*9.)),1.95,.068,"Second")
            def lapel(t,a,u,v):
                f = u if sign>0 else 1.-u
                phi = opening(t) + f*(.043+.342*v**.87)
                return t-.071*f*smooth(v,.65,1.),sign*phi
            def lapel_ring(t,a,d):
                # A broad roll to catch light on the folded edge.
                k = smooth(abs(a)-opening(t),.013,.372)
                return self.at(t,a,d+.43*sin(pi*k)*smooth(t,.39,.73))
            mat = "Second" if self.archive else "Knit"
            self.g.segment(lapel_ring,.37,.957,2.18,mat,self.skin,thick=1.,cols=9,rows=19,
                           u0=-1.,u1=1.,bias=lapel)
            self.seam(.381,.933,lambda t:sign*(opening(t)+.013),2.33,.119,"Accent",37)
            if not self.archive:
                self.seam(.455,.923,lambda t:sign*(opening(t)+.047),2.46,.056,"Second",29)
            # Two horizontal pocket welts with narrow dark openings.
            a,b = sorted((sign*.33,sign*.966))
            for t,h,d,m in ((.203,.26,2.11,"Second"),(.24,.259,2.28,"Knit"),(.237,.247,2.38,"Drill")):
                self.strip(t,h,a,b,d,m,lambda t,a,u,v:(t+.037*(abs(a)-.32),a),13,2)
        for j in range(4):
            self.fastener(.114+.079*j,.012,1.93,.61,.13)
        if self.archive:
            self.folio()
        else:
            self.insignia()

    def fastener(self, t, angle, d, radius, extra=0.):
        p = self.at(t,angle,d)
        s,n,w = self.s,radial(angle),self.skin(p)
        for h,r,b,slot in ((.34,1.16,0.,"Leather"),(.267,1.,.212,"Shell"),(.068,.68,.36,"Accent")):
            self.g.drum(p+n*(b+extra)*s,n,h*s,radius*r*s,radius*r*s,slot,w,n=14)

    def insignia(self):
        # Brass transit seal. A tilted orbit crosses the enamel well, with
        # a tiny star at the ascending node. Two speed marks echo the seal.
        g,s = self.g,self.s
        a = .674
        p = self.at(.708,a,2.39)
        n,r = radial(a),tangent(a)
        w = self.skin(p)
        for d,thick,h,slot in ((0.,.74,2.38,"Leather"),(.434,.23,2.225,"Shell"),
                               (.58,.26,1.977,"Insert"),(.737,.14,.67,"Accent")):
            g.drum(p+d*n*s,n,thick*s,h*s,h*s,slot,w,n=36)
        u,v = r*.828+Z*.561,Z*.828-r*.561
        g.duct([p+s*(n*.837+u*(2.64*cos(j*tau/36))+v*(.84*sin(j*tau/36)))
                for j in range(37)],.116*s,"Accent",w,6,False)
        g.drum(p+(n*.863+u*2.49)*s,n,.33*s,.323*s,.323*s,"Label",w,n=13)
        for j in range(2):
            g.plate(p+s*(n*.45-Z*(3.15+.52*j)),(4.45-.88*j)*s,.28*s,.34*s,"Shell",w,n,r,.08*s)
        # Credential clip. Its wire drops from the seam into the welt.
        a = -.705
        p = self.at(.582,a,2.62)
        n,r,w = radial(a),tangent(a),self.skin(p)
        for d,wd,h,thk,mat in ((0.,8.43,3.6,1.26,"Leather"),(.69,7.94,3.11,.48,"Shell"),
                               (1.,7.32,2.56,.32,"Panel")):
            g.plate(p+n*d*s,wd*s,h*s,thk*s,mat,w,n,r,.51*s,3)
        for j,ht in enumerate((.56,1.46,.96,1.39,.57,.74,1.5)):
            g.plate(p+s*(n*1.19+r*(.33*j-2.76)),.158*s,ht*s,.081*s,
                    "Label" if j!=1 else "Signal",w,n,r,.052*s)
        for j in range(2):
            g.plate(p+s*(n*1.19+r*(1.35-.38*j)+Z*(.33-.58*j)),(2.98-.76*j)*s,.16*s,.076*s,
                    "Label" if j else "Second",w,n,r,.06*s)
        for j in range(2):
            self.g.duct([self.at(.56-.302*i/27,-.806+.41*sin(i*pi/44)-.024*j,2.47+.49*cos(i*pi/54))
                         for i in range(28)],.081*s,"Shell" if j else "Leather",self.skin,6)


    def folio(self):
        # Woven bookmark pinned through a pair of brass keepers. A narrow
        # satin stripe follows each curved edge down to the stitched loop.
        g,s = self.g,self.s
        def ribbon(t, a, u, v):
            return t, a+.068*sin(1.4+v*2.23)
        for a,b,d,m in ((-.798,-.598,2.27,"Knit"),(-.757,-.638,2.48,"Shell"),
                        (-.743,-.656,2.56,"Second")):
            self.strip(.231,.671,a,b,d,m,ribbon,5,15)
        for t in (.303,.338,.62):
            self.strip(t,t+.014,-.82,-.575,2.68,"Accent",
                       lambda t,a,u,v:ribbon(t,a,u,(t-.231)/.44),8,1)
        a = .686
        p = self.at(.626,a,2.4)
        r,n,w = tangent(a),radial(a),self.skin(p)
        g.plate(p,5.64*s,5.02*s,.89*s,"Leather",w,n,r,.95*s,4)
        for i in (-1.,1.):
            for j in range(3):
                g.plate(p+s*(r*(1.13*i)+Z*(1.23-j*1.02)+n*.56),2.088*s,.47*s,.27*s,
                        "Shell" if j!=1 else "Label",w,n,r+.261*Z*i,.156*s)

    def work_front(self):
        g,s = self.g,self.s
        # Colour-blocked coverall front. Wrinkles relax toward a sturdy
        # zip, with independent teeth where they catch a glancing light.
        def zip_angle(t):
            return -.038+.09*smooth(t,.2,.73)
        def zip_bias(t,a,u,v):
            return t, a+zip_angle(t)
        self.strip(.07,.971,-.128,.128,1.63,"Second",zip_bias,7,33)
        self.strip(.07,.948,-.041,.041,1.84,"Knit",zip_bias,3,33)
        for side in (-1.,1.):
            self.seam(.112,.944,lambda t:zip_angle(t)+side*.103,1.755,.064,"Accent")
            self.seam(.114,.952,lambda t:zip_angle(t)+side*.026,1.911,.094,"Metal")
        for i in range(43):
            t=.126+i*.019
            self.strip(t,t+.008,-.022,.022,1.973,"Insert" if i%3 else "Metal",zip_bias,1,1,.19)
        # Stamped pull tab and fabric tug.
        p = self.at(.859,zip_angle(.859),2.22)
        w = self.skin(p)
        g.plate(p,1.53*s,2.16*s,.76*s,"Metal",w,bevel=.43*s)
        g.plate(p+s*(FRONT*.41-Z*1.43),1.15*s,2.46*s,.43*s,"Shell",w,bevel=.41*s)
        g.plate(p+s*(FRONT*.66-Z*2.86),.706*s,2.92*s,.31*s,"Knit",w,bevel=.19*s)
        for sign in (-1.,1.):
            a,b = sorted((sign*.123,sign*1.473))
            for t,h,d,m in ((.663,.97,1.81,"Second"),(.667,.695,2.27,"Accent"),(.703,.72,2.22,"Shell")):
                self.strip(t,h,a,b,d,m,lambda t,a,u,v:(t-.114*smooth(abs(a),.25,1.4),a),29,15 if h>.95 else 3)
            def pocket(t,a,u,v):
                return t-.036*abs(a), a+sign*.024*sin(v*4.8)
            a,b = sorted((sign*.209,sign*.847))
            self.strip(.335,.628,a,b,1.94,"Drill",pocket,13,12,1.06)
            self.strip(.338,.619,a+.027,b-.027,2.12,"Second",pocket,13,12,1.16)
            self.strip(.352,.622,a+.063,b-.063,2.32,"Drill",pocket,13,12)
            self.strip(.54,.621,a+.023,b-.023,2.72,"Second",pocket,12,4,.85)
            self.strip(.546,.56,a+.021,b-.021,2.87,"Drill",pocket,12,2)
            self.fastener(.563,sign*.508,2.93,.479)
        # Twin grease pencils poke out from two covered slots.
        a=-.995
        p=self.at(.484,a,2.11)
        n,r,w=radial(a),tangent(a),self.skin(p)
        for j,m in enumerate(("Accent","Shell")):
            q=p+r*(j-.5)*1.25*s
            g.drum(q,Z,11.8*s,.51*s,.51*s,"Metal",w,n=12)
            g.drum(q+5.12*s*Z,Z,2.96*s,.571*s,.571*s,m,w,n=12)
            g.plate(q+s*(.62*n+4.65*Z),.23*s,2.57*s,.21*s,"Insert",w,n,r,.106*s)
        for t in (.376,.471):
            self.strip(t,t+.045,-1.13,-.843,2.99,"Web",cols=6,rows=2,thick=1.41)
        # A recessed service lamp on the opposite breast. Tiny flush rims
        # and a limited emissive pip keep the glass readable at night.
        a=.521
        p=self.at(.417,a,2.74)
        n,r,w=radial(a),tangent(a),self.skin(p)
        for radius,d,h,m in ((2.66,0.,1.03,"Leather"),(2.4,.65,.61,"Insert"),(2.,.97,.47,"Metal"),
                              (1.66,1.26,.23,"Panel"),(.601,1.46,.25,"Signal")):
            g.drum(p+n*d*s,n,h*s,radius*s,radius*s,m,w,n=24)
        for j in range(8):
            theta=j*pi*.25
            g.plate(p+(1.45*n+1.33*(cos(theta)*r+sin(theta)*Z))*s,.22*s,.39*s,.18*s,
                    "Shell",w,n,r*cos(theta)+Z*sin(theta),.096*s)
        # Wide waist and left side instrument case. Stay above the lap.
        self.strip(.091,.179,-pi,pi,1.89,"Leather",cols=78,rows=4,thick=1.16)
        self.strip(.117,.154,-pi,pi,2.08,"Web",cols=78,rows=2)
        for j in range(-3,4):
            if j==0:
                continue
            a=j*.824
            self.strip(.074,.202,a-.072,a+.072,2.27,"Second",cols=5,rows=5,thick=1.)
        p=self.at(.137,0.,2.46)
        w=self.skin(p)
        g.plate(p,7.54*s,5.21*s,1.63*s,"Insert",w,bevel=.61*s)
        g.plate(p+.891*FRONT*s,4.96*s,3.64*s,.69*s,"Metal",w,bevel=.56*s)
        g.plate(p+1.31*FRONT*s,3.68*s,.841*s,.245*s,"Seal",w,bevel=.3*s)
        for t,h,d,m in ((.092,.336,3.36,"Leather"),(.221,.334,3.94,"Second"),(.232,.244,4.1,"Shell")):
            self.strip(t,h,.707,1.397,d,m,cols=16,rows=5,thick=2.4 if t<.2 else .93)
        self.fastener(.264,.954,4.13,.634)
        self.fastener(.264,1.156,4.13,.634)

    def fit(self):
        """Flow each panel from the waist to the measured neck in one
        surface. Smooth the support radii over the shoulder. A sleeve
        cannot determine the depth of the front placket."""
        from mathutils.bvhtree import BVHTree
        from math import floor
        from citizen_tailoring import mix
        g,s,c = self.g,self.s,self.c
        neck,body = g.neck, c.face
        face = BVHTree.FromPolygons(body.points,[f for f in body.faces
            if max(body.points[i].z for i in f)<neck.z+2.18*s])
        wide = 1. if c.full else 0.
        support = []
        n=112
        # t=.70 is roughly level with the sleeve seam. Follow the
        # underlying shoulder toward the base of the neck and fit from
        # above to avoid catching either side of the underarm.
        for i in range(n):
            a=tau*i/n
            direction = radial(a)
            lateral = sin(a)**2
            back=smooth(-cos(a),-.45,.56)
            shoulder_seam=.25+.75*max(lateral,back)
            p = c.torso(.689,a,1.26)
            r = (p-g.org.lerp(neck,.689)).dot(direction)
            q = c.torso(.761,a,1.26)
            r2 = (q-g.org.lerp(neck,.761)).dot(direction)
            throat = 6.74+.342*cos(a)+.43*lateral+.85*wide
            start = neck+Z*(.91*s)
            m=face.ray_cast(start,direction,10.6*s)[3]
            if m and m<9.4*s:
                throat = max(throat,m/s+.14)
            pts = []
            for j in range(25):
                v=j/24
                t=.689+.311*v
                target = g.org.lerp(neck,t)
                # Cubic Hermite in radius. Greater depth through the deltoid
                # supports the tabs on the forward slope of the shoulder.
                k=1.-v
                shoulder = (.3+.7*lateral)*s*(1.03+wide*.88)
                radius = r*k*k*(1+2*v) + (r2-r)*2.45*v*k*k + throat*s*v*v*(3.-2*v)
                radius += s*v*v*k*(4.35+15.06*lateral+4.91*wide)+shoulder*sin(v*pi)
                # The sculpted face includes the first strip of the shoulder
                # over the acromion. Carry the outer line to the sleeve cap
                # before the curve turns toward the nape.
                armhole = smooth(v,.018,.381)*(1.-smooth(v,.658,1.))
                radius+=s*shoulder_seam*(1.39+2.73*wide)*armhole
                radius+=s*(1.-wide)*2.04*(lateral**2)*armhole
                target += direction*radius
                z = target.z + s*(v*v*(.819-.94*cos(a)) + (3.89*lateral+wide*1.12)*v*sin(pi*v))
                # Meet the clavicle and any exposed face patch. The head
                # belongs to a different component with its own animation.
                for tree in (face,c.knit.bvh):
                    h = tree.ray_cast(V((target.x,target.y,neck.z+8.*s)),-Z,22.*s)[0]
                    if h is not None and h.z<neck.z+2.56*s:
                        z=max(z,min(h.z+.749*s,z+2.58*s)*smooth(v,0.,.46)
                              +z*(1.-smooth(v,0.,.46)))
                ease=smooth(v,.046,.52)*(1.-.55*smooth(v,.834,1.))
                z+=s*ease*shoulder_seam*(.84+1.87*wide)
                z+=s*(1.-wide)*.69*ease*(lateral**2)
                target.z=z
                pts.append(target)
            support.append(pts)
        for _ in range(3):
            # Smooth in both directions without shrinking the aperture.
            support=[[(p*4+support[i-1][j]+support[(i+1)%n][j]+row[j-1]+row[j+1])/8.
                      if 0<j<24 else p if j==0 else (p*2+support[i-1][j]+support[(i+1)%n][j])*.25
                      for j,p in enumerate(row)] for i,row in enumerate(support)]
        def surface(t,a,d):
            if t<=.689:
                return c.torso(t,a,d)
            x=(a%tau)*n/tau
            i=int(floor(x))%n
            y=min(24.,24.*(t-.689)/.311)
            j=min(23,int(y))
            def sample(i):
                row=support[i]
                return row[j].lerp(row[j+1],y-j)
            p=sample(i).lerp(sample((i+1)%n),x-floor(x))
            normal=(radial(a)+Z*smooth(t,.74,.971)*(.49+1.47*sin(a)**2)).normalized()
            return p+normal*((d-1.26)*s)
        def weights(p):
            h=(p.z-g.org.z)/g.span
            k=smooth(h,.79,.951)
            if k<.001:
                return c.binding(p)
            side=smooth(abs(p.x),6.91*s,17.42*s)
            w=mix({"spine_05":1.},{"clavicle_l" if p.x>0 else "clavicle_r":1.},side)
            w=mix(w,{"neck_01":1.},.44*smooth(h,.946,1.061)*(1.-side))
            return mix(c.binding(p),w,k)
        self.at,self.skin=surface,weights

    def collar(self):
        g,s=self.g,self.s
        def stand(t,a,d):
            high = (.5-.5*cos(a))
            p=self.at(.979,a,1.33)
            n=radial(a)
            p+=Z*s*((2.24+high*2.76+.14*sin(2.*a))*t)
            return p+n*s*(d+.083*sin(4.*a)-.173*t+.19*sin(t*pi))
        g.segment(stand,.01,1.,.42,"Knit",self.skin,thick=1.86,cols=80,rows=8)
        g.segment(stand,.722,1.03,.52,"Second",self.skin,thick=2.83,cols=80,rows=3)
        g.loft([[stand(t,i*tau/80,-2.25) for i in reversed(range(80))] for t in (.126,.82,1.)],self.skin,"Knit")
        for j in (-1.,1.):
            def fold(t,a,d):
                # Lay fabric over the small of the collar at the back,
                # extending a narrow point over each lapel.
                low=.881-.064*smooth(abs(a),1.178,.24)+.056*sin(a)**2
                p=self.at(low+(1.-low)*t,a,2.75)
                p=p.lerp(stand(.837,a,.91),smooth(t,.32,1.))
                return p+(radial(a)+.499*Z)*s*(d+.32*sin(t*pi))
            def bias(t,a,u,v):
                return t,a+j*((.531 if self.shop else .378)*(1.-v))*smooth(abs(a),1.782,0.)
            lo,hi=sorted((j*.169,j*(pi-.009)))
            g.segment(fold,0.,.986,.61,"Second" if self.shop else "Drill",self.skin,
                      thick=1.35,cols=40,rows=10,u0=lo,u1=hi,bias=bias)
            g.segment(fold,.048,.092,.736,"Shell" if self.shop else "Accent",self.skin,
                      thick=.49,cols=40,rows=2,u0=lo,u1=hi,
                      bias=lambda t,a,u,v:bias(t,a,u,t))
            lo,hi=sorted((j*1.181,j*1.926))
            self.strip(.874,.976,lo,hi,1.91,"Second",cols=12,rows=10)
            self.strip(.879,.969,lo+.047,hi-.047,2.161,"Drill",cols=12,rows=10)
            if not self.shop:
                for k in range(1 if self.archive else 2):
                    a=.893+k*.019
                    self.strip(a,a+.009,lo+.055,hi-.055,2.378,"Accent",cols=12,rows=1)
            c=self.at(.94,1.533*j,2.376)
            g.drum(c,Z,.52*s,.728*s,.728*s,"Shell",self.skin(c),n=18)

    def finish(self):
        # Cut the stripe and sleeve pocket over the fitted mesh. Limit
        # missed rays at the armpit to keep the patch on the arm.
        g,s = self.g,self.s
        for sign,side in ((1,"l"),(-1,"r")):
            hum = g.j["upperarm_"+side]
            elbow = g.j["lowerarm_"+side]
            hand = g.j["hand_"+side]
            axis = (elbow-hum).normalized()
            n = (X*sign-axis*axis.x*sign).normalized()
            right = axis.cross(n)
            def cloth(t,a,d):
                center = hum.lerp(elbow,t)
                direction = n*cos(a)+right*sin(a)
                distance = self.c.knit.bvh.ray_cast(center,direction,12.7*s)[3]
                r = min(9.59*s,max(4.69*s,distance or 6.35*s))
                return center+direction*(r+d*s)
            def patch(t,h,a,b,d,m,cols=13,rows=3):
                g.segment(cloth,t,h,d,m,self.c.knit.skin,thick=min(.66,d+.14),
                          cols=cols,rows=rows,u0=a,u1=b)
            if self.shop:
                patch(.242,.417,-1.27,1.27,.42,"Second",24,5)
                patch(.349,.396,-1.26,1.26,.582,"Accent",24,2)
                patch(.474,.757,-.602,.602,.63,"Second",12,7)
                patch(.494,.739,-.509,.509,.83,"Drill",12,7)
                patch(.505,.56,-.54,.54,.96,"Web")
                patch(.539,.553,-.476,.476,1.08,"Shell")
                for j in range(4):
                    a=-.31+j*.202
                    patch(.611,.692,a,a+.079,.952,"Label" if j!=1 else "Second",2,2)
            else:
                patch(.31,.547,-.392,.392,.32,"Second",10,7)
                patch(.32,.535,-.352,.352,.48,"Drill",10,7)
                for j in range(1 if self.archive else 3):
                    t=.362+j*.045
                    patch(t,t+.017,-.269,.269,.583,"Accent" if j!=1 else "Shell",8,1)
            axis = (hand-elbow).normalized()
            w = self.c.knit.skin(hand-axis*5.23*s)
            tangent = axis.cross(FRONT).normalized()
            for j in range(2 if not self.shop else 1):
                p=hand-axis*(5.08+1.17*j)*s
                g.drum(p,axis,(1.66 if self.shop else .65)*s,5.18*s,5.07*s,
                       "Second" if self.shop else "Shell",w,tangent,30)


    def check_shoulders(self):
        """The bottom of the MetaHuman head includes shoulders. Check the
        bind pose against the actual surface of each fitted jacket before
        export. The throat and jaw above the collar are intentionally open.
        This catches even a one-triangle flash at the clavicle."""
        from mathutils.bvhtree import BVHTree
        from math import hypot
        g,face = self.g,self.c.face
        cloth = BVHTree.FromPolygons(g.p,g.f)
        samples = 0
        for point,normal in zip(face.points,face.normals):
            v = (point-g.neck)/self.s
            radius = hypot(v.x,v.y)
            if v.z>=2.14 or radius<=(7.12 if v.z<.18 else 8.24):
                continue
            samples += 1
            if cloth.ray_cast(point,normal,10.*self.s)[0] is None:
                raise ValueError(f"{g.role} exposed lower face mesh at {v}")
        if not samples:
            raise ValueError(f"{g.role} missing the shoulder at the neck seam")
        g.shoulder_samples = samples

