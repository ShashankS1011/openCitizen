"""Windbreaks, sun hoods and planted dividers for the wide outer landings.

All dimensions in metres. The front of the setting faces -Y. Keep the standing
aisle clear even at the ends of the ribs. The slotted hoods are self-supporting
and clear of the guests' heads, with shadow-casting undersides and fused lights.
"""
from __future__ import annotations

from math import sin
from random import Random

from ...urban_blocks import kit
from .. import streetlife
from ..roadside.fittings.collection import PREFIX
from ..roadside.fittings.hardware import finish, shoe
from ..street_edges import garden_plants
from . import art
from .tables import BAYS

COFFEE = ((-.964,.905,.46,90.),(.964,.905,.46,-90.))


# Nearby units share hardware. The roof shape, colours, plantings and the size
# of a group are determined separately so different trades fit the same street.
def style(q):
    if q.mood.family == 'night' or q.zone == 'neon_underworld':
        return 'dusk'
    if q.mood.industry > .52 or q.mood.wear > .67:
        return 'wharf'
    if q.mood.wealth > .66 or q.zone == 'grand_starport':
        return 'pearl'
    return 'garden'


def part(q):
    return PREFIX+'terrace_'+q.role+'_'+style(q)


def planter(m, f, width, depth, height):
    """A scuppered, double-skinned greywater tray under the leading leaves."""
    m.taper(0.,0.,0.,width,depth,.127,[(-.085,.064),(.095,.05),(.194,.021),
                                    (height-.081,0.),(height-.047,.017)],f.center,n=3)
    m.rim(0.,0.,height-.03,width,depth,.075,.117,.054,f.trim,3)
    m.box(0.,0.,height-.044,width-.106,depth-.115,.041,m.hide,cut=.086)
    m.solid(0.,0.,height*.5-.041,width-.042,depth-.042,height+.071,cut=.092)
    n = 5 if f.kind in ('garden','pearl') else 3
    for sign in (-1,1):
        g = m.moved(y=.5*sign*depth,yaw=90.+90.*sign)
        for i in range(n):
            w = (width-.366)/n
            p = g.moved(w*(i-(n-1)*.5))
            p.taper(0.,.016,0.,w-.022,.08,.022,[(.092,.017),(.168,0.),
                            (height-.139,0.),(height-.107,.019)],f.shell)
            p.box(0.,-.023,.141,w*.56,.014,.026,m.tire,cut=.003)
            for j in (-1,1):
                p.box(j*(.5*w-.071),-.023,height-.182,.036,.018,.036,f.trim,cut=.008)
        for x in (-width*.34,width*.34):
            g.box(x,-.002,height-.071,.34,.026,.015,f.light,cut=.007)
    # The botanical drawing uses a local planting bed at y=-.779. Raising
    # that plane keeps flower height independent of the greywater housing.
    p = m.moved(0.,.779,height+.851)
    r = Random(f.kind+' canal '+str(width))
    flower = garden_plants.CARMINE if f.kind in ('pearl','garden') else garden_plants.CREAM
    garden_plants.row(p,-width*.5+.305,width*.5-.305,-.882,n+2,r,
                      1.02 if f.kind=='garden' else .87,flower)


def _arc(m, x1, x2, fn, material, slices=12):
    """Sweep a counter-clockwise section in the YZ plane along the canopy."""
    loops = []
    for i in range(slices+1):
        x = x1+(x2-x1)*i/slices
        loops.append([(x,y,z) for y,z in fn(x)])
    m.loft(loops,material)


def shade(m,f,depth,width,top):
    # Two canted uprights fork above the wind screen. Rib locations line
    # up with the straps on the rear. Local light is an emissive capillary.
    rear = depth-.247
    half = width*.5-.081
    foot = half-.448
    high = top-.452
    for s in (-1.,1.):
        p = m.moved(s*foot,rear,side=s)
        shoe(p,f,0.,wide=True)
        p.beam((0.,0.,.05),(.067,.033,high-.148),.121,f.center,.167)
        p.solid(.033,.013,high*.5,.145,.177,high-.066,cut=.019)
        for z in (.168,1.144,high-.32):
            p.box(z*.027,.013,z,.167,.209,.079,f.trim,cut=.027)
        p.beam((.043,-.087,.468),(.058,-.067,high-.294),.021,f.light)
        p.beam((.06,.028,high-.73),(-.014,-.627*(rear-.01),high+.052),.086,f.trim,.121)
        p.beam((.066,.028,high-.238),(.276,-rear+.179,high+.183),.093,f.shell,.127)
        p.beam((.057,.038,high-.228),(-.438,-rear*.27,high-.081),.086,f.trim,.121)
    # The screen ends below eye level when standing. Slats make the
    # silhouette permeable even in a group of adjacent booths.
    slats = 5 if f.kind in ('garden','wharf') else 7
    for j in range(slats):
        z = .332+j*(1.148/slats)
        curve = .062+.028*sin(j*.714)
        def lamella(x):
            b = rear+.108-curve*(1.-(x/foot)**2)
            d = .039*(x/foot)**2
            z0 = z+d
            return [(b,z0),(b+.063,z0),(b+.085,z0+.097),(b+.023,z0+.084)]
        _arc(m,-foot-.085,foot+.085,lamella,f.insert if j%3 else f.shell,9)
    m.solid(0.,rear+.104,.927,2.*foot,.111,1.205,cut=.036)

    # Long shallow leaves collect water on a single gutter over the posts.
    count = {'pearl':9, 'dusk':6, 'wharf':7, 'garden':11}[f.kind]
    for j in range(count):
        t = (j+.5)/count
        w = half-.163*t**3
        def leaf(x):
            bend = (x/w)**2
            v = .018+(rear+.127)*t + .127*bend*(1.-t)
            lift = .138-.31*t+.148*bend
            if f.kind == 'dusk':
                lift += .091*sin(x*2.66+t*1.55)
            z = high+lift
            c = .419*(rear+.127)/count
            return [(v-c,z-.033),(v+c,z-.063),(v+c,z-.007),
                    (v-c+.032,z+.056),(v-c,z+.021)]
        mat = f.shell if j%4!=1 else f.trim
        _arc(m,-w,w,leaf,mat,14)
    for front in (True,False):
        def cap(x):
            d = (x/half)**2
            y = .017+.124*d if front else rear+.061
            z = high+(.123 if front else -.191)+.148*d
            return [(y,z-.064),(y+.082,z-.064),(y+.082,z+.041),
                    (y+.017,z+.041),(y-.036,z+.012),(y-.036,z-.04)]
        _arc(m,-half+.03,half-.03,cap,f.center,16)
        if front:
            def light(x):
                y,z = cap(x)[0]
                return [(y,z-.023),(y+.041,z-.023),(y+.041,z+.003),(y,z+.003)]
            _arc(m,-half+.132,half-.132,light,f.light,16)


def wind_sail(m,f,width,depth):
    # Supper already has a tensile sun sail. A condenser and a hand rail
    # behind the seats support it in high winds and catch waste water.
    rear = depth-.297
    for s in (-1,1):
        p = m.moved(s*1.184,rear)
        shoe(p,f,0.)
        p.beam((0.,0.,0.),(s*.13,-.061,1.218),.088,f.center,.124)
        p.box(s*.128,-.055,1.132,.155,.186,.198,f.trim,cut=.046)
        p.solid(.06*s,0.,.607,.163,.122,1.241,cut=.031)
    for z in (.344,1.19):
        m.beam((-1.312,rear-.035,z),(1.312,rear-.035,z),.068,f.shell,n=10)
    m.beam((-1.305,rear-.078,1.17),(1.305,rear-.078,1.17),.024,f.light,n=7)
    m.solid(0.,rear,.773,2.54,.112,.854)
    # Punched panels which read from below as well as from the diner side.
    for j in range(8):
        x = (j-3.5)*.298
        q = m.moved(x,rear-.025)
        q.beam((-.021,0.,.354),(.038,0.,1.204),.107,f.shell,.062)
        q.box(0.,0.,.649,.257,.078,.426,f.insert,cut=.037)
        q.box(0.,0.,.639,.205,.094,.048,f.trim,cut=.021)
        for k in range(3):
            q.box(.014,0.,.938+.071*k,.168,.071,.035,f.center,cut=.016)


def _dress(m,f):
    """Match the loose upholstery and sailcloth to the terrace's maintenance."""
    if f.kind=='garden':
        return
    palette = {
        'pearl': {m.fabric:m.indigo, m.timber:m.wood, m.orange:m.blue},
        'dusk': {m.fabric:m.wine, m.hull:m.slate, m.arc:m.rose,
                 m.woodgrain:m.timber, m.orange:m.cobalt},
        'wharf': {m.fabric:m.hide, m.hull:m.sage, m.arc:m.amber,
                  m.brass:m.steel, m.wood:m.woodgrain},
    }[f.kind]
    faces = m.mesh.faces
    for (slot,physical),v in list(faces.items()):
        if slot in palette:
            del faces[slot,physical]
            faces[palette[slot],physical].extend(v)


def model(role,kind):
    m = kit.studio()
    f = finish(m,kind)
    width,depth,top = BAYS[role]
    if role == 'garden':
        planter(m.moved(0.,.565),f,2.676,.86,.615)
    elif role == 'art':
        art.piece(m,f)
    else:
        if role=='coffee':
            streetlife.dining.coffee(m,chairs=COFFEE)
        else:
            streetlife.BUILDERS[role](m)
        _dress(m,f)
        if role in ('coffee','bench'):
            shade(m,f,depth,width,top)
        elif role=='supper':
            wind_sail(m,f,width,depth)
        else:
            p = m.moved(.818,.561)
            shoe(p,f,0.)
            p.box(0.,0.,.583,.118,.175,1.135,f.center,cut=.032)
            p.box(0.,0.,1.144,.173,.207,.303,f.shell,cut=.028)
            p.solid(0.,0.,.659,.143,.175,1.318,cut=.051)
            p.box(0.,0.,1.227,.185,.219,.042,f.light,cut=.051)
    return m


def export(folder, parts):
    from .seats import proof
    for name,(role,kind) in sorted(parts.items()):
        m = model(role,kind)
        proof(m,role)
        record = kit.export(m,name,folder)
        w,d,h = BAYS[role]
        for prefix in ('','collision_'):
            lo,hi = record[prefix+'bounds_min'],record[prefix+'bounds_max']
            if not (-.5*w <= lo[0] <= hi[0] <= .5*w and -.151 <= lo[1] <= hi[1] <= d
                    and -.15 <= lo[2] < .003 and .4 < hi[2] <= h):
                raise ValueError(('Terrace envelope',name,lo,hi))
        if m.lights or not record['collision_triangles']:
            raise ValueError(('Invalid terrace geometry',name))
        yield record
