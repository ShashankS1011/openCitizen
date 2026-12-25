"""Waxed travelling coats, cut on the in-game body in bind centimetres.

Use the actual knit and collar surfaces so the closures follow sitting,
breathing and reaching. The baggage pass sits over the breast pocket. Its
cord is sewn down, with no free end to pass through an animated hand.
"""

from math import cos, exp, pi, sin

from citizen_tailoring import X, Y, Z, smooth


def unit(v):
    return v.normalized() if v.length_squared > 1.e-10 else -Y


def collar_parts(cut, collar, roll, neck, band):
    g, s = cut.g, cut.s
    # A quilted storm flap. Leave an opening at the front of the roll
    # under the chin. The stitch lines bed down between the baffles.
    for hand in (-1, 1):
        left, right = sorted((hand*.126, hand*(pi+.03)))
        def quilt(u, a, d):
            pitch = 3.*u + .064*sin(4.*a+5.*u)
            pad = (.44-.40*cos(2.*pi*pitch))*smooth(abs(a),.12,.46)
            return collar(.072+.83*u,a,d+.62*pad)
        g.segment(quilt,0.,1.,.71,"Drill",neck,thick=1.08,u0=left,u1=right,cols=46,rows=23)
        for j in range(3):
            t=(j+.99)/3.
            pts = []
            for k in range(46):
                a=left+(right-left)*(.012+.976*k/45.)
                u=t-.0213*sin(4.*a+5.*t)
                pts.append(quilt(u,a,.742))
            g.duct(pts,.067*s,"Web",neck,5)
        # A bound welt and flat-felled back fold, interrupted where the
        # placket starts. The stripe stops short of the collar opening.
        for row,cloth in ((.163,"Leather"),(.182,"Web")):
            g.duct([quilt(row,left+(right-left)*i/41.,.787) for i in range(42)],
                   .112*s,cloth,neck,6)
        # Piping turned under at the centre front. A single locking
        # stud and a small metal eyelet on the opposite return.
        for t in (.01,.975):
            pts=[quilt(t,left+(right-left)*i/54.,.755) for i in range(55)]
            g.duct(pts,(.106 if t<.25 else .122)*s,"Leather",neck,6)
        lip = sorted((hand*.108, hand*.372))
        g.segment(collar,.035,.883,1.05,"Leather",neck,thick=.96,u0=lip[0],u1=lip[1],cols=4,rows=13)
        v=collar(.32,hand*.245,1.17)
        n=unit(collar(.32,hand*.245,1.47)-v)
        g.drum(v,n,.48*s,.7*s,.7*s,"Metal",neck,n=18)
        g.drum(v+n*.251*s,n,.12*s,.402*s,.402*s,"Web" if hand>0 else "Insert",neck,n=14)
    # Corded stand collar, sewn to the moving neck.
    for t, r, cloth in ((.49,.73,"Web"),(.58,.715,"Second"),(.851,.701,"Leather")):
        line=[roll(t,.21+(2.*pi-.42)*i/92.,r) for i in range(93)]
        g.duct(line,.106*s if t>.7 else .082*s,cloth,band,6)


def travel_coat(cut):
    g, s = cut.g, cut.s
    body, weight = cut.torso, cut.binding

    def patch(u0,u1,t0,t1,d,cloth,thick=.63,n=14,m=9,bias=None,surface=body):
        g.segment(surface,t0,t1,d,cloth,weight,thick=thick,u0=u0,u1=u1,cols=n,rows=m,bias=bias)

    # Pleated gusset down the side of the jacket. Stitch the folded
    # edge on a curve so it relaxes around the armpit in a walking pose.
    for side in (-1,1):
        for j,cloth in enumerate(("Web","Drill","Web","Drill")):
            a,b=sorted((side*(1.061+.102*j),side*(1.181+.102*j)))
            def fold(t,angle,u,v):
                return t-.029*v,angle-.125*side*sin(v*3.)
            patch(a,b,.105,.758,1.51+(j%2)*.21,cloth,.73,5,23,fold)
        # Cord at waist fades into the back, terminating at the pocket.
        for row in range(2):
            g.duct([body(.082+.015*row+.014*sin(i*pi/26.),side*(.114+i*.046),
                         1.485+.137*sin(i*pi/13.)) for i in range(64)],
                   .089*s,"Web" if row else "Leather",weight,5)
    # A deep horizontal pleat in each breast pocket. Darts fan out
    # from the two bar tacks. One pocket is visibly fuller than the other.
    for side in (-1.,1.):
        lo, hi = sorted((side*.277,side*.939))
        lower=.365 if side==1. else .393
        upper=.638 if side==1. else .653
        def bellows(t,a,d):
            u=(a-lo)/(hi-lo)
            v=(t-lower)/(upper-lower)
            puff=sin(pi*max(0.,min(1.,u)))**.56 * sin(pi*max(0.,min(1.,v)))**.55
            crease=exp(-((u-.54+.06*v)*12.)**2)
            dart=sin(v*14.+u*6.)*(.23+.22*(side>0))
            drape=(.66+.31*(side<0)-.57*crease+dart)*puff
            return body(t+.033*(abs(a)-.5)-.007*puff,a,d+drape)
        patch(lo,hi,lower,upper,1.78,"Second",.92,19,14,surface=bellows)
        for q in (.037,.963):
            a=lo+(hi-lo)*q
            g.duct([bellows(lower+.01+(upper-lower-.022)*i/17.,a,1.827)
                    for i in range(18)],.059*s,"Web",weight,4)
        # Bound vertical fold and elastic keeper just under the flap.
        for k in range(2):
            a=lo+(hi-lo)*(.46+k*.146)
            line=[bellows(lower+.007+(upper-lower-.024)*i/15.,a,1.833) for i in range(16)]
            g.duct(line,.063*s,"Drill",weight,4)
        # Cover flap dips over the press stud.
        def flap(t,a,d):
            center=1.-abs(2.*(a-lo)/(hi-lo)-1.)
            return body(t+.033*(abs(a)-.5)-.019*center,a,d+.294*center)
        patch(lo-.022,hi+.022,upper-.068,upper+.031,2.438,"Drill",1.21,14,4,surface=flap)
        line=[flap(upper-.055,lo+(hi-lo)*j/24.,2.506) for j in range(25)]
        g.duct(line,.069*s,"Piping",weight,5)
        a=side*.605
        p=flap(upper-.027,a,2.526)
        normal=unit(flap(upper-.027,a,2.77)-p)
        g.drum(p,normal,.284*s,.627*s,.627*s,"Leather",weight,n=15)
        g.drum(p+normal*.147*s,normal,.172*s,.475*s,.475*s,"Metal",weight,n=15)
        # Bias-bound openings of the hand pockets are visible in the lap.
        def slash(t,a,u,v):
            return t,side*(.753+.438*v)+a
        patch(-.062,.062,.111,.344,1.69,"Drill",.93,4,13,slash)
        patch(-.019,.019,.124,.331,1.811,"Knit",.36,2,11,slash)
        for t,v in ((.122,.035),(.337,.969)):
            p=body(t,side*(.753+.438*v),1.797)
            n=unit(body(t,side*(.753+.438*v),1.897)-p)
            g.drum(p,n,.21*s,.31*s,.31*s,"Insert",weight,n=10)

    # Faded enamel baggage pass. A brass rim, two service bars, laid
    # thread, punched corner and the raised motif of a setting sun.
    p=body(.495,.609,3.076)
    tangent=unit(body(.495,.637,3.076)-body(.495,.581,3.076))
    normal=unit(tangent.cross(body(.505,.609,3.076)-body(.485,.609,3.076)))
    tangent=unit(tangent-.11*Z)
    up=unit(normal.cross(tangent))
    def anchor(x,y,z):
        return p+s*(tangent*x+up*y+normal*z)
    def mark(x,y,z,w,h,depth,cloth,bevel=.17):
        g.plate(anchor(x,y,z),w*s,h*s,depth*s,cloth,weight,normal,tangent,bevel*s)
    mark(0.,0.,0.,6.82,3.91,.52,"Leather",.38)
    mark(0.,0.,.24,6.35,3.46,.18,"Shell",.32)
    mark(0.,0.,.361,6.,3.15,.113,"Panel",.214)
    g.drum(anchor(-1.655,.17,.43),normal,.081*s,.851*s,.851*s,"Accent",weight,n=23)
    mark(-1.65,-.434,.477,2.134,.273,.064,"Panel",.03)
    mark(-1.65,-.713,.487,2.176,.122,.069,"Label",.014)
    for j,x in enumerate((-.063,.282,.593,.966,1.267,1.626,2.017,2.369)):
        mark(x,.305,.453,.169 if j%2 else .102,.641+.086*(j%3),.075,"Label",.021)
    mark(1.203,-.464,.466,2.462,.14,.084,"Accent",.025)
    # A small clip and cord follow the left breast seam.
    pts=[anchor(-2.52,1.47,.27),anchor(-2.63,1.923,.27),anchor(-2.62,2.434,.23),
         body(.581,.448,3.206),body(.619,.43,2.771),body(.668,.438,2.029)]
    g.duct(pts,.107*s,"Web",weight,6)
    mark(-2.52,1.547,.451,.631,.58,.24,"Metal",.112)

    # Wear patch following the lumbar crease with a folded centre tab.
    for hand in (-1.,1.):
        a,b=sorted((hand*1.464,hand*2.381))
        def front(t,angle,u,v):
            return t-.056*(1.-v)*cos(2.*angle),angle
        patch(a,b,.087,.313,1.86,"Drill",1.1,26,18,front)     # (clear of the folds beneath)
        for j in range(2):
            t=.103+.032*j
            patch(a,b,t,t+.014,2.02,"Web",.31,26,1,front)

