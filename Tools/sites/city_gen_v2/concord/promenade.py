"""Residents, lights and walk routes. All positions share the surveyed mesh frames."""
from __future__ import annotations

from .datum import (BAR_X, BAR_Y, END, ENTRANCE_X, GALLERY, LOBBY, MURAL, NEWS, STAIR,
                    STAIR_RUN, STATION, STREET, STREET_FRAME, heading, here, stair_route)


ORBITAL_BAR="mkhs_upscale_cocktail_bar_4m"
TREE="mkhs_sculpted_olive_tree_planter_3m"
CROWN="meridian_next_olive_crown"
BENCH="mkf_civic_planter_bench_4m"
GUIDE="mkst_neighborhood_holo_map_kiosk_3m"
TABLE="mkst_cafe_bistro_patio_set_3m"
LAMP="mkst_tall_civic_streetlamp_7m"


def furnish(plan):
    def place(pid,frame,x,y,yaw,z=.0):
        plan.instance(pid,(*here(frame,x,y,z),frame[3]+yaw))

    def tree(frame,x,y,yaw):
        place(TREE,frame,x,y,yaw)
        place(CROWN,frame,x,y,yaw+158.,-.076)

    # Two different waiting rooms. The map kiosk has readers on both
    # sides. Keep the bookstall clear for customers and the news vendor.
    place(GUIDE,STREET_FRAME,7.312,-17.034,-90.)
    place(BENCH,STREET_FRAME,10.335,-19.419,-90.)
    place(BENCH,STREET_FRAME,-12.477,-18.532,-90.)
    for frame,x,y,yaw in (
        (STREET_FRAME,-7.64,-23.596,56.),(STREET_FRAME,8.761,-23.438,133.),
        (STREET_FRAME,13.882,-16.668,-37.),(STREET_FRAME,-14.975,-14.797,-75.),
        (STREET_FRAME,9.082,-28.672,24.),(STREET_FRAME,-8.215,-29.626,147.),
        (MURAL,21.735,-3.381,-19.),(MURAL,-21.64,-5.968,21.),
        (MURAL,14.351,-2.064,190.)):
        tree(frame,x,y,yaw)
    for x,y,yaw in ((-6.227,-2.906,-10.),(4.673,-2.223,.0)):
        place(BENCH,MURAL,x,y,yaw)
    place(ORBITAL_BAR,MURAL,BAR_X,BAR_Y,.0)
    place(TABLE,MURAL,-19.584,-2.129,13.)
    place(TABLE,MURAL,-9.454,-3.122,-3.)
    place(GUIDE,MURAL,18.761,-2.954,-90.)
    place(LAMP,STREET_FRAME,7.665,-26.435,180.)
    place(LAMP,STREET_FRAME,-7.648,-26.893,43.)


def people(plan):
    def stand(role,note,frame,x,y,yaw,z=.0):
        plan.delta["npc_spots"].append(dict(role=role,note=note,pose="serve" if role=="bartender" else "serve_side" if role=="trader" else "stand",
                    point=here(frame,x,y,z),facing=heading(frame,yaw)))

    stand("trader","Tide Editions",STREET_FRAME,NEWS[0]-.715,NEWS[1],0.)
    stand("traveller","Waiting for the express",STREET_FRAME,6.017,-16.926,6.)
    stand("guard","Concord north steps",STREET_FRAME,-3.147,-24.504,47.)
    stand("officer","Atlas Walk",MURAL,12.243,-4.721,-72.)
    # Shared with the station's Sundial counter. Use the centre of
    # bartender_station, facing the three stools over a 1.08 m stone top.
    stand("bartender","Sundial at the Capitol",MURAL,BAR_X,BAR_Y+.35,-90.)
    stand("traveller","At the Helion orrery",MURAL,1.562,-2.637,116.)
    stand("meridian_citizen_a","Watching the street",MURAL,-4.253,-7.614,-112.)


def walking(plan):
    # Open passages (two points) splice into BuildNav. They never become
    # closed stroller loops or change the megacity's path sampling stride.
    approach=here(STREET_FRAME,.0,-19.685)
    landing=here(MURAL,ENTRANCE_X,-6.49)
    street=here(STREET_FRAME,.0,-22.549)
    guide=here(STREET_FRAME,5.133,-18.426)
    route=list(stair_route())
    top=here(STAIR,0.,-END,GALLERY-STREET)
    bar=here(MURAL,BAR_X+.253,BAR_Y-1.863)
    book=here(STREET_FRAME,NEWS[0]+1.254,NEWS[1])
    def run(name,nodes):
        for i,(a,b) in enumerate(zip(nodes,nodes[1:])):
            plan.delta["walk_paths"].append(dict(name=f"concord_{name}_{i}",points=[a,b],closed=False))

    run("ascent",[approach,street,*route,top,landing])
    run("guide",[street,here(STREET_FRAME,3.017,-21.906),guide])
    run("books",[street,here(STREET_FRAME,-2.673,-21.141),book])
    run("atlas",[landing,here(MURAL,8.084,-6.284),here(MURAL,4.469,-5.184),
                 here(MURAL,.0,-4.367),here(MURAL,-4.733,-5.528),
                 here(MURAL,-9.244,-5.921),here(MURAL,-11.343,-6.223),
                 here(MURAL,-13.387,-6.273),bar])

    def marker(name,note,point,frame,yaw):
        plan.delta["player_spots"]["concord_"+name]=dict(point=point,facing=heading(frame,yaw),note=note)
    marker("news","Tide Editions",book,STREET_FRAME,180.)
    marker("forum","Waiting rooms and Atlas Walk",street,STREET_FRAME,-90.)
    marker("landing","Capitol balcony",landing,MURAL,141.)
    marker("dial","Helion orrery",here(MURAL,.0,-6.553),MURAL,90.)
    marker("sundial","Sundial on the terrace",bar,MURAL,90.)


def lights(plan):
    pearl=(.897,.958,1.)
    warm=(1.,.72,.464)
    brass=(1.,.847,.673)
    def add(frame,x,y,z,name,lumens,radius,colour=warm,source=.317):
        plan.delta["lights"].append(dict(kind=name,point=here(frame,x,y,z),colour=list(colour),
                    lumens_suggested=lumens,radius_m=radius,source_radius_m=source))
    # The glazing and the canopy keep daylight off both faces of the
    # readers. Three short throws light them independently of the weather.
    for x in (-4.733,.0,4.733):
        add(STATION,x,-5.613,3.696,"gate_reader",22600,6.713,pearl,.529)
    add(STATION,.0,-10.868,3.752,"gate_porch",17800,7.411,brass,.51)
    for side in (-1.,1.):
        for y in (-16.256,-21.585):
            add(STREET_FRAME,side*7.384,y,4.016,"waiting_room",13400,6.17,brass)
        add(STAIR,side*3.89,-7.754,4.569,"stair_lamp",4660,6.53)
        add(STAIR,side*2.227,-(STAIR_RUN+END)*.5-side*4.849,9.386,"span",11860,8.16,pearl)
    # The awnings leave both tills in open shade. Place the key over
    # the customer edge rather than above or behind the worker's head.
    add(STREET_FRAME,NEWS[0]+.974,NEWS[1]+.497,2.538,"news_counter",13650,4.782,brass,.548)
    for x in (ENTRANCE_X,.0,-16.8):
        add(MURAL,x,-7.962,1.808,"balcony",4180,5.9)
    for x in (-5.96,5.96):
        add(MURAL,x,-3.787,6.386,"atlas",31660,10.556,brass,.79)
    add(MURAL,BAR_X-.552,BAR_Y-1.449,2.614,"sundial",15436,4.647,brass,.492)
    add(MURAL,BAR_X+1.269,BAR_Y+.248,2.433,"sundial_backbar",4219,3.891,pearl,.323)
    add(LOBBY,-4.546,.773,2.851,"lounge",3760,4.36,brass,.427)
    add(LOBBY,-4.619,6.896,3.227,"marquetry",1890,3.634,warm,.4)

