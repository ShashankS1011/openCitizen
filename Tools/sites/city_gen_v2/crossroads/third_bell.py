"""Third Bell. A hot bowl hangs over the corner, with steam as the armature.

The lower lip clears a standing person. The back and front letters are
cast separately. All measurements are in the existing tea room frame.
"""
from __future__ import annotations

import math

from .. import quiet_signs
from .channels import cubic, legend, ribbon

X,Y = 7.939,-2.237
LIP = 2.359
STACK = (("t",3.366), ("e",2.944), ("a",2.523))


def _cup(g):
    """A shallow turned bowl. The hollow rim is where both stems start."""
    shape=((.0,.186),(-.034,.193),(-.065,.154),(-.097,.099),
           (-.108,.087),(-.119,.099),(-.133,.099))
    for (h,a),(l,b) in zip(shape,shape[1:]):
        material=g.red if -.10<h<-.03 else g.brass
        rows=[]
        for z,r in ((l,b),(h,a)):
            rows.append([(r*math.cos(i*math.tau/24),r*.683*math.sin(i*math.tau/24),z)
                         for i in range(24)])
        g.loft(rows,material,False,False)
    g.drum(.0,.0,-.012,.186,.128,.029,g.bronze,24)
    g.drum(.0,.0,.002,.165,.109,.012,g.warm,24)
    g.drum(.0,.0,-.136,.101,.068,.012,g.bronze,24)
    g.ring(.0,.0,-.013,.205,.142,.019,.027,g.brass,24)
    g.ring(.0,.0,-.038,.194,.131,.017,.024,g.warm,24)
    # The folded cup handles pick up the two steam traces.
    for side in (-1.,1.):
        q=g.moved(side=side).elevation()
        path=cubic((.172,-.012),(.328,.046),(.282,-.11),(.115,-.089),12)
        ribbon(q,path,.034,.031,g.brass)


def _steam(g):
    # Follow one left and one right stroke. Neither is a frame edge.
    rows=(
        (cubic((-.117,-.037),(-.593,.152),(-.207,.464),(-.343,.828))+
         cubic((-.343,.828),(-.463,1.116),(-.171,1.194),(.0,1.264))[1:]),
        (cubic((.103,-.044),(.294,.011),(.376,.232),(.289,.588))+
         cubic((.289,.588),(.149,.947),(.475,1.127),(.0,1.264))[1:])
    )
    for line in rows:
        ribbon(g,line,.067,.147,g.red)
        for side in (-1.,1.):
            ribbon(g,line,.017,.019,g.brass,.08*side)
    for z,width in ((.156,.604),(.569,.639),(.989,.718)):
        g.box(-.021,z,.0,width,.037,.052,g.bronze)
    g.box(.0,1.261,.0,.116,.082,.138,g.brass,cut=.017)
    # A curled lip and two rolled leaves form the lower turn.
    for side in (-1.,1.):
        q=g.moved(side=side)
        tip=cubic((.174,-.035),(.31,-.061),(.418,.045),(.394,.164),10)
        ribbon(q,tip,.041,.065,g.red,taper=lambda t:1.17-.661*t)
        tip=cubic((.297,.0),(.377,.011),(.457,.05),(.466,.142),8)
        ribbon(q,tip,.02,.039,g.brass)
    # Leaf veins sprout at the foot and at the rolled crest.
    for side in (-1.,1.):
        end=g.moved(side=side)
        path=cubic((.061,1.249),(.265,1.327),(.436,1.236),(.414,1.055))
        ribbon(end,path,.024,.081,g.brass)


def _tasting(bar):
    # The letter channels fit inside both front posts seen from the
    # service lane, where the old fascia lost part of the final word.
    bar.box(.0,-.167,3.336,2.664,.178,.073,bar.wood,cut=.012)
    for d in (-.091,.091):
        bar.box(.0,-.247,3.354+d,2.653,.064,.024,bar.bronze)
        for x in (-1.201,-.687,.0,.687,1.201):
            bar.box(x,-.188,3.354+d,.038,.203,.041,bar.brass)
    legend(bar.elevation(.0,-.267,3.354),"THIRD BELL TEA",2.619,.314,.088,bar.warm)
    for side in (-1.,1.):
        q=bar.moved(side=side)
        # Hot brass whorls continue over the narrow window shoulders.
        q.box(1.944,-.172,3.342,.124,.143,.198,bar.bronze)
        q.box(2.511,-.172,3.342,.12,.143,.133,bar.bronze)
        p=q.elevation(1.887,-.249,3.341)
        stem=cubic((-.359,-.018),(-.142,.231),(.441,.091),(.92,-.051),13)
        ribbon(p,stem,.026,.042,bar.brass)
        for i in range(3):
            s=p.moved(.064+i*.197,.064-i*.021,.01,yaw=13.-i*9.)
            line=cubic((.0,.0),(.018,-.21),(.162,-.24),(.215,-.211),7)
            ribbon(s,line,.076,.036,bar.red,taper=lambda t:1.1-.793*t)


def exchange(m):
    _tasting(m)
    # Fitted bracket against the corner post, plus a separate support
    # under the walnut ceiling. The return is inboard of the rain chain.
    m.box(8.497,-1.654,3.409,.103,.139,.394,m.bronze,cut=.031)
    m.box(8.487,-1.647,3.566,.125,.158,.061,m.brass,cut=.017)
    m.beam((8.492,-1.642,3.557),(X,-1.642,3.557),.082,m.bronze)
    m.beam((8.492,-1.652,3.249),(X,-1.652,3.569),.06,m.brass)
    m.box(X,-1.912,3.556,.096,.663,.071,m.bronze,cut=.016)
    m.box(X,-1.657,3.685,.105,.13,.228,m.brass,cut=.021)
    # A folded crook sits below the fixed purlin in the secondary kit.
    m.box(X,Y,3.611,.086,.132,.086,m.bronze,cut=.018)
    g=m.moved(X,Y,LIP,yaw=90.)
    _cup(g)
    _steam(g.elevation())
    for side in (-1.,1.):
        for key,z in STACK:
            q=m.moved(X,Y,z,yaw=side*90.)
            e=q.elevation(.0,-.021)
            if key=="e":
                # The bowl sits where the three hangers meet the loop.
                e.drum(.0,.0,.027,.074,.074,.062,m.brass,20)
                quiet_signs.roundel(q.elevation(.0,-.076),"broth",.176,.038,m.bronze,m.brass,m.warm)
                continue
            # A small lit bead on a brass collar.
            e.drum(.0,.0,.036,.052,.052,.072,m.brass,16)
            e.drum(.0,.0,.079,.034,.034,.03,m.warm,16)


def fittings(m):
    # Anchor the first end of the existing canopy cord to the eave.
    m.box(8.025,-2.127,3.975,.061,.084,.289,m.bronze,cut=.01)
    m.drum(8.025,-2.127,4.097,.052,.052,.049,m.brass,12)
    # Turned hanger pin and two faces on the lower stem.
    m.drum(X,Y,3.657,.083,.083,.062,m.brass,16)
    m.drum(X,Y,3.701,.064,.064,.038,m.bronze,16)
    for side in (-1.,1.):
        q=m.moved(X,Y,3.624,yaw=side*90.).elevation()
        q.drum(.0,.0,.078,.04,.04,.034,m.bronze,12)
        q.drum(.0,.0,.103,.028,.028,.019,m.warm,12)
        # Secured blade ferrules are visible from the lane and its return.
        g=q
        for u,v in ((-.291,-.696),(.292,-.696)):
            if side>0:
                g.drum(u,v,.0,.047,.047,.166,m.bronze,12)
            if side>0:
                g.drum(u,v,.092,.027,.027,.022,m.brass,8)
        # Little leaded bells on the shoulder uprights.
        b=m.moved(1.933*side,-.246,3.272)
        for z,r,slot in ((.0,.046,m.brass),(-.052,.073,m.bronze),
                         (-.093,.094,m.brass),(-.108,.081,m.warm)):
            b.drum(.0,.0,z,r,r,.022 if z<-.06 else .067,slot,12)
        b.drum(.0,.0,-.133,.022,.022,.055,m.brass,8)

