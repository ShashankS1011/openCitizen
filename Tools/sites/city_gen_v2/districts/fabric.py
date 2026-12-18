"""Street and district-scale choices that precede the design of an individual lot."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import exp, hypot, sqrt

from scipy.spatial import cKDTree

from ..quarters.wards import field,unit


@dataclass(frozen=True)
class Facing:
    a:int
    start:int
    b:int
    end:int
    distance:float
    offset:float
    slope:float
    rank:float


def facing(rows):
    """Pair compatible approaches across a street, never two visits to one gate.

    This describes possible sightlines between neighbouring blocks, not a
    collision-tested walk. Grade and directional checks use the pavement end
    of each stair. Busy roads still need an actual marked crossing.
    """
    gates=[]
    near=set()
    for bid,r in sorted(rows.items()):
        gates.extend((bid,*p) for p in r['entries'] if p[-1])
        near.update((min(bid,j),max(bid,j)) for j,d,_ in r['adjacent'])
    if not gates:
        return []
    points=[(p[2],p[3]) for p in gates]
    tree=cKDTree(points)
    options=[]
    for i,j in tree.query_pairs(59.):
        a,k,x,y,z,u,v,c,_=gates[i]
        b,l,h,g,r,s,t,f,_=gates[j]
        if a==b or (a,b)not in near or (u*s+v*t)>-.65:
            continue
        dx,dy=h-x,g-y
        d=hypot(dx,dy)
        if d<3.5:
            continue
        d1=-dx*u-dy*v
        d2=dx*s+dy*t
        if min(d1,d2)<7 or min(d1,d2)<.52*d:
            continue
        skew=(abs(dx*v-dy*u)+abs(dx*t-dy*s))*.5
        slope=abs(r-z)/d
        if slope>.18 or skew>26.:
            continue
        w=1/(1+d*.018+skew*.045+slope*2.8+min(c+f,90.)*.006)
        p=Facing(a,k,b,l,round(d,3),round(skew,3),round(slope,4),round(w,5))
        options.append((-p.rank,a,k,b,l,p))
    matched=[]
    claimed=set()
    for _,a,k,b,l,p in sorted(options):
        if (a,k) in claimed or (b,l) in claimed:continue
        claimed.update(((a,k),(b,l)))
        matched.append(p)
    return matched



@dataclass(frozen=True)
class Type:
    label:str
    footprint:tuple[float,float] # range before retained property
    sky:float                  # minimum share open vertically
    storeys:int                # maximum public levels
    threshold:float            # outer room width at a public entrance
    garden:float               # planting share of the open room edge
    colour:str


FORMS={
    'edge':     Type('Protected edge',(.00,.00),.96,1,3.,.24,'#414e5b'),
    'water':    Type('Waterfront walk',(.07,.24),.72,1,6.,.39,'#44c6c3'),
    'park':     Type('Terrace garden',(.06,.21),.74,1,5.,.76,'#7cc290'),
    'plaza':    Type('Public square',(.13,.29),.64,2,7.,.36,'#bcd18b'),
    'yard':     Type('Working yard',(.20,.38),.53,2,8.,.10,'#dfbb79'),
    'court':    Type('Shared courtyard',(.32,.46),.43,2,5.4,.46,'#d48f67'),
    'row':      Type('Street frontage',(.40,.54),.38,2,4.3,.22,'#b96667'),
    'arcade':   Type('Covered street',(.46,.61),.26,3,3.7,.21,'#9574aa'),
    'stack':    Type('Multi-level centre',(.53,.68),.14,4,4.2,.13,'#627ec6')
}

# Fraction of the *area* in each district to seek for the most open sites.
# A large public park can serve a neighbourhood of small houses.
OPEN={
    'east_foundry':.16,'maritime_harbor':.21,'hillside_oldtown':.24,
    'grand_starport':.15,'midtown_residential':.23,'capitol_civic':.29,
    'neon_underworld':.135
}

# Art direction is allowed on specific sites without changing the generator.
# These include the existing station forecourt, museum and industrial shore.
HERO={
    113:'stack',701:'stack',729:'plaza',43:'water',111:'park',112:'water',
    909:'yard',908:'court',689:'plaza',702:'park',703:'court',
}

PUBLIC={'park','plaza','water'}
LARGE={'arcade','stack'}


def limit(value,lo=0.,hi=1.):
    return max(lo,min(value,hi))


def quality(b):
    """Open spaces need light, room for a gathering, and a way to get there."""
    area=b['area']
    live=len([p for p in b['entries'] if p[-1]])
    enough=limit((b['diameter']-9)/30)
    busy=limit((live-.8)/4)
    quay=limit(1-b['shore']/65)*limit(b['coast']/90)
    civic=exp(-b['hub']/166)
    activity=.36*busy+.32*limit(b['doors']/3)+.32*civic
    gaps=limit(b['reach']/area*1.25)
    room=limit(1-b['fixed']/area*1.95)
    sky=1.-limit(b['rail']/area*1.76)
    return .20*enough+.14*activity+.12*gaps+.18*room+.13*sky+.47*quay+.09*limit(area/7000)


def is_site(b):
    # Tiny islands, traffic medians and unapproachable sites do not earn
    # credit as public squares. They can still support verge detailing.
    return (b['area']>=420 and b['reach']>=106 and b['low']>35
            and any(p[-1] for p in b['entries']))


def _outdoor(b):
    if b['shore']<=47 and b['coast']>40 and b['fixed']<.26*b['area']:
        return 'water'
    if (len(b['entries'])>=5 and b['avenue']>=15 and b['doors']>=1
            or b['hub']<=145 or b['trade'] in ('spark','after','council','bourse')):
        return 'plaza'
    return 'park' if b['fixed']<=.21*b['area'] else 'plaza'


def greens(rows, pins):
    """Set the open-space network first. Then orient neighbouring frontages."""
    chosen={i:k for i,k in pins.items() if i in rows and k in PUBLIC}
    for district,ratio in OPEN.items():
        here=[b for b in rows.values() if b['zone']==district and is_site(b)]
        total=sum(b['area'] for b in here)
        goal=ratio*total
        pool=[b for b in here if b['bid'] not in pins and b['reach']>=390
              and b['fixed']<.28*b['area'] and b['diameter']>=12.]
        selected=[b for b in here if b['bid'] in chosen]
        reserved=sum(b['area'] for b in selected)
        while reserved<goal and pool:
            best=None
            for b in pool:
                # Short runs of quay landscape may follow the sea. In the
                # interior share a square among several neighbouring lots.
                on_water=b['shore']<45
                dx,dy=b['centre']
                spacing=155. if on_water else 258.
                nearest=min((hypot(dx-u,dy-v) for u,v in
                           (p['centre'] for p in selected)),default=1.e4)
                score=quality(b)-.40*limit(1.-nearest/spacing)
                if any(j in chosen and w>29. for j,_,w in b['adjacent']) and not on_water:
                    score-=.19
                score+=.045*field(dx,dy,366.,'outdoor')
                score-=.1*limit((reserved+b['area']-goal)/max(2800.,goal*.12))
                rank=(round(score,5),-b['bid'])
                if best is None or rank>best[0]:
                    best=rank,b
            b=best[1]
            chosen[b['bid']]=_outdoor(b)
            pool.remove(b)
            selected.append(b)
            reserved+=b['area']
    return chosen


def dominant(b,rows,public):
    """Organise frontages as neighbours of an open space or a major street."""
    best=None
    for j,d,w in b['adjacent']:
        if j not in rows:
            continue
        other=rows[j]
        attraction=(1.78 if j in public else 1.)+.19*limit(other['doors']/3)
        weight=attraction*sqrt(min(140.,w))/(.6+d/35)*exp(-abs(other['z']-b['z'])/11.)
        rank=round(weight,6),-j
        if best is None or rank>best[0]:
            best=rank,j
    return best[1] if best else None


def density(b,pulls):
    x,y=b['centre']
    # Multiple adjacent plots share the same longer-range change in height.
    market=field(x,y,530.,'market')*.66+field(x,y,250.,'timber')*.34
    crowd=limit(len(b['entries'])/6)
    civic=exp(-b['hub']/280.)
    height=limit((b['high']+b['fixed'])/b['area']*1.3)
    base={'capitol_civic':.07, 'neon_underworld':.18, 'hillside_oldtown':.06,
          'grand_starport':-.055,'east_foundry':-.02,'midtown_residential':.13,
          'maritime_harbor':-.02}[b['zone']]
    return limit(base + .43*market+.12*height+.14*civic+.11*crowd+
                 .175*limit(pulls/2)+.116*unit('density',b['bid']))


def compose(items, pins=None):
    """Return a reproducible urban brief for each surveyed block.

    These are design targets. Realised building cover and continuous street
    segments are only measured after siting and building the architecture.
    """
    items=list(items)
    rows={b['bid']:b for b in items}
    if len(rows)!=len(items):
        raise ValueError('Duplicate block')
    pins=HERO if pins is None else pins
    public=greens(rows,pins)
    views=facing(rows)
    faces=defaultdict(list)
    for v in views:
        faces[v.a].append((v.start,v.b,v.end))
        faces[v.b].append((v.end,v.a,v.start))
    plan={}
    for k,b in sorted(rows.items()):
        frontage=dominant(b,rows,public)
        perks=sum(1 for j,_,w in b['adjacent'] if j in public and w>15)
        d=density(b,perks)
        plant=b['trade'] in ('works','kiln','hangar','freight','pier','tackle')
        if not is_site(b):
            style='edge'
        elif k in pins:
            style=pins[k]
        elif k in public:
            style=public[k]
        elif plant and d<.461 and b['fixed']<.41*b['area']:
            style='yard'
        elif d>.722 and b['area']>2900 and b['low']>1200 and len(b['entries'])>=2:
            style='stack'
        elif d>.602 or b['fixed']>.49*b['area']:
            style='arcade'
        elif d>.499 or b['diameter']<16.:
            style='row'
        else:
            style='court'
        intent=FORMS[style]
        x,y=b['centre']
        # Keep minimum density bounded by the retained buildings. Do not
        # promise any specified share of the sky through an existing tower.
        scale=.35*field(x,y,215.,'intensity')+.42*unit('intensity',k)+.23*d
        a,c=intent.footprint
        share=a+scale*(c-a)
        floor=b['fixed']/b['area']
        target=max(floor,min(share,(b['fixed']+.89*b['low'])/b['area']))
        height=min(intent.storeys,1+int(b['low']>180)+int(b['low']>600)+int(b['low']>1000))
        if k==701:height=min(3,height)
        if b['area']<850:height=1
        if style=='edge':height=0
        # A protected guideway can shade a whole plaza. Keep this a
        # conservative target until actual roof and canopy silhouettes exist.
        sky=max(0.,min(intent.sky,1.-target-b['rail']/b['area']))
        plan[k]=dict(form=style,front=frontage,opposite=sorted(faces[k]),
                     target=round(target,4),sky=round(sky,4),levels=height,
                     edge_width=intent.threshold,green=intent.garden,
                     intensity=round(d,4),directed=k in pins)
    return plan,views

