"""The Meridian quays' low-clearance municipal lift fleet.

Site metres, +X nose. Four shrouded impellers live inside the skids and
rotate on independent child components. The original cabin and loading
bay collision envelopes, posts, hatch, parcels and brake logic are shared.
Run python3 -m Tools.sites.city_gen_v2.streets.lift_fleet to publish.
"""
from __future__ import annotations

from functools import partial
import hashlib
import json
import math

from ....world.orbital_decks.parts import Part
from ..waterfront_mesh import oval, rect
from . import fleet, plan

KIT = plan.KIT.parent / "meridian_lift"
FOLDER = "/Game/Art/Modular/MeridianLift"
MANIFEST = "meridian_lift_manifest.json"
GAUGE, AXLE, HUB = .876, plan.AXLE, .436


def skin(m, mat, stations):
    """Closed hull along X. Stations define underside, crown, half beam and chine."""
    frame = m.section()
    rings = [rect(0, .5*(z0+z1), x, 2*r, z1-z0, cut, 4)
             for x, z0, z1, r, cut in stations]
    frame.loft(rings, mat)


def turn(m, profile, mat, n=28):
    m.loft([oval(0, 0, z, r, r, n) for r, z in profile], mat, False, False)


def impeller(m):
    """A replaceable rim drive. Its axis is the GLB origin, not a wheel axle."""
    m.drum(0, 0, 0, .082, .082, .059, m.slate, 20)
    turn(m, [(.289,-.027),(.289,.027),(.267,.027),(.267,-.027),(.289,-.027)], m.steel)
    for j in range(11):
        vane = m.moved(yaw=j*360/11)
        # Swept vanes with changing chord, incidence and offset at each station.
        vane.section().loft([
            [(-.021,.009,.052),(.016,-.022,.052),(.018,-.014,.052),(-.017,.017,.052)],
            [(-.027,.014,.163),(.051,-.014,.163),(.053,-.007,.163),(-.024,.021,.163)],
            [(.015,.012,.278),(.068,-.011,.266),(.071,-.004,.266),(.019,.02,.278)],
        ], m.graphite)
    m.drum(0, 0, -.032, .042, .042, .019, m.hull, 16)


def nacelle(m, paint):
    # The fan sweeps a 289 mm radius. Even at the seams there is 12 mm
    # clearance between it and the duct. Skin dimensions include all trims.
    turn(m, [(.309,.208),(.352,.213),(.376,.241),(.384,.301),(.377,.495),
             (.348,.574),(.319,.572),(.301,.53),(.301,.23),(.309,.208)], m.graphite)
    turn(m, [(.381,.288),(.389,.302),(.389,.403),(.375,.446),(.369,.417),
             (.371,.319),(.381,.288)], paint)
    turn(m, [(.319,.21),(.33,.199),(.352,.202),(.355,.216),(.319,.21)], m.cyan)
    turn(m, [(.372,.258),(.384,.268),(.384,.283),(.374,.292),(.372,.258)], m.steel)
    m.drum(0,0,.59,.341,.341,.053,m.black,24)
    # High and low ducts sit in a fork through which the bell is serviced.
    for s in (-1,1):
        m.beam((.351*s,0,.327),(.472*s,0,.574),.173,m.steel,.108)
        m.box(s*.44,0,.591,.146,.258,.141,m.graphite,cut=.055,segments=3)
        m.beam((s*.237,-.226,.497),(s*.332,-.285,.708),.057,m.graphite)
    for i in (-2,-1,0,1,2):
        m.box(i*.091,-.286,.555,.043,.069,.111,m.black,cut=.009)


def chassis(m, paint, trim):
    # One solid blocker, byte-equivalent to the inherited road body.
    m.box(.0,.0,1.164,4.236,2.276,1.56,-1,True,cut=.253,segments=2)
    skin(m, m.black, [(-2.186,.461,.723,.336,.091),(-1.79,.331,.759,.488,.113),
                      (.935,.291,.746,.492,.115),(2.141,.496,.741,.408,.102)])
    skin(m, m.graphite, [(-2.237,.644,.831,.788,.079),(-1.837,.558,.967,1.061,.142),
                         (1.497,.571,.936,1.063,.128),(2.278,.726,.849,.765,.054)])
    for yaw in (0,180):
        q = m.moved(yaw=yaw)
        for side in (-1,1):
            nacelle(q.moved(AXLE*side,-GAUGE), paint)
        # Midship exchange pack with recessed vanes and lift jacks, between the ducts.
        q.taper(0,-.76,.246,1.883,.76,.173,
                [(0,.135),(.061,.069),(.236,0),(.456,.03)],m.graphite,n=3)
        q.taper(0,-.964,.34,1.927,.444,.129,[(0,.057),(.071,0),(.298,0),(.363,.043)],paint,n=3)
        q.box(0,-1.173,.492,1.645,.07,.176,m.black,cut=.034,segments=2)
        for i in range(12):
            x = -.737+i*.132
            q.beam((x,-1.208,.419),(x+.061,-1.208,.565),.037,m.steel,.021)
        for s in (-1,1):
            q.box(.892*s,-1.14,.515,.125,.111,.185,trim,cut=.028,segments=2)
            q.box(.892*s,-1.196,.525,.057,.009,.063,m.amber)
        q.box(0,-1.19,.637,1.603,.049,.029,m.steel,cut=.023)
        q.box(0,-1.193,.689,1.57,.04,.022,m.cyan)
        for side in (-1,1):
            # The split arches open to the cooling slots underneath the shoulders.
            b = q.moved(AXLE*side,-.981,side=side)
            b.loft([rect(-.018,0,.643,1.134,.417,.191,4),
                    rect(-.015,0,.713,1.31,.512,.217,4),
                    rect(-.064,.016,.902,1.322,.53,.209,4),
                    rect(-.133,.077,.972,1.282,.512,.244,4)], paint)
            b.box(-.02,-.243,.772,.852,.049,.091,m.graphite,cut=.023)
            b.box(.19,-.269,.765,.374,.011,.029,m.amber)
            for j in range(3):
                b.box(-.327+j*.057,-.271,.768,.027,.015,.044,trim)
    # Slim lower hull and bow chin. Clear all four moving fans.
    fleet.fairing(m,[(.736,-2.179,2.191,2.189,.43),(.87,-2.244,2.304,2.341,.383),
                     (.947,-2.259,2.298,2.316,.327),(1.044,-2.166,2.206,2.213,.303)],trim)
    for side in (-1,1):
        m.beam((1.992,side*.457,.541),(2.298,side*.582,.651),.101,m.graphite,.064)
        m.box(2.074,side*.595,.633,.419,.462,.112,paint,cut=.184,segments=4)
        m.box(2.275,side*.59,.652,.047,.238,.038,m.cyan)
        m.box(-2.225,side*.847,.812,.116,.335,.204,m.graphite,cut=.055,segments=3)
        m.box(-2.286,side*.847,.882,.014,.231,.023,m.beacon)
        m.box(-2.271,side*.511,.681,.099,.259,.11,m.black,cut=.038,segments=2)
    m.box(-2.224,0,.632,.093,1.567,.112,m.graphite,cut=.038,segments=2)
    m.box(-2.272,0,.678,.011,1.121,.019,m.beacon)
    m.box(2.299,0,.893,.042,1.582,.062,m.black,cut=.019)
    for flank in (-1,1):
        m.box(2.322,flank*.397,.898,.012,.693,.024,m.white)
        for i in range(3):
            m.box(2.304-i*.021,flank*(.761+i*.061),.903,.032,.04,.035,m.white)


def brow(m, paint, cargo=False):
    # The optical comb sits beyond the glazing. A small bridge over its
    # central recess shields a paired rangefinder from spray.
    nose = m.moved(x=2.126,yaw=90)
    nose.box(0,-.111,1.059,1.568,.096,.156,m.graphite,cut=.048,segments=3)
    nose.box(0,-.157,1.058,.526,.027,.112,m.black,cut=.012,segments=2)
    for s in (-1,1):
        nose.box(.49*s,-.163,1.057,.382,.023,.054,m.white,cut=.011)
        nose.box(.738*s,-.153,1.057,.065,.041,.054,paint)
        nose.beam((.188*s,-.115,1.127),(.115*s,-.165,1.176),.034,m.steel)
        eye = nose.elevation(.089*s,-.172,1.059)
        eye.drum(0,0,0,.047,.047,.021,m.steel,12)
        eye.drum(0,0,.013,.032,.032,.009,m.cyan,12)
    nose.box(0,-.152,1.165,.286,.069,.027,paint,cut=.033,segments=2)
    if cargo:
        nose.box(0,-.098,1.213,.592,.106,.046,paint,cut=.051,segments=2)


def tractor(m, paint, trim, number):
    chassis(m, paint, trim)
    skin(m, paint, [
        (.468,1.017,1.465,1.036,.188), (1.221,.91,1.493,1.098,.233),
        (1.916,.911,1.294,1.072,.201), (2.244,.999,1.172,.817,.079)])
    skin(m, m.darkport, [
        (.501,1.264,2.232,.923,.193), (.87,1.213,2.227,1.043,.191),
        (1.473,1.151,1.996,1.109,.238), (2.11,1.153,1.443,1.011,.13),
        (2.224,1.152,1.255,.801,.05)])
    skin(m, trim, [
        (.487,2.089,2.293,.851,.083), (1.017,2.11,2.275,.926,.079),
        (1.545,1.859,2.016,.907,.069), (1.665,1.825,1.878,.831,.025)])
    brow(m, paint, True)
    for side in (-1,1):
        def v(x,y,z):
            return (x,side*y,z)
        # Raked strut swept out from the container frame. Exposed optical
        # pods replace the mirrors. Keep the roll-up delivery hatch unobstructed.
        m.beam(v(.689,1.096,1.18),v(.843,1.004,2.069),.12,trim,.106)
        m.beam(v(.838,.981,2.021),v(1.331,.986,1.941),.104,trim,.077)
        m.beam(v(1.327,.99,1.931),v(1.646,1.051,1.683),.062,paint)
        m.beam(v(1.883,1.074,1.261),v(1.346,1.104,1.403),.069,paint)
        m.beam(v(1.334,1.096,1.4),v(.711,1.048,1.627),.068,paint)
        m.box(1.06,side*1.115,1.575,.326,.094,.114,m.graphite,cut=.042,segments=3)
        m.box(1.126,side*1.165,1.583,.129,.009,.024,m.cyan)
        m.beam(v(.527,1.119,1.113),v(1.821,1.146,1.058),.058,m.steel)
        m.beam(v(.669,.951,2.124),v(1.334,.914,2.043),.058,paint)
        m.box(1.901,side*.909,1.152,.32,.111,.021,m.white,cut=.03)
    m.moved(x=1.102, y=-1.116, z=1.183).text(number,0,0,0,.442,.084,m.hull)
    for i in range(4):
        x = .762+i*.107
        m.box(x,0,2.284-.026*i,.049,.656,.051,m.graphite,cut=.022)


def passenger(m, route):
    """A low panoramic coupe, a tall cab and a twin-spine harbour shuttle."""
    paint = (m.hull,m.orange,m.blue)[route]
    accent = (m.cobalt,m.graphite,m.hull)[route]
    h = (1.941,2.18,2.03)[route]
    chassis(m,paint,accent)
    skin(m,paint,[(-2.265,.844,1.084,.81,.11),(-1.996,.796,1.259,1.024,.171),
                  (-1.46,.80,1.346,1.135,.159),(-.49,.811,1.238,1.149,.185),
                  (1.314,.864,1.094,1.117,.103),(2.184,.982,1.174,.901,.088)])
    skin(m,m.darkport,[
        (-2.145,1.041,1.246,.823,.086), (-1.487,1.053,h-.184,1.052,.244),
        (-.91,1.062,h-.019,1.071,.298), (.237,.981,h,1.077,.272),
        (1.022,.987,h-.226,1.066,.226), (1.671,1.005,1.402,1.061,.185),
        (2.21,1.034,1.163,.812,.063)])
    brow(m,paint)
    # Distinct roof architecture keeps identity even in silhouette.
    if route==0:
        skin(m,accent,[(-1.57,h-.303,h-.184,.281,.046),(-.857,h-.096,h+.036,.266,.052),
                       (.102,h-.079,h+.047,.192,.047),(.762,h-.141,h-.089,.087,.024)])
    elif route==1:
        skin(m,paint,[(-1.598,h-.339,h-.19,.851,.067),(-.842,h-.166,h+.058,.904,.106),
                      (.293,h-.113,h+.042,.859,.071),(.873,h-.161,h-.089,.729,.034)])
        m.box(-.379,0,h+.066,1.053,.347,.069,accent,cut=.114,segments=3)
        for y in (-.346,.346):
            m.box(-.457,y,h+.036,.733,.09,.102,m.steel,cut=.04,segments=3)
    else:
        for side in (-1,1):
            skin(m.moved(y=.564*side), accent, [
                (-1.702,h-.383,h-.146,.096,.053), (-.791,h-.16,h+.082,.097,.06),
                (.331,h-.115,h+.089,.08,.053), (1.331,h-.345,h-.289,.037,.027)])
    # Tail pressure cap, recessed chevrons and paired trailing fins.
    skin(m,accent,[(-2.19,1.051,1.163,.82,.047),(-1.817,1.119,1.407,.904,.097),
                   (-1.529,1.117,h-.258,.791,.198)])
    for s in (-1,1):
        def v(x,y,z):
            return x,s*y,z
        # Tension rails continue the roof lines around the steeper shoulders.
        edge = [(-2.183,.743,1.052),(-1.606,1.051,1.288),(-.89,1.103,1.301),
                (-.137,1.092,1.169),(1.238,1.073,1.149),(2.157,.78,1.114)]
        for a,b in zip(edge,edge[1:]):
            m.beam(v(*a),v(*b),.064,paint,.052)
        m.beam(v(-1.735,.974,1.293),v(-.992,.934,h-.107),.12,paint,.098)
        m.beam(v(-.944,.928,h-.109),v(-.711,.791,h-.021),.109,paint,.066)
        m.beam(v(.627,.946,h-.155),v(1.533,.985,1.232),.058,accent,.051)
        if route!=0:
            m.beam(v(-.305,1.1,1.211),v(-.648,.978,h-.164),.079,m.graphite)
        # Boxed sponsons carry the line colour and the emergency pull.
        detail = m.moved(yaw=0 if s<0 else 180)
        detail.taper(0,-1.113,.718,1.668,.194,.087,
                     [(0,.045),(.032,.012),(.212,0),(.301,.047)],paint,n=3)
        detail.box(0,-1.203,.864,1.266,.045,.126,accent,cut=.021,segments=2)
        detail.box(-.312,-1.228,.873,.591,.014,.026,m.cyan)
        for j in range(3):
            detail.box(.406+j*.074,-1.229,.868,.042,.016,.051,m.steel)
        m.beam(v(-2.243,.616,1.123),v(-1.917,.753,1.344),.037,m.beacon)
        m.beam(v(-1.932,.752,1.326),v(-1.764,.819,1.357),.051,paint)
        fin = m.moved(0,s*.77,0)
        skin(fin,paint,[(-2.239,1.006,1.113,.067,.039),
                        (-1.659,1.193,h-.254,.082,.062),
                        (-1.401,1.314,h-.214,.053,.041)])


BODIES = {
    "civic": partial(fleet.express,mail=True,drive=tractor),
    "press": partial(fleet.express,drive=tractor),
    "freight": partial(fleet.freight,drive=tractor),
    "fresh": partial(fleet.produce,drive=tractor),
    "pearl": partial(passenger,route=0),
    "amber": partial(passenger,route=1),
    "lagoon": partial(passenger,route=2),
}


def build(directory=KIT):
    parts = []
    for name, draw in {**BODIES, "fan": impeller}.items():
        mesh = Part()
        draw(mesh)
        # The selected slot is local to this mesh. Keep the common kit palette
        # unchanged and reserve the black optical finish for the windscreens.
        if name != "fan":
            slots = list(mesh.mesh.materials)
            slots[mesh.darkport] = ("MI_MeridianLiftCanopy",(.022,.061,.094))
            mesh.mesh.materials = tuple(slots)
        [entry] = mesh.export("lf01_"+name,directory,curved={mesh.darkport})
        key = entry["id"]
        stamp = hashlib.sha256((directory/(key+".glb")).read_bytes())
        if entry.get("collision_triangles"):
            stamp.update((directory/(key+"_c.glb")).read_bytes())
        entry.update(signature=stamp.hexdigest(),moving=True)
        parts.append(entry)
    data = dict(schema="meridian_lift_v1",folder=FOLDER,parts=parts)
    (directory/MANIFEST).write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
    return parts


if __name__=="__main__":
    for part in build():
        print(part["id"],part["triangles"],part.get("collision_triangles",0),len(part["materials"]))

