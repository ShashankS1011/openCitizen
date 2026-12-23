"""Moving pilot chair, swivel bearing and fixed two-axis runners.
The Y-up glTF has starboard +Z. Modelling coordinates below are Z-up,
port +Y. The moving assembly's origin is the spindle on the cabin floor.
"""
from __future__ import annotations

import math

import numpy as np

if __package__:
    from . import wyvern_panelwork as pw
    from .wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
else:
    import wyvern_panelwork as pw
    from wyvern_refit_mesh import Glb, Mesh, disc, norm, ring

X, Y, Z = np.eye(3)
CENTRE = 6.72
TRAVEL = .533
ACROSS = .424
YAW = -169.
BACK_TRAVEL = .145


def _upper_assembly(p, indices):
    """Reindex the welded pieces without editing any source triangles.

    The two seat backs originally sat 15 cm behind the animated suit.
    Slide the entire rigid assembly on its support, including the bottle,
    retention straps, piping and head restraint. A geometric crop would
    shear the central cushion and the arms where they meet the seat pan.
    Positions are still glTF Y-up here.
    """
    verts, inverse = np.unique(p.round(5), axis=0, return_inverse=True)
    faces = inverse[indices.reshape(-1, 3)]
    groups = np.arange(len(verts))
    while True:
        previous = groups.copy()
        roots = groups[faces]
        common = roots.min(axis=1)
        for j in range(3):
            np.minimum.at(groups, roots[:, j], common)
        groups = groups[groups]
        if np.array_equal(previous, groups):
            break
    parts = groups[inverse]
    low = np.full((len(groups), 3), np.inf)
    high = np.full_like(low, -np.inf)
    np.minimum.at(low, parts, p)
    np.maximum.at(high, parts, p)
    bottom, top = low[:, 1], high[:, 1]
    # Exclude seat-pan detail, the two padded armrests and buttons.
    detached = (bottom > .425) & (high[:, 0] < -.086)
    frame = (top > .704) | (low[:, 0] < -.211) | (top-bottom > .097)
    return (detached & frame)[parts]


def _fit(p):
    """Keep all the original upholstery, hardware, PBR layers and UVs.

    Shorten the forward ends of the elbow pads so they finish behind the
    control pedestals. Narrow the carriage and lift its base onto the bearing.
    Return the local deformation gradient as well for normals and tangents.
    """
    x, z, y = p.T
    result = p.copy()
    pad = (x > -.14) & (np.abs(y) > .28) & (z > .563) & (z < .72)
    result[pad, 0] = -.143 + .52*(x[pad]+.143)
    low = np.clip((.36-z)/.19, 0., 1.)
    front = np.clip((x+.043)/.242, 0., 1.)
    waist = np.clip((.59-z)/.051, 0., 1.)
    result[:, 0] *= 1.-low*.45
    result[:, 1] += .084*np.clip(1.-z/.275, 0., 1.)
    result[:, 2] *= (1.-low*.24)*(1.-.254*front*waist)
    gradient = np.zeros((len(x), 3, 3))
    d_low = -((low > 0.) & (low < 1.)).astype(float)/.19
    d_front = ((front > 0.) & (front < 1.)).astype(float)/.242
    d_waist = -((waist > 0.) & (waist < 1.)).astype(float)/.051
    gradient[:, 0, 0] = np.where(pad, .52, 1.)*(1.-low*.45)
    gradient[:, 0, 1] = -.45*x*d_low
    gradient[:, 1, 1] = np.where(z < .275, 1.-.084/.275, 1.)
    gradient[:, 2, 0] = -.254*y*(1.-low*.24)*d_front*waist
    gradient[:, 2, 1] = y*(-.24*d_low*(1.-.254*front*waist) - .254*(1.-low*.24)*front*d_waist)
    gradient[:, 2, 2] = (1.-low*.24)*(1.-.254*front*waist)
    return result, gradient


def separate(hull: Glb):
    """The two seats instance a common mesh. Take only the pilot's node."""
    nodes = {n["name"]: n for n in hull.doc["nodes"]}
    source = nodes["wyv7_pilot_seat"]
    side = nodes["wyv7_copilot_mfd"]
    if (source["mesh"] != nodes["wyv7_copilot_seat"]["mesh"]
            or not np.allclose(source["rotation"], (0., -math.sqrt(.5), 0., math.sqrt(.5)))
            or not np.allclose(source["translation"], (CENTRE, 0., 0.))
            or not np.allclose(source.get("scale", 1.), 1.)
            or not np.allclose(side["scale"], (.72, .76, .72))
            or not np.allclose(side["translation"], (6.12, -.08, -.78))):
        raise ValueError("Verify the swivel path against this version of the cockpit")

    chair = Glb()
    chair.doc["nodes"].append({"name": "chair", "mesh": 0})
    chair.doc["scenes"][0]["nodes"].append(0)
    parts = []
    chair.doc["meshes"].append({"name": "chair", "primitives": parts})
    for prim in hull.doc["meshes"][source["mesh"]]["primitives"]:
        attrs = {}
        positions = hull.read(prim["attributes"]["POSITION"])
        fit, gradient = _fit(positions[:, (2, 1, 0)]*(-1., 1., 1.))
        fit[_upper_assembly(fit, hull.read(prim["indices"])), 0] += BACK_TRAVEL
        for key, idx in prim["attributes"].items():
            data = hull.read(idx).copy()
            if key == "POSITION":
                data[:, :3] = fit
            elif key in ("NORMAL", "TANGENT"):
                basis = np.linalg.inv(gradient).swapaxes(1, 2) if key == "NORMAL" else gradient
                rotated = data[:, (2, 1, 0)]*(-1., 1., 1.)
                direction = np.einsum("nij,nj->ni", basis, rotated)
                data[:, :3] = direction/np.maximum(1.e-9, np.linalg.norm(direction, axis=1)[:, None])
            attrs[key] = chair.add(data, key, hull.doc["accessors"][idx].get("normalized", False))
        material = hull.doc["materials"][prim["material"]]
        slot = chair.material(material["name"])
        chair.doc["materials"][slot] = material.copy()
        index = chair.add(hull.read(prim["indices"]).reshape(-1), "indices")
        parts.append({"material": slot, "attributes": attrs, "indices": index})
    del source["mesh"]
    # Set the small console to port clear of the seat travel. It shares
    # a mesh with the main panel, so change just this instance's transform.
    side["scale"][0] = .523
    side["translation"][2] = -.906
    return chair


def _ease(x):
    f = np.clip(x, 0., 1.)
    return f*f*(3.-2.*f)


def track(t):
    return X*(CENTRE-TRAVEL*_ease(t/.70)) - Y*ACROSS*_ease((t-.49)/.51)


def runners(m):
    """The carriage first slides aft between the pedals then turns to starboard."""
    # A sealed track over two deck hardpoints. The indicator studs read
    # alongside the carriage and remain visible when the seat is forward.
    for c in (track(0.), track(1.)):
        for r, a, b, finish in ((.167, .007, .026, "Seal"), (.142, .021, .035, "Slate"),
                                (.102, .031, .047, "Carbon"), (.061, .044, .06, "Steel")):
            m.pipe(c+a*Z, c+b*Z, r, finish, 32)
        for i in range(8):
            phi = math.pi*i/4.
            m.keeper(c+.126*(X*math.cos(phi)+Y*math.sin(phi))+.036*Z, Z, .011, "Steel", 8)

    points = [track(t) for t in np.linspace(0., 1., 38)]
    tangent = [norm(points[min(i+1, len(points)-1)]-points[max(0, i-1)]) for i in range(len(points))]
    right = np.cross(tangent, Z)
    for radius, z0, z1, finish in ((.073, .008, .03, "Keel"), (.058, .03, .045, "Steel"),
                                  (.048, .045, .058, "Slate"), (.026, .058, .061, "Seal")):
        sections = []
        for c, side in zip(points, right):
            sections.append([c+side*y+z*Z for y, z in
                             ((-radius, z0), (radius, z0), (radius, z1), (-radius, z1))])
        m.loft(sections, finish)
    for i in (6, 9, 12, 15, 18, 22, 25, 28, 31):
        direction = tangent[i]
        for s in (-1., 1.):
            c = points[i]+right[i]*(s*.068)+Z*.03
            m.beam(c-.009*direction, c+.009*direction, .008, .003, "Copper" if i%2 else "Cool")
    # Two recessed grab steps on the starboard side, flush with the deck.
    for i in range(6):
        m.box((5.54+i*.046, -.414, .013), (.031, .412, .018), "Seal", .007, .003)
        m.box((5.54+i*.046, -.414, .021), (.011, .386, .006), "Slate", .005, .001)


def _bolsters(m):
    """Bound edges on the contact pads and the articulated rear frame."""
    # The crest is immediately above the woven neck roll. The two side
    # pieces leave an unobstructed over-shoulder view from the pilot eye.
    m.plate(ring((-.169, 0., 1.234), Y, Z, .219, .078, .012), X, .057, "Seal", .007)
    m.plate(ring((-.158, 0., 1.234), Y, Z, .196, .063, .012), X, .024, "Carbon", .006)
    for s in (-1., 1.):
        edge = s*Y
        c = -.158*X + Z*(1.234+.023*s)
        m.pipe(c-.084*Y, c+.084*Y, .0017, "Bronze", 8)
        # Raised leather wings. Keep their outer seams behind the elbows
        # during the full turn and behind both arm pads at hand-off.
        sections = (
            (.618, .013, .235, .034), (.656, .009, .235, .068),
            (.748, -.014, .234, .071), (.851, -.048, .234, .066),
            (.970, -.082, .241, .072), (1.029, -.098, .244, .069),
            (1.058, -.116, .244, .039),
        )
        m.loft([ring(x*X+y*edge+z*Z, X, Y, .062, width, .011)
                for z,x,y,width in sections], "Seal")
        seam = [X*(x+.031) + (y+.015)*edge + z*Z for z,x,y,w in sections[1:-1]]
        for a,b in zip(seam[:-1], seam[1:]):
            m.pipe(a,b,.0024,"Bronze",8)
            for i in range(6):
                p = a + (b-a)*((i+.23)/6.) - .009*edge
                m.beam(p, p+(b-a)*.083, .0017, .0014, "Slate", X)

        # Enclosed arm support and two small fasteners on the separation
        # line under the wrist, outside the reach of gloved fingers.
        r = -.052*X+.336*edge+.697*Z
        m.box(r, (.135,.086,.022), "Seal", .012,.004)
        m.box(r+.009*Z,(.121,.074,.014), "Carbon", .012,.003)
        m.pipe(r+.009*Z-.046*X+.04*edge,r+.009*Z+.045*X+.04*edge,.0018,"Bronze",8)
        # Pair of pressure relief slots on the side of the head restraint.
        c = -.225*X + edge*.184 + Z*1.27
        m.box(c, (.087,.014,.071), "Keel",.006,.003)
        for z in (-.016,0.,.016):
            q = c + edge*.007+z*Z
            m.beam(q-.031*X, q+.031*X, .009, .005, "Seal", edge,.001)
        # Rear brace, a telescoping support between the two cast joints,
        # and the line from the pressure cartridge into its shoulder boss.
        a = -.194*X + edge*.182 + .492*Z
        b = -.306*X + edge*.181 + .95*Z
        m.pipe(a,b,.013,"Steel",12)
        m.pipe(a,.44*a+.56*b,.024,"Slate",16)
        for p in (a,.44*a+.56*b,b):
            d = norm(b-a)
            m.pipe(p-d*.016,p+d*.016,.028,"Seal",16)
            m.pipe(p-d*.004,p+d*.004,.029,"Bronze",16)
        for p in (a,b):
            m.pipe(p-.052*edge,p+.035*edge,.033,"Keel",16)
            m.keeper(p+.035*edge,edge,.018,"Steel",10)


def dress(mark, crest):
    m = Mesh()
    _bolsters(m)
    # Three concentric races and the exposed locking teeth.
    for r, a, b, finish in ((.111, .059, .072, "Steel"), (.196, .068, .085, "Carbon"),
                             (.208, .079, .096, "Bronze"), (.202, .096, .124, "Keel"),
                             (.178, .113, .134, "Steel")):
        m.pipe(a*Z, b*Z, r, finish, 40)
    for i in range(32):
        phi = math.pi*i/16.
        r = X*math.cos(phi)+Y*math.sin(phi)
        t = np.cross(Z, r)
        c = .204*r+.11*Z
        m.box(c, (.021, .015, .013), "Copper" if i%8 == 0 else "Slate", .003, .002, (t,Z,r))

    # Stitched two-part head restraint, press studs and the yard badge.
    advance = X * BACK_TRAVEL
    for s in (-1., 1.):
        edge = s*Y
        c = advance-.354*X+edge*.152+1.249*Z
        m.box(c, (.087, .052, .176), "Keel", .021, .008)
        m.box(c+X*.031, (.052, .059, .157), "Seal", .018, .007)
        m.beam(c+.014*X-.05*Z+.028*edge, c+.014*X+.052*Z+.028*edge, .009, .006, "Copper", edge)
        for h in (-.059, .059):
            m.keeper(c-.013*X+.027*edge+Z*h, edge, .007, "Steel", 8)
        # A continuous assist handle beside the headrest. Both mounting
        # plates bolt to the existing frame just outside the harness.
        for h in (.805, 1.052):
            p = advance-.318*X+.287*edge+h*Z
            m.box(p, (.099, .069, .073), "Slate", .012, .005)
            m.pipe(p, p+.055*edge, .018, "Carbon", 12)
            m.keeper(p+.056*edge, edge, .013, "Steel", 10)
            m.pipe(p+.043*edge, p+.043*edge+.074*X, .013, "Steel", 12)
        a = advance-.244*X+.330*edge
        m.pipe(a+.793*Z, a+1.064*Z, .015, "Copper", 14)
        m.pipe(a+.841*Z, a+1.016*Z, .017, "Seal", 16)
        for i in range(8):
            h = .858+.0196*i
            m.pipe(a+h*Z, a+(h+.005)*Z, .0177, "Carbon", 12)
        # A new side plate on the original padded armrest. The small lens
        # changes from amber while moving to green at the mechanical detent.
        c = -.032*X+.391*edge+.614*Z
        m.box(c, (.172, .016, .069), "Keel", .007, .004)
        m.beam(c-.045*X+.009*edge, c+.045*X+.009*edge, .013, .007, "Lock", edge, .002)
        for n in (-1., 1.):
            m.keeper(c+.068*n*X+.01*edge, edge, .007, "Steel", 8)
        # Thin leather piping around the edge of the cushion.
        for h in (.462, .494):
            a = -.168*X+.244*edge+h*Z
            b = .108*X+.237*edge+h*Z
            d = .207*X+.199*edge+h*Z
            m.pipe(a,b,.0038,"Bronze",8)
            m.pipe(b,d,.0038,"Bronze",8)

    m.box(advance+(-.364,0.,1.315),(.016,.223,.116),"Seal",.006,.003)
    crest(m,advance+(-.355,0.,1.32),Y,Z,.072,"Ceramic","Copper")
    c = advance-.489*X+.903*Z
    m.plate(ring(c,-Y,Z,.114,.182,.016),-X,.067,"Keel",.004)
    pw.latch(m,c-.001*X+.034*Z,-Y,Z,.074)
    for i in range(5):
        m.beam(c-.004*X+Y*((i-2)*.017)-Z*.017,c-.004*X+Y*((i-2)*.017)-Z*.063,
               .009, .007, "Copper" if i%3 else "Slate",-X)
    return m


def cockpit_sides(m, mark):
    """A low lined sill, a pair of ducts and starboard environmental controls.

    Preserve the clear path from the cockpit bulkhead to the pilot's foot
    plate, the traveller sweep and the transparent part of the side glass.
    """
    for s in (-1., 1.):
        inside, right = -Y*s, X*s

        def at(x, depth, z):
            return np.array((x, s*depth, z))

        def plate(x, depth, z, w, h, d, finish, trim=.01):
            m.plate(ring(at(x, depth, z), right, Z, w, h, min(w*.14, h*.14, trim*2)),
                    inside, d, finish, trim)

        # A formed inner liner tapered toward the instrument bay.
        ribs = ((4.96, 1.276, 1.037), (5.82, 1.266, 1.037),
                (6.674, 1.256, 1.003), (7.431, 1.086, .851))
        m.loft([ring(at(x, y+.226, h*.5), Y, Z, .461, h, .068) for x,y,h in ribs], "Keel")
        for (a, y0, h0), (b, y1, h1) in zip(ribs, ribs[1:]):
            for w, h, v, d, finish in ((.21, .072, .072, -.015, "Seal"),
                                        (.195, .035, .074, .028, "Slate"),
                                        (.019, .015, -.028, .007, "Bronze")):
                m.beam(at(a,y0+v,h0+d), at(b,y1+v,h1+d), w, h, finish, cut=min(w,h)*.18)
            for t in (.16, .84):
                x, y, z = a+(b-a)*t, y0+(y1-y0)*t, h0+(h1-h0)*t
                m.keeper(at(x,y-.002,z+.042), Z, .011, "Steel", 8)

        # Main air return below the sill. Each slat is backed, with a
        # shallow bevel to leave its silhouette visible in raking light.
        plate(5.832, 1.241, .907, 1.453, .132, .104, "Slate", .014)
        for k in range(3):
            x0 = 5.339 + .492*k
            plate(x0, 1.235, .907, .436, .094, .017, "Carbon")
            for i in range(3):
                z = .881+i*.026
                m.beam(at(x0-.196,1.224,z), at(x0+.196,1.224,z), .014, .011,
                       "Bronze" if i==1 else "Steel", inside, .002)
        for x in (5.117, 5.593, 6.071, 6.547):
            m.keeper(at(x,1.239,.905), inside, .012, "Steel", 8)
        # Sidewall tie and overhead seal behind the pilot. Leave the
        # outboard view open forward of the shoulder.
        for x in (5.12, 6.034):
            p = at(x,1.396,1.035)
            end = at(x,1.475,1.837-.29*(x-5.12))
            m.beam(p, end, .159, .107, "Keel", inside, .022)
            m.beam(p+.082*inside, end+.052*inside, .036, .029, "Slate", inside, .006)
            m.beam(p+.108*inside, .56*p+.44*end+.095*inside, .021, .014, "Cool", inside, .004)
            m.box(p+Z*.06, (.174, .216, .123), "Carbon", .031, .009)
        a = at(5.04,1.484,1.342)
        m.box(a+X*.537, (1.073,.118,.494), "Slate", .052, .023)
        for i in range(2):
            p = at(5.58,1.386,1.364+i*.064)
            m.pipe(p-X*.441, p+X*.441, .03, "Bronze" if i else "Seal", 14)
            for offset in (-.307, -.264, .186):
                c = p+offset*X
                m.pipe(c-X*.012,c+X*.012,.037,"Steel",12)
        plate(5.562,1.347,1.201,.779,.178,.143,"Keel",.015)
        plate(5.562,1.341,1.201,.624,.109,.01,"Seal")
        pw.sign(m,"air" if s<0 else "compass",at(5.562,1.34,1.201)-right*.235,right,Z,.066,"Ceramic")
        for i in range(11):
            m.beam(at(5.562,1.34,1.171)+right*(-.13+i*.038),at(5.562,1.34,1.231)+right*(-.122+i*.038),.020,.010,"Slate",inside,.004)
        if s>0:
            continue
        # Removable cassette, two pilot air valves and marked supply hose.
        plate(5.51,1.228,.422,.927,.763,.171,"Seal",.021)
        plate(5.51,1.201,.422,.861,.697,.061,"Wave",.017)
        plate(5.456,1.18,.435,.681,.428,.034,"Keel",.013)
        for i in (0,1):
            base = at(5.299+i*.305,1.178,.478)
            for d0, d1, r, paint in ((0.,.031,.112,"Carbon"),(.029,.046,.106,"Steel"),
                                      (.044,.051,.094,"Seal")):
                m.pipe(base+d0*inside,base+d1*inside,r,paint,32)
            for j in range(15):
                angle = math.radians((j-7)*15.)
                axis = Z*math.cos(angle)+right*math.sin(angle)
                c = base+.052*inside
                m.beam(c+axis*(.069 if j%3 else .061),c+axis*.084,.004,.003,
                       "Copper" if j>11 else "Ceramic",inside)
            theta = math.radians(22.-57.*i)
            axis = Z*math.cos(theta)+right*math.sin(theta)
            c = base+.055*inside
            m.beam(c-axis*.013,c+axis*.067,.007,.004,"Lamp",inside)
            m.pipe(c-.004*inside,c+.009*inside,.011,"Steel",12)
            c = base-.173*Z
            m.pipe(c,c+.021*inside,.037,"Bronze",14)
            m.pipe(c+.02*inside,c+.053*inside,.031,"Slate",12)
            m.beam(c+.054*inside,c+.054*inside+.024*Z,.006,.004,"Copper",inside)
        mark(m,"O2  RESERVE",at(5.46,1.198,.71),right,Z,.031,"Ceramic")
        for x in (5.124,5.902):
            for z in (.125,.724):
                m.keeper(at(x,1.194,z),inside,.014,"Steel",8)
        a = at(5.855,1.115,.175)
        m.pipe(a,a+.465*Z,.031,"Carbon",12)
        for h in (.072,.294,.321,.411):
            c = a+h*Z
            m.pipe(c,c+.021*Z,.039,"Copper" if h<.3 else "Steel",12)
        for h in (0.,.453):
            c = a+h*Z
            m.pipe(c-.104*inside,c+.044*inside,.047,"Bronze",12)
            m.keeper(c+.047*inside,inside,.021,"Slate",8)

        # Isolation valve in a recessed glove box and restrained soft
        # lines. This panel sits behind the sill outside the swivel envelope.
        plate(6.521,1.224,.415,.946,.743,.172,"Carbon",.018)
        for i in range(2):
            x0 = 6.293 + i*.46
            plate(x0,1.211,.423,.421,.657,.031,"Slate",.016)
            plate(x0,1.201,.463,.357,.511,.023,"Keel",.014)
            for j in range(6):
                p = at(x0,1.193,.274+.031*j)
                m.beam(p-.136*X,p+.136*X,.017,.012,"Seal",inside,.003)
            for d in (-.164, .164):
                for h in (.159, .697):
                    m.keeper(at(x0+d,1.206,h),inside,.01,"Steel",8)
            c = at(x0,1.191,.605)
            m.pipe(c-.014*inside,c+.018*inside,.091,"Seal",16)
            m.pipe(c+.011*inside,c+.025*inside,.063,"Steel",12)
            m.beam(c-.096*X+.043*inside,c+.096*X+.043*inside,.035,.053,"Copper",inside,.006)
            m.keeper(c+.072*inside,inside,.016,"Bronze",8)
            pw.ticks(m,at(x0,1.208,.151),right,Z,i+1,.040,"Ceramic")
        for h, radius, paint in ((.924, .035, "Carbon"),(.828,.043,"Slate")):
            points = [at(x,y,z) for x,y,z in ((6.55,1.253,h),(6.81,1.157,h-.067),
                     (7.035,1.073,h-.071),(7.178,.985,h-.111),(7.23,.794,h-.124))]
            for a,b in zip(points,points[1:]):
                m.pipe(a,b,radius,paint,14)
                v = norm(b-a)
                m.pipe(a-.014*v,a+.025*v,radius*1.246,"Bronze",12)
