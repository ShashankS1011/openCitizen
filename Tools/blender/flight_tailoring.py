"""Pressure garment for the player, fitted in the pilot's centimetre bind pose.

Bend the base shell before transferring any webbing or fastening details.
All parts share the same skin and material as the original flight garment.
"""
from math import atan2, cos, exp, pi, sin, sqrt, tau
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
FRONT = -Y


def sat(x):
    return min(1.,max(0.,x))


def smooth(t,a,b):
    x = sat((t-a)/(b-a))
    return x*x*(3.-2.*x)


def lobes(x):
    # Soft shoulder on the tension side and a sharper crease in shadow.
    return exp(-x*x) - .61*exp(-1.85*(x+.96)**2) - .28*exp(-.72*(x-1.18)**2)


def refine(points, faces, weights, where):
    """Bisect only long edges in the bend zones, sharing new vertices.
    Split adjacent triangles together even at the boundary of a fold.
    """
    pts, skin = list(points), list(weights)
    active = [where(v) for v in points]
    edges = {}
    tris = []

    def edge(a,b):
        if not (active[a] or active[b]) or (pts[a]-pts[b]).length_squared < .86**2:
            return None
        key = (min(a,b), max(a,b))
        if key not in edges:
            edges[key] = len(pts)
            pts.append((pts[a]+pts[b])*.5)
            both = skin[a].keys() | skin[b].keys()
            skin.append({k:.5*(skin[a].get(k,0.)+skin[b].get(k,0.)) for k in sorted(both)})
        return edges[key]

    for a,b,c in faces:
        i,j,k = edge(a,b),edge(b,c),edge(c,a)
        count = sum(t is not None for t in (i,j,k))
        if count == 0:
            tris.append((a,b,c))
        elif count == 3:
            tris.extend(((a,i,k),(i,b,j),(j,c,k),(i,j,k)))
        else:
            # Rotate to the first bisected edge preceded by an intact edge.
            while i is None or k is not None:
                a,b,c,i,j,k = b,c,a,j,k,i
            tris.append((a,i,c))
            if count == 1:
                tris.append((i,b,c))
            else:
                tris.extend(((i,b,j),(i,j,c)))
    return pts,tris,skin


def ease(w, area, fitted, faces, weights):
    """A short fold fans out from a compression point at the inside bend.
    Centrelines cross the pattern on the bias. Fabric on the outside of
    each joint is pulled taut and retains the original silhouette.
    """
    arm = area == "chest"
    s = w.s
    def near(v):
        return (abs(v.x) > 18*s and v.z < 128*s) if arm else 28*s < v.z < 86*s
    pts,triangles,skin = refine(fitted,faces,weights,near)
    for sign, side in ((1,"l"),(-1,"r")):
        start,hinge,end = [w.j[j+"_"+side] for j in (("upperarm","lowerarm","hand") if arm else ("thigh","calf","foot"))]
        high,low = (hinge-start).normalized(), (end-hinge).normalized()
        # The two projection intervals coincide at the inside joint.
        forward = (high+low).normalized()
        face = (FRONT - forward*FRONT.dot(forward)).normalized()
        outside = face.cross(forward)*sign
        for index,vertex in enumerate(pts):
            if vertex.x*sign < (17.8*s if arm else 0.) or not near(vertex):
                continue
            delta = vertex-hinge
            t = delta.dot(forward)/s
            axis = high.lerp(low, smooth(t,-4.,4.)).normalized()
            radial = delta-axis*delta.dot(axis)
            if radial.length < 1.*s or radial.length > (8.7 if arm else 12.5)*s: continue
            n = radial.normalized()
            x,y = n.dot(outside),n.dot(face)
            a = atan2(x,y)
            d = 0.
            if arm:
                bias = sign*.39 + 1.17*x + .53*cos(2*a+.35)
                for j,(u,width,amplitude) in enumerate((
                        (-9.5,1.72,.29),(-6.6,.97,.41),(-3.4,1.04,.46),(-.3,.97,.51),
                        (2.4,1.15,.32),(6.7,1.42,.27),(11.6,1.08,.24),(15.1,1.12,.24))):
                    k = .51+.24*cos(a+sign*.28*j)+.21*sin(2*a+.5*j)
                    d += amplitude*lobes((t-u-bias-.88*sin(1.62*j+sign*.5+x*1.64))/width)*k
                d *= smooth(vertex.x*sign/s,18.,23.)*smooth(t,-12.,-9.)*smooth(t,18.,15.)
            else:
                spread = .23 + .77*smooth(y,.89,-.64)
                phase = 1.41*x+sign*.39
                for j,(u,width,amplitude) in enumerate((
                        (-30.,2.41,.37),(-25.,1.25,.43),(-21.,1.83,.34),(-15.,1.74,.37),
                        (-10.,1.28,.36),(-6.,1.48,.59),(-1.6,1.24,.61),
                        (2.1,1.4,.58),(6.,1.61,.48),(9.6,1.86,.36),(14.,1.62,.32))):
                    k = spread if u>-14. else .29+.63*smooth(y,-.93,.98)
                    bias = phase + x*cos(j*2.4)*2.52 + sin(2.*a+j*.8)*.84
                    d += amplitude*lobes((t-u-bias)/width)*k
                d *= smooth(vertex.x*sign/s,1.,5.)*smooth(t,-36.,-31.)*smooth(t,21.,15.)
            pts[index] = vertex + n*(s*d)
    return pts,triangles,skin


def kneecap(w, center, front, across, bone, sign):
    """Flexure boot below a floating, double-curved hard cap."""
    s = w.s
    outline = [(-.74,.97),(-.92,.89),(-.995,.67),(-.98,.17),(-.86,-.52),(-.54,-.95),
               (-.38,-1.),(.38,-1.),(.54,-.95),(.86,-.52),(.98,.17),(.995,.67),(.92,.89),(.74,.97)]
    def cup(u,v,depth):
        return center + (across*(u*6.28)+Z*(.86+v*6.24)+front*(depth-u*u*1.03-v*v*.77))*s
    def stamped(border, shell, size):
        rings = [[cup(u*r,v*r,d) for u,v in outline] for r,d in (
            (size*.96,border-1.35),(size,border-.94),(size,border-.18),(size*.98,border-.08),
            (size*.94,border),(size*.65,border+.04),(size*.34,border+.05),(.09,border+.05))]
        w.loft(rings,bone,shell,caps=True)
    stamped(3.49,"Seal",1.)
    stamped(3.85,"Second",.93)
    # Leave a stretch bellows exposed below the floating shield.
    for k in range(3):
        a = -.97-.094*k
        w.duct([cup(i*.055, a+.27*(i/10.)**2,3.14) for i in range(-10,11)],
               .18*s,"Web" if k else "Piping",bone,6)
    w.duct([cup(.88*u,.88*v,3.93) for u,v in outline+[outline[0]]],.095*s,"Insert",bone,6)
    def stripe(a,b,height,width,material):
        line = [[cup(a+(b-a)*i/12,height+dy,4.02) for i in range(13)] for dy in (-width*.5,width*.5)]
        w.loft(line,bone,material,closed=False)
    stripe(-.68,.68,.60,.071,"Shell")
    stripe(-.68,.68,.45,.165,"Accent" if sign<0 else "Insert")
    stripe(.25,.62,.45,.044,"Label")
    for k in (-1,1):
        for h in (-.34,.21):
            pt = cup(k*.76,h,3.91)
            n = (front+across*.18*k).normalized()
            w.drum(pt,n,.24*s,.42*s,.42*s,"Seal",bone,tangent=across,n=10)
            w.drum(pt+n*.13*s,n,.15*s,.245*s,.245*s,"Metal",bone,tangent=across,n=6)
    for i in range(4):
        a = -.05-.132*i
        w.duct([cup(j*.042,a+.068*(j*.1)**2,3.95) for j in range(i-11,12-i)],.116*s,"Knit",bone,6)


def pattern(w,side,area,upper,lower,limit):
    """Cylinder fitted to an inside-out cast. Angle zero is the front.
    A ring's tangent cross its longitudinal axis faces outward.
    """
    root,tip = [w.j[j+"_"+side] for j in (upper,lower)]
    axis = (tip-root).normalized()
    front = (FRONT-axis*axis.dot(FRONT)).normalized()
    transverse = axis.cross(front)
    fabric = w.fabric[area]
    def at(t,a,extra):
        c = root.lerp(tip,t)
        n = front*cos(a)+transverse*sin(a)
        r = fabric.bvh.ray_cast(c,n,limit*w.s)[3]
        if not r:
            p = fabric.bvh.find_nearest(c+n*(limit*.63*w.s))[0]
            r = max(1.,min((p-c).dot(n),limit*w.s))
        return c+n*(r+extra*w.s)
    return at,axis,fabric.skin


def seam(w,ring,t0,t1,theta,skin,n=25):
    """Two thin rolled edges over reinforced tape. Keep the thread dye
    darker at garment scale to avoid aliasing under the camera."""
    s = w.s
    for bias,width,extra,surface in ((0.,.148,.08,"Knit"),(-.043,.061,.16,"Piping")):
        path = [ring(t0+(t1-t0)*i/n,theta(i/n)+bias,extra) for i in range(n+1)]
        w.duct(path,width*s,surface,skin,5)


def sleeves(w, side, sign):
    s = w.s
    fore,axis,skin = pattern(w,side,"chest","lowerarm","hand",9.)
    upper,_,_ = pattern(w,side,"chest","upperarm","lowerarm",10.)
    # Low profile abrasion shield down the outside edge of the forearm.
    # The channel stops well short of the wrist display and the elbow.
    angle = -sign*1.89
    def dart(t,a,u,v):
        return t+.035*cos((u-.5)*pi)*cos(v*pi), a+.13*sign*sin(v*pi)
    w.segment(fore,.135,.728,.33,"Web",skin,.5,angle-.88,angle+.88,13,13,dart)
    w.segment(fore,.201,.684,.49,"Second",skin,.35,angle-.79,angle+.79,11,11,dart)
    for width in (-.75,.75):
        seam(w,fore,.135,.699,lambda t: angle+width+.13*sign*sin(t*pi),skin,19)
    seam(w,fore,.123,.784,lambda t: sign*(.68-.24*t),skin,21)
    seam(w,upper,.60,.928,lambda t: sign*(.52+.14*t),skin,14)
    # The front of the forearm stays soft. Bellows on the elbow side
    # articulate on the fitted skin instead of being rigid to the bone.
    for i in range(4):
        t = .19+.051*i
        w.segment(fore,t,t+.035,.62,"Insert" if i==0 else "Knit",skin,.38,angle-.63,angle+.56,7,1,
                  lambda t,a,u,v:(t-.03*cos(u*pi),a))
    for i in range(2):
        t = .57+.045*i
        w.segment(fore,t,t+.025,.69,"Piping" if i else "Accent",skin,.26,angle-.55,angle+.54,7,1,
                  lambda t,a,u,v:(t-.03*sin(u*pi),a))
    for i in range(3):
        t = .73+i*.035
        w.segment(fore,t,t+.021,.25,"Knit",skin,.42,cols=19,rows=1)
    # Stitch the inside seam of the upper arm and add a visible elbow patch.
    w.segment(upper,.725,.945,.35,"Second",skin,.53,pi-1.24,pi+1.24,15,8,
              lambda t,a,u,v:(t+.04*cos(a)*sin(pi*u),a+sign*.19))
    # Readable rounded fasteners and a graphite stripe break up the
    # otherwise continuous side of the shoulder cup.
    bone = "upperarm_"+side
    root,tip = w.j[bone],w.j["lowerarm_"+side]
    direction = (tip-root).normalized()
    out = (X*sign - direction*(X*sign).dot(direction)).normalized()
    tangent = direction.cross(out)
    def cap(t,a,extra):
        o = root.lerp(tip,t)
        n = out*cos(a)+tangent*sin(a)
        r0 = (8.68 - 1.78*t)*s
        measured = w.fabric["chest"].bvh.ray_cast(o,n,r0*1.52)[3] or r0
        return o+n*(max(.73*r0,min(1.31*r0,measured))+s*extra)
    # Same bias as the underlying hard shell.
    def scallop(t,a,u,v):
        share = sat((t-.022)/.42)
        return t-.098*cos(a)*(1.-share)+.025*abs(sin(a))*share,a
    for idx,surf in enumerate(("Insert","Second" if sign<0 else "Accent")):
        left = .353+.045*idx
        w.segment(cap,left,left+.029,2.04,surf,bone,.24,-1.36,1.36,21,1,scallop)
    for bias in (-1.,1.):
        for t in (.095,.296):
            a = 1.197*bias
            loc = cap(*scallop(t,a,0.,0.),1.973)
            n = out*cos(a)+tangent*sin(a)
            for length,r,extra,mat,num in ((.22,.49,0.,"Insert",12),(.21,.295,.097,"Metal",6)):
                w.drum(loc+n*s*extra,n,length*s,r*s,r*s,mat,bone,tangent=direction,n=num)
        w.segment(cap,.115,.234,2.02,"Web",bone,.23,.984*bias-.04,.984*bias+.04,2,4,scallop)
    gloves(w,side,out)


def gloves(w, side, out):
    # The phalanges are not centred in the volume of each finger. Cast
    # from the bone to the dorsal side of the actual assembled character.
    s = w.s
    hand = "hand_"+side
    wrist = w.j[hand]
    tips = [w.j[f+"_01_"+side] for f in ("index","middle","ring","pinky")]
    back = (tips[0]-wrist).cross(tips[-1]-wrist).normalized()
    if back.dot(out)<0: back = -back
    def anchor(pt,normal,limit,rest):
        pos,_,_,depth = w.palm.ray_cast(pt,normal,limit*s)
        return (pos if depth else pt+normal*rest*s)+normal*.245*s
    for finger in ("index","middle","ring","pinky"):
        for phalanx in (1,2):
            bone = f"{finger}_0{phalanx}_{side}"
            base = w.j[bone]
            tip = w.j[f"{finger}_0{phalanx+1}_{side}"]
            axis = (tip-base).normalized()
            normal = (back-axis*axis.dot(back)).normalized()
            width = (1.18 if finger == "pinky" else 1.44) * s * (1. if phalanx==1 else .84)
            right = normal.cross(axis).normalized()
            root = base.lerp(tip,.31 if phalanx==1 else .45)
            c = anchor(root,normal,2.1,1.)
            length = min(1.65*s,(tip-base).length*.66)
            w.plate(c,width,length,.39*s,"Knit",bone,normal,right,.36*s,2)
            if phalanx==1:
                w.plate(c+normal*.187*s,width*.87,length*.85,.223*s,"Second",bone,normal,right,.28*s)
                w.duct([c+normal*.313*s+right*width*q for q in (-.33,.33)],.058*s,"Insert",bone,5)
            p = anchor(root,-normal,1.89,.76)
            w.plate(p,width*.84,length*.94,.23*s,"Seal",bone,-normal,right,.25*s,2)
    # The thumb lies along the rifle and is the part of this hand its wearer sees most.
    bones = [f"thumb_0{k}_{side}" for k in (1,2,3)]
    joints = [w.j[b] for b in bones]
    joints.append(joints[2]+(joints[2]-joints[1])*.86)
    # Its back faces away from the fingers and up from the palm.
    away = (joints[1]-tips[0]).normalized()
    for k,(bone,base,tip) in enumerate(zip(bones,joints,joints[1:])):
        axis = (tip-base).normalized()
        normal = back*.72+away*.70
        normal = (normal-axis*axis.dot(normal)).normalized()
        right = normal.cross(axis).normalized()
        reach = (tip-base).length
        width = (2.35,1.72,1.50)[k]*s
        for q,part in (((.52,.62),) if k==0 else ((.50,.60),)):
            c = anchor(base.lerp(tip,q),normal,2.9,1.2)
            w.plate(c,width,reach*part,.40*s,"Knit",bone,normal,right,.42*s,2)
            w.plate(c+normal*.19*s,width*.84,reach*part*.84,.24*s,"Second" if k<2 else "Seal",bone,normal,right,.34*s,2)
            for i in range(3 if k<2 else 4):
                t = (i-(1. if k<2 else 1.5))*reach*part*.21
                w.plate(c+normal*.31*s+axis*t,width*.58,.16*s,.11*s,"Insert" if k<2 else "Web",bone,normal,right,.05*s,1)
        # Stitched seam down both sides.
        for q in (-1.,1.):
            line = []
            for i in range(6):
                pt = base.lerp(tip,.10+.16*i)
                n = (right*q*.94+normal*.34).normalized()
                line.append(anchor(pt,n,2.9,1.1)-n*.12*s)
            w.duct(line,.062*s,"Web",bone,5)
    # Tapered, fitted metacarpal reinforcement. Leave the whole palm
    # and thumb joint flexible. A low dovetail marks the centre seam.
    row = tips if (tips[0]-wrist).cross(tips[-1]-wrist).dot(back)<0. else tips[::-1]
    def dorsal(t,q,extra):
        loc = wrist.lerp(row[0].lerp(row[-1],.5+q*.49/max(.56,t)),t)
        start = anchor(loc,back,3.16,1.42)
        return start + back*extra*s
    w.segment(dorsal,.22,.859,.229,"Web",hand,.47,-.87,.87,10,8)
    w.segment(dorsal,.30,.783,.331,"Insert",hand,.21,-.74,.74,10,6)
    for k in range(3):
        t = .41+.103*k
        w.segment(dorsal,t,t+.05,.432,"Piping" if k==0 else "Second",hand,.22,-.55,.55,8,1,
                  lambda t,q,u,v:(t+.058*abs(q),q))
    # The near cuff is seen in almost every first-person interaction.
    axis = (wrist-w.j["lowerarm_"+side]).normalized()
    right = axis.cross(FRONT).normalized()
    tall = axis.cross(right)
    skin = w.fabric["chest"].skin(wrist-axis*4.*s)
    for i in range(16):
        a = i*tau/16.
        n = (right*cos(a)+tall*sin(a)).normalized()
        c = wrist+(-axis*.97+right*cos(a)*5.25+tall*sin(a)*4.78)*s
        w.plate(c,.73*s,.69*s,.24*s,"Metal" if i%4==0 else "Insert",skin,n,axis,.13*s,1)


def legs(w, side, sign):
    thigh,_,skin = pattern(w,side,"legs","thigh","calf",13.4)
    shin,_,_ = pattern(w,side,"legs","calf","foot",11.5)
    # Long arcing topstitched darts, tapered to clear the underside of
    # the leg when the knee is bent. Offset from the thigh pockets.
    seam(w,thigh,.065,.82,lambda t:sign*(.35+.38*sin(t*pi-.42)),skin,38)
    seam(w,thigh,.15,.835,lambda t:-sign*(1.89+.24*cos(t*pi)),skin,31)
    seam(w,shin,.124,.58,lambda t:-sign*(.58+.21*cos(t*pi)),skin)
    def diamond(t,a,u,v): return t-.081*(1.-v)*cos((u-.5)*pi),a
    w.segment(thigh,.681,.809,.31,"Web",skin,.49,-.775,.775,13,5,diamond)
    for i in range(4):
        t = .68+i*.029
        w.segment(thigh,t,t+.022,.53,"Knit",skin,.39,-.713,.713,13,1,
                  lambda t,a,u,v:(t-.081*(1.-(t-.681)/.128)*cos((u-.5)*pi),a))
    w.segment(thigh,.679,.746,.36,"Knit",skin,.42,.686,5.6,32,2)
    w.segment(thigh,.697,.72,.41,"Web",skin,.26,.69,5.595,32,1)
    # Sculpted shin yoke, woven bands at the boot shaft.
    w.segment(shin,.224,.533,.39,"Second",skin,.47,-.628,.628,10,7,
              lambda t,a,u,v:(t+.034*sin(u*pi),a-.08*sign))
    for i in range(3):
        a = (i-1)*.255-.08*sign
        w.segment(shin,.278,.495,.53,"Insert",skin,.37,a-.047,a+.047,2,7)
    for i in range(2):
        t = .472+i*.035
        w.segment(shin,t,t+.018,.58,"Piping" if i else "Web",skin,.43,-1.93,1.93,24,1)


def finish(w):
    w.palm = BVHTree.FromPolygons(w.body.points,w.body.faces)
    for sign,side in ((1.,"l"),(-1.,"r")):
        sleeves(w,side,sign)
        legs(w,side,sign)


def gaiter(w, shin, bone, side):
    s = w.s
    # The trousers pass through this boot, with an elastic seal bridging
    # the annular gap left by the rigid fastening band.
    w.loft([[shin(t,tau*i/36,extra) for i in range(36)]
            for t,extra in ((.433,1.23),(.45,1.31),(.459,1.11),(.466,.73),(.467,.29),(.459,-.24),(.436,-.65))],
           bone,"Knit")
    w.duct([shin(.454,tau*i/36,1.22) for i in range(37)],.081*s,"Web",bone,5,capped=False)
    ankle = w.j["foot_"+side]
    to = w.j["ball_"+side]-ankle
    front = V((to.x,to.y,0.)).normalized()
    right = Z.cross(front)
    cloth = w.fabric["boots"]
    def cap(t,a,extra):
        c = ankle + (right*a*3.63+front*t)*s
        high = cloth.bvh.ray_cast(c+Z*6.*s,-Z,14.*s)[0]
        return (high if high else c-Z*3.12*s)+Z*extra*s
    # Rows progress towards the ankle, so tangent x along is +Z.
    w.segment(cap,18.67,13.14,.32,"Seal",cloth.skin,.57,-1.,1.,15,8,
              lambda t,a,u,v:(t-1.01*a*a,a))
    w.segment(cap,18.24,13.7,.401,"Second",cloth.skin,.23,-.931,.931,15,8,
              lambda t,a,u,v:(t-1.01*a*a,a))
    # Rolled binding and two wear patches across the instep.
    w.duct([cap(18.39-(i/10.)**2,i/10.,.394) for i in range(-9,10)],.078*s,
           "Knit",cloth.skin,5)
    for out in (-1.,1.):
        line = [cap(13.16+i*.437,out*(.899-.047*i/10.),.433) for i in range(10)]
        w.duct(line,.061*s,"Piping",cloth.skin,5)
        for i in range(3):
            t = 15.04+i*.6
            w.duct([cap(t-val*.3,(.34+.36*val)*out,.463) for val in (0.,.33,.67,1.)],
                   .112*s,"Insert",cloth.skin,5)
    for t in (14.25,14.8):
        line = [cap(t-(i/10.)**2,i/10.,.48) for i in range(-9,10)]
        w.duct(line,.105*s,"Insert",cloth.skin,6)


    # The gaiter closes over its laces. A short rib connects the lower
    # clasp to the inboard loop and the notch in the toe box.
    for i in range(5):
        t=.135+i*.041
        w.segment(shin,t,t+.024,1.935,"Knit",bone,.537,-.296,.296,7,2,
                  lambda t,a,u,v: (t+.01*sin(u*pi),a))
        w.segment(shin,t+.012,t+.023,2.021,"Insert",bone,.292,-.246,.246,7,1,
                  lambda t,a,u,v: (t+.01*sin(u*pi),a))
    for angle in (-.59,.59):
        w.duct([shin(.103+i*.021,angle,1.742) for i in range(13)],.066*s,"Web",bone,5)
    w.segment(shin,.329,.353,1.878,"Web",bone,.38,-.296,.296,6,1)
    w.segment(shin,.334,.348,1.946,"Accent",bone,.25,-.192,.192,5,1)
    # The heel tongue overlaps the soft lower band.
    w.segment(shin,-.042,.162,1.09,"Leather",bone,2.29,pi-.43,pi+.43,9,5)
    w.segment(shin,-.011,.106,1.295,"Web",bone,.47,pi-.283,pi+.283,7,4)


def clasp(w,p,out,bone,sign):
    s = w.s
    right = Z.cross(out).normalized()
    w.plate(p+out*.697*s,4.16*s,1.33*s,.30*s,"Seal",bone,out,right,.39)
    w.plate(p+out*.858*s-right*.364*s*sign,2.74*s,.882*s,.272*s,"Insert",bone,out,right,.17)
    for i in range(3):
        q=p+out*1.016*s-s*right*(.07+.48*i)*sign
        w.plate(q,.164*s,.685*s,.118*s,"Piping",bone,out,right,.068,1)
    w.drum(p+out*.867*s+right*1.48*s*sign,out,.2*s,.313*s,.313*s,"Accent",bone,right,8)


def fatigue_map(w,v):
    """In bind space the high-wear zones stay with the limb in every pose.
    X is ankle dust and Y is the exposure of service points and joints.
    Absolute distance from .5 preserves the Y signal across FBX inversion.
    """
    side = "l" if v.x>0. else "r"
    z = v.z / w.s
    grime = (.78 + .08*sin(v.x*.47) + .09*sin(v.y*.86+z*.37) + .05*sin(z*3.9))
    ground = smooth(z,34.,3.) * grime
    rub = max(smooth((w.j[name+"_"+side]-v).length/w.s,high,low)
              for name,high,low in (("hand",13.,5.),("lowerarm",12.,4.),("calf",17.,6.),("foot",20.,9.)))
    strap = smooth(abs(z-97.),10.,3.)*smooth(abs(v.x),15.,5.)
    return sat(ground),.5+.5*sat(max(strap,rub)*(.91+.13*cos(v.y*1.9+v.z*.56)))


def closure(w, contour, skin):
    """Sealed staggered chain and captive slider under the collar flap."""
    s = w.s
    for i in range(63):
        t = .28+i*.00837
        sign = (-1.)**i
        p = contour(t,.011*sign,2.113)
        w.plate(p,.59*s,.242*s,.155*s,"Insert" if sign>0. else "Metal",
                skin,FRONT,(X+Z*.14*sign).normalized(),.055,1)
    base = contour(.776,0.,2.408)
    w.plate(base,1.58*s,2.56*s,.91*s,"Insert",skin,bevel=.33)
    w.plate(base+FRONT*.54*s,1.16*s,1.89*s,.42*s,"Metal",skin,bevel=.21)
    w.drum(base+(FRONT*.91-Z*.21)*s, X,1.05*s,.32*s,.32*s,"Seal",skin,Z,10)
    axis = (.24*X+Z-.055*FRONT).normalized()
    right = axis.cross(FRONT).normalized()
    tag = base+(.96*FRONT-.21*Z-axis*2.32)*s
    for side in (-1,1):
        w.plate(tag+s*right*.55*side,.258*s,4.78*s,.37*s,"Metal",skin,FRONT,right,.127,1)
    w.plate(tag-axis*.71*s,1.38*s,3.41*s,.42*s,"Web",skin,FRONT,right,.29)
    w.plate(tag+(.228*FRONT-axis*1.577)*s,1.31*s,.88*s,.155*s,"Accent",skin,FRONT,right,.13)
    for i in range(4):
        w.plate(tag+(.237*FRONT-axis*(-.31+.33*i))*s,.98*s,.14*s,.13*s,"Knit",skin,FRONT,right,.047,1)


def yoke(w, cut, skin, collar):
    """A rolled seam above the chest, an embroidered flight badge and a
    mechanical closure at the collar. Keep the badge rigid on the trunk."""
    s = w.s
    for start,end,e,mat in ((.06,.116,.337,"Web"),(.558,.61,.637,"Knit")):
        w.segment(cut,start,end,e,mat,skin,.49,-.855,.855,35,2)
    w.duct([cut(.09,a*.023,.438) for a in range(-33,34)],.072*s,"Piping",skin,6)
    for sign in (-1.,1.):
        def at(u,offset): return cut(.129+u*.466,sign*(.59-.21*exp(-4.*u)+.063*u),offset)
        w.duct([at(i/24.,.57) for i in range(25)],.096*s,"Web",skin,6)
        for i in range(15):
            w.duct([at(i/15.,.683),at((i+.56)/15.,.683)],.038*s,"Piping",skin,4)
        # Woven ends of the straps, folded back around the brass eyelet.
        a = sign*.618
        p = cut(.215,a,1.29)
        n = V((sign*.46,-.803,.38)).normalized()
        u = Z.cross(n).normalized()
        w.drum(p,n,.37*s,.54*s,.54*s,"Seal",skin,u,12)
        w.drum(p+n*.195*s,n,.32*s,.403*s,.403*s,"Metal",skin,u,12)
        w.drum(p+n*.362*s,n,.08*s,.211*s,.211*s,"Insert",skin,u,8)
        # Visible top stitching runs just inside the webbing.
        for i in range(14):
            t=.142+i*.031
            path = [cut(k,sign*(.722+.56*k-.18),1.028) for k in (t,t+.018)]
            w.duct(path,.055*s,"Knit",skin,4)
    anchor = cut(.307,0.,.91)
    n = V((.0,-1.,.385)).normalized()
    u = Z.cross(n).normalized()
    v = n.cross(u)
    def pos(x,y,z): return anchor+(u*x+v*y+n*z)*s
    def bar(x,y,z,width,height,mat,slope=0.,depth=.114):
        w.plate(pos(x,y,z),width*s,height*s,depth*s,mat,collar,n,
                (u+v*slope).normalized(),.061,1)
    # An original pair of swept wings carrying the orbit of a small moon.
    w.plate(anchor,10.05*s,4.06*s,.79*s,"Knit",collar,n,u,.83)
    w.plate(pos(0.,0.,.405),9.58*s,3.63*s,.29*s,"Web",collar,n,u,.58)
    w.drum(pos(0.,0.,.58),n,.141*s,1.556*s,1.556*s,"Knit",collar,u,24)
    w.drum(pos(0.,0.,.692),n,.086*s,1.26*s,1.26*s,"Piping",collar,u,24)
    w.drum(pos(0.,0.,.743),n,.088*s,1.117*s,1.117*s,"Drill",collar,u,24)
    w.drum(pos(.13,.08,.793),n,.068*s,.724*s,.724*s,"Accent",collar,u,18)
    w.duct([pos(1.63*cos(a)+.113*sin(a),.631*cos(a)-.276*sin(a),.884-.14*sin(a))
            for a in (i*tau/32 for i in range(33))],.076*s,"Label",collar,6,capped=False)
    for sign in (-1.,1.):
        for row in range(3):
            width=2.86-row*.462
            bar(sign*(1.51+width*.5),.723-.56*row,.61,width,.32,"Label" if row==0 else "Piping",sign*.235)
        for i in range(8):
            bar(sign*(.164+.515*i),-1.56,.565,.25,.079,"Knit")
    w.drum(pos(-.84,1.01,.833),n,.132*s,.175*s,.175*s,"Label",collar,u,10)

