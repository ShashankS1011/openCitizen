"""Sheet work at hand scale. Raised ink, folded corners and reading implements."""
from __future__ import annotations


from ..reading.forms import bezier, face, line, mono, route, sweep


def ticket(p,number,spent=False):
    """180 by 84 mm. A raised seal replaces the long type at this size."""
    p.box(.0,.0,.001,.18,.084,.002,p.wall,cut=.005)
    stamp=p.moved(.0,.0,.0025)
    face(stamp,-.067,.0,.0,.036,.076,p.red if spent else p.cobalt,.005)
    route(stamp,-.067,.0,.00045,number,.031,.026,p.wall)
    face(stamp,.066,.0,.0,.008,.072,p.blue)
    for j in range(5):
        face(stamp,.055,.014*(j-2),.0,.002,.008,p.hide)
    # Machine-printed route strip, two stop marks, the last punch.
    face(stamp,.003,.009,.0,.081,.003,p.hide)
    for x in (-.038,.043):
        stamp.drum(x,.009,.00031,.005,.005,.00072,p.red,9)
    for j,w in enumerate((.068,.034,.049)):
        face(stamp,-.04+w*.5,-.011-j*.007,.0,w,.0027,p.cobalt)
    if spent:
        sweep(stamp,.028,-.011,.0011,.023,.003,143.,255.,p.red,22)
        face(stamp,.028,-.011,.0012,.019,.004,p.red)
    else:
        # Corner lifting over the cloth edge of the tray.
        stamp.face([(.072,.038,.0),(.088,.021,.0),(.072,.021,.007)],p.wall)
    stamp.drum(.077,.011,.00028,.004,.004,.0008,p.graphite,n=8)


def pencil(m):
    for y0,y1,d,slot in ((-.041,.051,.011,m.cobalt),(.051,.063,.012,m.brass),
                         (.063,.079,.011,m.hide),(-.055,-.041,.013,m.bronze),
                         (-.062,-.055,.008,m.brass),(-.068,-.062,.0035,m.graphite)):
        m.beam((.0,y0,.006),(.0,y1,.006),d,slot,n=8)
    line(m,[(.0,.059,.009),(.0,.053,.015),(.0,.025,.014),(.0,.019,.01)],.003,m.brass)


def spectacles(m):
    # Rolled wire with temples folded behind the two asymmetric rings.
    # Real openings show the map through the frame without a glass draw.
    for k,s in enumerate((-1.,1.)):
        q=m.moved(side=s)
        eye=q.moved(.036,.0,.012,yaw=2.)
        eye.ring(.0,.0,.0,.0297,.0212,.0028,.0046,m.bronze,24)
        eye.ring(.0,.0,.0021,.0299,.0214,.0013,.0013,m.brass,24)
        eye.ring(.0,.0,.0037,.0285,.0197,.0012,.002,m.graphite,24)
        q.beam((.005,-.001,.012),(.01,-.001,.006),.0023,m.brass,n=6)
        q.box(.011,-.001,.006,.005,.008,.004,m.hull,cut=.0016)
        q.box(.066,.005,.012,.011,.007,.007,m.bronze,cut=.002)
        q.drum(.068,.006,.016,.0018,.0018,.0018,m.brass,8)
        z=.0025+k*.0035
        path=bezier((.071,.005,.013),(.067,.003,.005),(.062,.003,z),(.053,.003,z),4)
        line(q,path,.0036,m.brass,n=6)
        q.beam((.053,.003,z),(-.021,-.014,z),.0034,m.bronze,n=6)
        line(q,bezier((-.021,-.014,z),(-.033,-.017,z),(-.047,-.023,z),
                      (-.06,-.018,.003),5),.005,m.darkport,n=6)
    line(m,bezier((-.008,.005,.012),(-.006,.012,.015),(.006,.012,.015),
                  (.008,.005,.012),5),.0035,m.brass,n=6)


def cup(m,colour):
    # Stopped tea flask. The cup and its rubber foot sit in the brass socket.
    m.drum(.0,.0,.0015,.043,.043,.003,m.graphite,18)
    m.drum(.0,.0,.007,.048,.048,.008,m.bronze,20)
    m.ring(.0,.0,.013,.046,.046,.006,.009,m.brass,20)
    m.drum(.0,.0,.064,.039,.039,.112,colour,20)
    for z,h,slot in ((.017,.007,m.brass),(.101,.012,m.bronze),(.111,.004,m.hull),
                     (.122,.008,m.graphite),(.13,.008,m.brass)):
        m.drum(.0,.0,z,.041,.041,h,slot,20)
    m.drum(.0,.0,.136,.039,.039,.006,m.cobalt,20)
    m.drum(.0,.0,.139,.028,.028,.006,m.hide,18)
    m.box(.0,.0,.146,.039,.012,.009,m.bronze,cut=.005,segments=2)
    # A punched intake and two inlaid bands.
    face(m,.0,.031,.14,.015,.005,m.graphite)
    for z in (.037,.043):
        m.ring(.0,.0,z,.0398,.0398,.003,.0016,m.brass,20)
    q=m.elevation(.0,-.039,.07)
    q.drum(.0,.0,.0,.016,.016,.007,m.bronze,16)
    mono(q,.0,.0,.0045,.012,m.wall)
