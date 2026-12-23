"""Roof fittings shared by the market halls, small workshops and apartments."""
from __future__ import annotations

from math import ceil, cos, radians, sin

from ..urban_blocks.fabrication import GRATE
from .roofscape import SIZES


def cradle(m, w, d, trim):
    """Shear beams, rain troughs, walkable perimeter and two insulated bus lines."""
    for side in (-1, 1):
        for k in (-.38, 0., .38):
            m.box(w*k, side*(d*.5-.52), .075, .51, .68, .15, m.tire, cut=.07)
        m.box(0., side*(d*.5-.52), .145, w-.20, .27, .17, m.steel)
    m.box(0., 0., .228, w-.08, d-.08, .125, m.graphite, cut=.17)
    m.solid(0., 0., .144, w-.08, d-.08, .289, cut=.17)
    n = ceil(w/2.5)
    for side in (-1, 1):
        p = m.moved(yaw=90.+90.*side)
        for k in range(n):
            x = (k-(n-1)*.5)*(w-.32)/n
            p.box(x, d*.5-.36, .304, (w-.32)/n-.034, .51, .035, GRATE)
        p.box(0., d*.5-.09, .316, w-.40, .067, .115, trim)
        p.box(w*.5-.12, 0., .332, .127, d-.56, .15, m.armour)
        for k in (-1., 1.):
            p.box(k*(w*.5-.48), d*.5-.24, .364, .47, .122, .075, m.orange)
    for k in (-1, 1):
        y = (-d*.5+.68)+.104*k
        m.beam((-w*.5+.45,y,.421), (w*.5-.45,y,.421), .166, m.bronze if k<0 else m.steel, n=8)
        for i in range(n+1):
            x = (w-.96)*(i/n-.5)
            m.box(x,y,.407,.095,.214,.23,m.graphite,cut=.029)
    return m.moved(z=.29)


def turbine(m, r, direction):
    m.drum(0., 0., .395, r, r, .80, m.graphite, 24, True)
    m.ring(0., 0., .23, r+.046, r+.046, .112, .31, m.hull, 24)
    m.drum(0.,0.,.805,r-.041,r-.041,.024,m.black,24)
    m.ring(0.,0.,.68,r+.056,r+.056,.102,.50,m.slate,24)
    m.ring(0.,0.,.92,r+.095,r+.095,.201,.132,m.steel,24)
    m.ring(0.,0.,.95,r-.093,r-.093,.04,.046,m.jade,24)
    for i in range(12):
        q = m.moved(yaw=i*30.,side=direction)
        q.beam((r*.14,-r*.04,.903),(r*.78,r*.22,.86),.15*r,m.armour,.064)
        q.beam((r*.38,r*.014,.9),(r*.77,r*.14,.882),.046*r,m.hull,.026)
    m.drum(0.,0.,.902,r*.26,r*.26,.183,m.bronze,12)
    for i in range(3):
        p = m.moved(yaw=i*120.)
        p.box(.52*r,0.,1.044,.99*r,.073,.10,m.graphite)
        p.box(.93*r,0.,1.057,.274,.141,.133,m.orange,cut=.022)
    m.drum(0.,0.,1.064,.19*r,.19*r,.107,m.steel,12)


def radiator(m, size, w, d):
    nx = 2 if size<2 else 3
    ny = 1 if not size else 2
    r = min((d-1.54)/ny, (w-1.67)/nx)*.439
    for i in range(nx):
        x = ((w-1.48)/nx)*(i-(nx-1)*.5)-.33
        for j in range(ny):
            y = ((d-1.48)/ny)*(j-(ny-1)*.5)+.084
            turbine(m.moved(x,y), r, 1 if (i+j)%2 else -1)
    p = m.moved(w*.5-.646,.07)
    p.box(0.,0.,.69,.694,d-1.72,1.38,m.hull,True,cut=.102)
    p.box(0.,0.,1.375,.761,d-1.61,.094,m.graphite,cut=.081)
    for j in range(ceil((d-1.9)/.17)):
        p.box(0.,-(d-2.)*.5+j*.17,1.443,.57,.061,.057,m.steel)
    for i in (-1,1):
        y = i*(d*.5-1.15)
        p.box(0., y,1.458,.78,.11,.063,m.orange)


def collector(m, size, w, d):
    """Tilting photovoltaic leaves above linked hydraulic jack pairs."""
    nx, ny = (3+size, 2+size)
    bay, reach = (w-.82)/nx, (d-1.58)/ny
    a = radians(22.)
    length = reach/cos(a)-.088
    edge = length*.5*sin(a)
    for j in range(ny):
        y = (j-(ny-1)*.5)*reach+.09
        z = edge+.37
        m.beam((.26-w*.5, y, z-.124),(w*.5-.26,y,z-.124),.196,m.steel,n=10)
        for i in range(nx):
            x = (i-(nx-1)*.5)*bay
            p = m.moved(x,y)
            for side in (-1, 1):
                dy = side*reach*.29
                p.beam((-.13,dy,.005),(0.,dy,z+side*edge*.53-.078),.132,m.armour)
                p.box(-.13,dy,.095,.35,.24,.17,m.graphite)
            q = p.moved(z=z).pitched(22.)
            q.box(0.,0.,-.04,bay-.052,length,.095,m.steel,True,cut=.035)
            q.box(0.,0.,.025,bay-.15,length-.102,.043,m.cobalt)
            for stripe in range(4):
                q.box((stripe-1.5)*(bay-.13)/4,0.,.055,(bay-.13)/4-.037,length-.152,.031,m.pane)
            q.box(0.,0.,.074,bay-.112,.035,.028,m.bronze)
            for side in (-1,1):
                q.box(side*(bay*.5-.046),0.,.015,.039,length-.056,.097,m.graphite)


def lantern(m, size, w, d):
    """Vaulted light wells with raised seams, ventilated ends and a spine."""
    n = 1+size
    bay = (d-1.63)/n
    count = ceil((w-.95)/2.13)
    for j in range(n):
        p = m.moved(y=(j-(n-1)*.5)*bay+.091)
        p.box(0.,0.,.177,w-.75,bay-.11,.366,m.slate,True,cut=.074)
        # Two sealed sloping skins. Give the player the same slope as the mesh.
        span = bay*.5-.078
        a = radians(32.)
        depth = span/cos(a)
        top = .43+depth*sin(a)
        for side in (-1,1):
            q = p.moved(y=span*side*.5,z=(.43+top)*.5).pitched(-32.*side)
            q.box(0.,0.,0.,w-.82,depth,.137,m.graphite,True)
            for i in range(count):
                x = (i-(count-1)*.5)*(w-.94)/count
                q.box(x,0.,.075,(w-.94)/count-.071,depth-.072,.047,m.pane)
                q.box(x,.131*side,.111,(w-.94)/count,.054,.037,m.brass)
            for i in range(count+1):
                q.box((i/count-.5)*(w-.94),0.,.119,.099,depth+.032,.114,m.hull)
        p.box(0.,0.,top+.122,w-.68,.205,.21,m.bronze,cut=.053)
        for side in (-1, 1):
            cap = p.moved(x=side*(w-.85)*.5)
            # Full triangular end returns, with the louvres bolted to them.
            outline = [(-span,.344),(span,.344),(0.,top+.053)]
            cap.loft([[(u,y,z) for y,z in outline] for u in (-.073,.073)],m.hull,True)
            for i in range(4):
                cap.box(.081*side,0.,.46+i*(top-.44)*.203,.053,span*(1.38-i*.319),.076,m.graphite)
            cap.box(0.,0.,top+.143,.192,.252,.251,m.armour)


def build(m, style, size):
    w, d = SIZES[size]
    p = cradle(m,w,d,m.bronze if style == 'lantern' else m.cobalt)
    {'collector':collector, 'lantern':lantern, 'radiator':radiator}[style](p,size,w,d)
