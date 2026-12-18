"""Two-sided guide inset for the existing aluminium kiosk frame."""
from __future__ import annotations


def display(p,x,y):
    for yaw in (-90.,90.):
        q=p.moved(x=x,y=y,yaw=yaw)
        g=q.elevation(y=-.229,z=1.517)
        g.box(0.,0.,.0,1.222,1.389,.032,p.black,cut=.042,segments=2)
        q.text("CONCORD",0.,-.254,2.047,.963,.129,p.white)
        q.text("19",-.383,-.254,1.883,.218,.111,p.warm)
        q.text("CAPITOL",.179,-.254,1.874,.57,.077,p.lit)
        for j,line in enumerate(("NEON MARKET","STARPORT","CROWN QUAY","WEST COVE","GRAND CENTRAL")):
            z=1.683-.136*j
            m=p.cyan if j in (0,4) else p.lit
            g.drum(-.475,z-1.517,.033,.033,.033,.022,m,12)
            q.text(line,.019,-.258,z,.807,.067,m)
            q.box(.486,-.261,z,.092,.015,.013,p.white)
        g.box(.0,-.495,.028,.998,.011,.023,p.brass)
        q.text("TRAM LEVEL 01",0.,-.258,.947,.988,.051,p.white)

