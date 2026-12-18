"""A short section of the fitted serving bar, a ticket seller and two host interiors."""
from __future__ import annotations

from .craft import panel, shade


def handoff(p):
    """Same counter surface, hand and pickup coordinates as the Sundial.

    The working part is the bartender_station only. A matching 77.2 cm
    stone top runs from +3.3 to -73.9 cm relative to its engraved mark.
    Stools and the surrounding furniture remain in their original rooms.
    """
    p.box(.0,-.493,.499,1.096,.675,.998,p.timber,True,cut=.062)
    p.box(.0,-.493,.061,1.123,.704,.122,p.graphite,True,cut=.058)
    p.box(.0,-.493,1.039,1.144,.772,.082,p.stone,True,cut=.042,segments=3)
    p.box(.0,-.493,.984,1.121,.728,.032,p.brass,cut=.036)
    for i in range(7):
        p.box(.136*(i-3),-.833,.532,.054,.039,.796,p.wood)
    p.box(.0,-.861,.944,1.003,.031,.03,p.warm)
    # Recess the plaque. A full projecting shop sign here catches the
    # player capsule when leaning over to retrieve their cup.
    p.box(.0,-.854,.695,.919,.018,.45,p.red)
    p.text("PICK UP",.0,-.871,.695,.803,.249,p.white)
    p.ring(.0,-.686,1.081,.085,.085,.009,.002,p.brass,20)


def bakery(p):
    # Form a second handoff at the open end of the existing pastry bar.
    # Keep the central 60 cm of the marble addition clear for serving.
    p.box(.084,2.351,.498,.076,1.095,.991,p.wood,True,cut=.023)
    p.box(.081,2.39,1.054,.051,1.193,.091,p.bronze)
    p.box(.822,4.749,.469,1.239,.704,.931,p.timber,True,cut=.084)
    p.box(.822,4.749,.954,1.286,.743,.066,p.stone,True,cut=.073)
    # Cakestand and a stack of takeaway mugs on the return.
    q=p.moved(.641,4.668,.986)
    for i in range(3):
        q.drum(.0,.0,.026+.191*i,.259-i*.034,.259-i*.034,.026,p.brass,18)
        q.drum(.0,.0,.116+.159*i,.046,.046,.194,p.steel,8)
        for k in range(4):
            f=q.moved(yaw=k*90.+i*31.)
            f.drum(.143-i*.017,.0,.071+.19*i,.066,.066,.068,p.orange if k%3 else p.red,12)
            f.drum(.143-i*.017,.0,.114+.19*i,.043,.043,.021,p.wall,10)
    for i in range(4):
        p.drum(1.198,4.726,1.107+.065*i,.096,.096,.213,p.wall,14)
    # Two small practical pendants illuminate the face and the service edge.
    for x,z in ((.097,2.634),(1.223,2.473)):
        p.drum(x,2.092,(z+3.893)*.5,.024,.024,3.893-z,p.bronze,10)
        p.drum(x,2.092,z+.132,.182,.182,.259,p.wood,16)
        p.drum(x,2.092,z,.212,.212,.064,p.brass,16)
        p.drum(x,2.092,z-.037,.161,.161,.041,p.warm,16)


def clinic(p):
    """Linear vetting desk lights; avoid the original scanner's envelope."""
    for x in (-1.891,1.891):
        for z in (2.056,2.437):
            p.box(x,.508,z,.528,.118,.286,p.wall,cut=.033)
            p.box(x,.417,z,.453,.101,.135,p.blue if x<0 else p.cobalt,cut=.034)
        for y in (-.736,1.181):
            p.box(x,y,3.864,.039,.039,2.037,p.steel)
        p.box(x,.232,2.881,.218,2.322,.104,p.armour,cut=.054)
        p.box(x,.232,2.817,.181,2.272,.036,p.white,cut=.047)
        # The short hanging placard has its own support at both ends.
        p.box(x,.496,2.541,.034,.046,.688,p.trim)
    for x in (-2.556,-7.187):
        p.box(x,-3.763,3.999,.029,.029,2.143,p.trim)
    panel(p.moved(-4.879,-3.763,2.868),4.716,.627,"INTAKE    VITALS",p.white,p.blue)


def agent(p):
    """Staff position centred at the rear. Clear queue parallel to the gates."""
    p.box(.0,-1.08,.471,2.173,.766,.942,p.cobalt,True,cut=.069)
    p.box(.0,-1.08,.991,2.281,.853,.098,p.stone,True,cut=.091)
    p.box(.0,-1.479,.744,1.89,.053,.034,p.cyan)
    panel(p.moved(y=-1.476,z=.496),1.62,.426,"TICKETS",p.white,p.blue)
    p.box(-.678,-1.019,1.087,.481,.287,.09,p.graphite,cut=.016)
    p.box(-.678,-1.019,1.137,.372,.199,.029,p.cyan)
    for j in range(5):
        p.box(.66,-1.064,1.059+.028*j,.439,.35,.022,p.bronze if j%2 else p.wall,cut=.016)
    for s in (-1.,1.):
        p.box(1.055*s,-1.099,1.378,.083,.094,2.756,p.steel,True)
    p.box(.0,-.92,2.863,2.599,1.522,.134,p.cobalt,True,cut=.141)
    p.box(.0,-.918,2.78,1.754,.209,.057,p.white)
    panel(p.moved(y=-1.341,z=2.486),2.39,.532,"COAST LINE",p.warm,p.darkport)


def concourse(p):
    # Two-layer wayfinding and light trays aligned with the five existing
    # contactless readers. The upper signs are baked into the ground tile.
    for i in range(5):
        x=-4.+1.8*i
        p.box(x,-6.468,.02,.154,1.671,.023,p.brass)
        p.box(x,-6.448,.035,.051,1.612,.014,p.cyan if i%2 else p.amber)
        p.box(x,-6.789,3.609,1.448,.461,.111,p.graphite,cut=.073)
        p.box(x,-6.789,3.544,1.392,.422,.056,p.white,cut=.074)
        for dx in (-.571,.571):
            p.box(x+dx,-6.789,4.243,.041,.051,1.241,p.steel)
    for x in (-9.77,9.77):
        p.box(x,-4.843,2.211,.116,.119,4.432,p.steel,True)
        p.box(x,-4.843,2.131,.133,.133,2.144,p.blue)
        p.box(x,-4.914,2.131,.096,.026,2.122,p.white)
    # Way out, legible immediately after using a city transfer.
    panel(p.moved(.0,-8.959,3.757,180.),4.18,.566,"WAY OUT",p.white,p.blue)



def seam(p):
    # The original ramp and terrace round to different precisions at the
    # bottom corner. A shallow wearing plate spans both triangle endpoints.
    p.box(.0,.0,-.012,2.905,.651,.081,p.slate,True,cut=.032)
    for j in range(4):
        p.box(.0,-.242+j*.123,.031,2.796,.052,.009,p.brass)
