"""Through-wall intake bells, folded shades and branching civic tracery.

One frame per measured uninterrupted patch. X runs along the face, Y up
the host (which may lean), Z towards the street. Diffusers use existing
emissive materials. No lighting actors, windows, doors or lettering.
"""
from __future__ import annotations

from .relief import cassette, louvers, rib


def bell(q,r,metal):
    """Recessed radial impeller under a spun, double-lipped intake."""
    q.drum(0.,0.,.052,r,r,.116,q.tire,20)
    q.drum(0.,0.,.112,.978*r,.978*r,.228,-1,12,True)
    q.lathe([(.067,r),(.147,r),(.216,r-.045),(.235,.893*r),(.16,.854*r),
             (.105,.82*r)],metal,n=24,caps=False)
    q.lathe([(.194,.851*r),(.229,.888*r),(.231,.871*r),(.188,.831*r)],q.bronze,24,False)
    q.drum(0.,0.,.122,.815*r,.815*r,.039,q.black,20)
    for i in range(10):
        a = q.moved(yaw=i*36)
        # Swept vanes pitch in the depth of the housing.
        profile = [(x*r,y*r) for x,y in ((.12,-.11),(.54,-.076),(.802,.036),
                                         (.733,.259),(.551,.127),(.129,.014))]
        a.loft([[(x,y,.158+z+.093*y/r) for x,y in profile] for z in (-.014,.014)],q.slate)
        a.drum(.942*r,0.,.229,.025,.025,.027,q.graphite,6)
    q.lathe([(.116,.224*r),(.223,.22*r),(.255,.171*r)],q.graphite,12)
    q.drum(0.,0.,.259,.081*r,.081*r,.019,q.bronze,10)


def feed(p,w,h,k):
    """Asymmetric service risers, low extract banks and overhead intakes."""
    q = p.moved(side=-1 if k%2 else 1)
    metal = (q.armour,q.slate,q.weathered)[k%3]
    light = (p.honey,p.arc,p.warm)[k%3]
    # Bundled feeds turn into the slot under the overhanging header.
    x = -.391*w
    a = q.moved(x)
    a.box(0.,.48*h,.038,.168*w,.877*h,.089,q.graphite)
    a.solid(0.,.48*h,.109,.162*w,.873*h,.232)
    diam = min(.145,.038*w)
    for i in (-1,0,1):
        t = .05*w*i
        y = .851*h-.167*i
        a.cable([(t,.115*h,.15),(t,y-.236,.15),(t+.026,y-.11,.15),
                 (t+.129,y-.015,.15),(t+.194,y,.15),(.39*w,y,.15),
                 (.423*w,y,.118),(.434*w,y,.085)],diam,
                q.bronze if not i else q.steel,n=7)
    for y in (.11,.303,.617):
        a.box(0.,y*h,.113,.194*w,.164,.233,q.tire,cut=.037)
        a.box(0.,y*h,.232,.155*w,.073,.035,metal)
    # Carrier in the pipe bundle's return pocket, behind the sill.
    q.box(.054*w,.858*h,.106,.229*w,.65,.224,q.graphite,True,cut=.096)
    q.box(.054*w,.858*h,.209,.208*w,.437,.091,metal,cut=.069)
    q.box(.044*w,.853*h,.258,.108*w,.039,.023,light)
    q.box(0.,.954*h,.108,.972*w,.058*h,.228,metal,True,cut=.076)
    q.box(.185*w,.931*h,.216,.526*w,.085,.101,q.tire)
    q.box(.178*w,.925*h,.261,.301*w,.024,.026,light)
    low = min(1.86,.255*h)
    b = q.moved(.092*w,.107+low*.5)
    b.solid(0.,0.,.082,.718*w,low,.172,cut=.066)
    if k%3==1 and w>4.:
        cassette(b.moved(x=-.226*w),.268*w,low,metal,light,k)
        louvers(b.moved(x=.142*w),.427*w,low,light)
    else:
        louvers(b,.718*w,low,light)
    q.box(.092*w,.084,.075,.748*w,.138,.166,metal,True,cut=.059)
    bottom, top = low+.25,.824*h-.279
    height = top-bottom
    if height < .48:
        return
    # A tall intake sits between tapering pressure rails. In shallower
    # spaces use a removable grille or a pair of smaller fan housings.
    centre = q.moved(.092*w,(top+bottom)*.5)
    for side in (-1,1):
        u = side*.354*w
        rib(centre, [(-.497*height,u,.075*w,.136),(-.296*height,u,.043*w,.235),
                     (.279*height,u,.043*w,.235),(.496*height,u,.075*w,.103)],
            metal,solid=True)
        centre.box(u,.093*height,.232,.044,.255*height,.023,q.bronze)
    if height<1.41 or k%4==1:
        sections = max(1,round(height/2.46))
        for i in range(sections):
            y = ((i+.5)/sections-.5)*height
            a = centre.moved(y=y)
            rise = height/sections-.117
            a.solid(0.,0.,.084,.574*w,rise,.174)
            louvers(a,.574*w,rise,light,False)
        return
    radius = min(.297*w,height*.457)
    a = centre.moved(y=.123*height if height>1.29*w else 0.)
    if height<.482*w:
        for side in (-1,1):
            bell(a.moved(.15*w*side),min(w*.139,radius),metal)
        return
    bell(a,radius,metal)
    if height>1.29*w:
        q = centre.moved(y=-.313*height)
        louvers(q,.531*w,.236*height,light,False)
        q.solid(0.,0.,.082,.531*w,.236*height,.173)


def fin(p,w,h,k):
    """A folded brise-soleil. Change depth, position and length of the leaves."""
    q = p.moved(side=1 if k%2 else -1)
    metal = (q.steel,q.hull,q.armour)[k%3]
    light = q.honey if k%3 else q.arc
    top = h*.925
    bottom = .221*h if k%4 else .298*h
    q.box(0.,top,.065,.975*w,.245,.144,q.graphite,True,cut=.051)
    q.box(0.,top+.04,.146,.925*w,.125,.082,metal)
    q.box(.056*w,bottom-.02,.051,.856*w,.143,.116,q.bronze,True)
    n = max(5,round(w/.576))
    step = .891*w/n
    for i in range(n):
        t = (i+.5)/n
        x = (t-.5)*.891*w
        a = q.moved(x)
        rise = (top-bottom)
        low = bottom+rise*(.055+.176*(1-t)**2+.066*((i+k)%3))
        high = top+(.014*h if i%2 else 0.)
        depth = .181+.023*((i+k)%4)
        u = step*(.35 if i%3 else .615)
        rib(a,[(low,0.,u*.51,.066),(low+.077*rise,0.,u*.89,depth),
               (high-.119*rise,0.,u,depth),(high,.14*u,u,.114)],
            q.slate if i%3==k%3 else metal)
        a.solid(0.,(low+high)*.5,(depth-.005)*.5,u,high-low,depth+.005)
        a.box(.29*u,(low+high)*.5,depth-.023,.071,(high-low)*.712,.068,q.bronze)
        if i%4==k%4:
            a.box(.29*u,low+.36*(high-low),depth+.012,.029,.327*(high-low),.022,light)
    # A solid return keeps the removable lower covers on one course.
    y = bottom*.486
    q.box(0.,y,.029,.969*w,y*1.88,.069,q.graphite,True)
    for i in range(3):
        a = q.moved((i-1)*.31*w,y)
        if i==k%3:
            a.solid(0.,0.,.105,.296*w,y*1.52,.211)
            louvers(a.moved(z=.052),.296*w,y*1.52,light,False)
        else:
            a.box(0.,0.,.089,.296*w,y*1.52,.103,metal,True,cut=.081)
            a.box(0.,-.36*y,.14,.217*w,.069,.043,q.graphite)


def bearing(q,profile,metal,light):
    """A tapering strut with an inset polished rail and sheltered light."""
    rib(q,profile,q.graphite)
    rib(q,[(y,x,u*.68,d+.023) for y,x,u,d in profile],metal,.028)
    rib(q,[(y,x,u*.13,d+.043) for y,x,u,d in profile],q.bronze,.082)
    for t,v in zip(profile[1:3],profile[2:4]):
        q.beam((t[1],t[0],t[3]+.048),(v[1],v[0],v[3]+.048),.028,light,.016)
    # Coarser collision still follows the bend. Nothing spans the spaces
    # between stems, which remain the original wall.
    q.loft([[(x+u*t,y,z) for t,z in ((-.5,-.006),(-.5,.226),(.5,.226),(.5,-.006))]
            for y,x,u,d in profile[::2]],-1,True)


def crown(q,w,h,metal,signal):
    q.box(0.,.937*h,.055,.985*w,.112*h,.119,q.graphite,True,cut=.07)
    q.box(0.,.962*h,.159,.954*w,.066*h,.127,metal,True,cut=.052)
    q.box(0.,.925*h,.206,.936*w,.044,.065,q.bronze)
    for side in (-1,1):
        q.box(side*.189*w,.891*h,.121,.216*w,.085,.103,q.tire)
        q.box(side*.189*w,.886*h,.172,.168*w,.037,.021,signal)


def branch(p,w,h,k,greenhouse):
    """Modular stonework over a ventilated skirting, with branching bearings.

    Tall bays carry paired outside piers. Narrow bands carry a clerestory
    screen instead. The botanical version has a central branching trunk.
    """
    if not greenhouse and w>2.3*h:
        fin(p,w,h,k)
        return
    metal = p.cobalt if greenhouse else (p.hull,p.steel,p.armour)[k%3]
    light = p.jade if greenhouse else p.honey
    q = p.moved(side=1 if k%2 else -1)
    crown(q,w,h,metal,light)
    # Flush plinth, capstone and the grilles at the base of each bay.
    low = min(1.52,h*.227)
    q.box(0.,.513*low,.028,.983*w,.971*low,.071,q.graphite,True)
    q.box(0.,low,.142,.977*w,.164,.266,metal,True,cut=.051)
    q.box(0.,low-.057,.267,.917*w,.041,.026,p.bronze)
    q.box(0.,.088,.074,.958*w,.147,.155,q.slate,True)
    inside = .84 if greenhouse else (.376,.664,.494)[k%3]
    q.solid(0.,.515*low,.104,w*inside,low*.742,.208)
    louvers(q.moved(y=.515*low,z=.043),w*inside,low*.742,light,False)
    y0 = low+.037
    for side in (-1,1):
        a = q.moved(side=side)
        if not greenhouse:
            # A service cover sits between the plinth grille and the pier.
            x = (.25+.25*inside)*w
            wid = w*(.46-.5*inside)
            a.box(x,.515*low,.098,wid,.72*low,.106,metal,True,cut=.064)
            a.box(x,.515*low,.148,.48*wid,.071,.026,q.bronze)
        # Spring from the base into the cornice. In the tall centre bays
        # add vertical ceramic blades that continue the upper window rhythm.
        tail = .072 if greenhouse else .389
        head = .395 if greenhouse else (.216,.248,.091)[k%3]
        section = [(0.,0.,.115,.138),(.076,.017,.113,.204),(.391,.056,.067,.189),
                   (.651,.143,.063,.168),(.815,.341,.067,.17),
                   (.927,.666,.091,.196),(1.,1.,.123,.175)]
        profile = [(y0+u*(.937*h-y0),w*(tail+(head-tail)*t),w*v,d) for u,t,v,d in section]
        bearing(a,profile,metal,light)
        if greenhouse:
            for j in (1,2):
                profile = [(y0+u*(h*(.91-j*.155)-y0),w*(.081+.065*j+.192*t),
                            w*v*.527,d*.87) for u,t,v,d in section]
                bearing(a,profile,q.bronze,q.jade)
        else:
            count = 3 if k%2 else 5
            for j in range(count):
                x = w*.271*(j+.595)/count
                top = (.608+.158*(1.-j/count))*h
                bottom = y0+.038*h
                width = w*.123/count
                a.box(x,(top+bottom)*.5,.063,width,top-bottom,.137,metal,True)
                a.box(x,top-.165*h,.127,width*.325,.24*h,.031,q.bronze)


def build(p,bay):
    args = p,bay.span,bay.rise,bay.phase
    if bay.style=='feed':
        feed(*args)
    elif bay.style=='fin':
        fin(*args)
    else:
        branch(*args,greenhouse=bay.style=='frond')
