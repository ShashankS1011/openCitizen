"""Fit furnished shop pockets to the surveyed market fronts and arcade bays."""
from __future__ import annotations

from .geom2d import OBB2D, OBBIndex
from .market_arcade import BAYS, FOOT
from .next_routes import transform


# Styles are specific to each tenant. Positions are preferred offsets
# along the walk, followed by depth from the aisle and facing adjustment.
OLIVE = "mkhs_sculpted_olive_tree_planter_3m"
CITRUS = "mkf_sculpted_planter_tree"
PALM = "mkl_potted_palm_planter"
PATIO = "mkst_cafe_bistro_patio_set_3m"
TROUGH = "mkf_civic_planter_bench_4m"
LIGHT = "mkst_tall_civic_streetlamp_7m"
CART = "mkst_street_food_synth_cart_3m"
GLOBE = "mkhs_holo_art_pedestal_2m"
AERO = "mkf_aeroponic_foliage_cluster"
LAMP = "mkf_street_lamp_arch_4m"
PARTS = {
    "BAKERY": ((OLIVE,4.6,5.79,0.),(PATIO,9.84,6.1,-13.),(LIGHT,7.9,8.64,0.),(AERO,-5.92,5.63,-8.)),
    "BAZAAR": ((CART,-5.25,5.63,7.),("mkf_street_kiosk_counter_4m",7.4,5.7,-3.),(LAMP,10.46,5.87,0.)),
    "LOBBY": (("mkhs_botanical_glass_terrarium_3m",-4.8,5.59,4.),(TROUGH,6.3,5.93,4.),(LIGHT,10.9,8.35,0.)),
    "EXCHANGE": (("mkf_holo_bounty_jukebox",-4.97,5.35,12.),(OLIVE,6.24,5.94,0.),(PATIO,11.55,5.96,-7.)),
    "CANTINA": (("mkhs_upscale_cocktail_bar_4m",6.14,6.56,0.),("mkvm_alley_folding_noodle_table_2m",9.12,5.22,8.),
                (PALM,-6.26,5.41,-8.),(AERO,-4.42,5.91,23.)),
    "HOTEL": ((GLOBE,-5.67,5.15,0.),(PALM,5.86,5.63,0.),("mkhs_curved_velvet_lounge_sofa_4m",9.7,5.71,0.)),
    "ARCHIVE": ((CITRUS,-5.46,5.79,0.),("mkst_parcel_drop_locker_bank_4m",6.43,6.,0.),(LAMP,10.,5.77,0.)),
    "GUILD": (("mkhs_ceremonial_banner_pylon_6m",-4.34,5.62,0.),(GLOBE,6.1,5.83,0.),(CITRUS,10.,6.1,0.)),
    "CUSTOMS": (("mkst_parcel_drop_locker_bank_4m",-6.12,5.84,0.),(CITRUS,9.,5.87,0.),
                ("mkst_public_comm_booth_pod_3m",5.42,5.78,-7.),(LIGHT,12.63,8.52,0.)),
    "MARKET": ((CART,5.28,5.59,6.),("mkl_vending_dispenser_unit",-4.55,5.39,0.),(PALM,9.86,5.31,0.)),
    "REPAIR": (("mkf_tool_workbench_4m",-4.96,5.83,0.),("mkf_cable_reel_and_hoses",5.87,5.91,-9.),
               ("mkf_strapped_cargo_cluster",9.76,6.17,-14.)),
    "DINER": ((OLIVE,-5.23,5.86,0.),(PATIO,5.6,6.36,16.),(LAMP,9.47,6.13,0.)),
    "CLINIC": ((PALM,-4.3,5.57,0.),(TROUGH,6.,5.37,0.),("mktr_emergency_comm_pillar_2m",10.88,5.43,0.)),
    "LOUNGE": (("mkvm_alley_folding_noodle_table_2m",-4.4,5.43,4.),(GLOBE,5.7,5.4,0.),(OLIVE,10.32,5.69,0.)),
    "SUITES": ((PATIO,-5.74,6.28,9.),(LIGHT,9.19,9.62,0.),(CITRUS,5.67,5.99,0.)),
    "PRECINCT": (("mkst_public_comm_booth_pod_3m",-5.43,5.7,0.),(TROUGH,5.8,5.81,-7.),
                 ("mkhs_ceremonial_banner_pylon_6m",9.98,5.63,0.)),
}


def layout(kit,market):
    """Leave an uninterrupted 7.1 m aisle and a path to every surveyed door."""
    side = market["side"]
    market["fixtures"] = []
    for sign in (-1.,1.):
        shops = [s for s in market["shops"] if (s["center"][1]-25.)*sign>0.]
        occupied = OBBIndex(22.)
        def reserve(x,y,w,d):
            occupied.add(OBB2D.create(x,y,w*.5,d*.5,0.))
        for u in BAYS:
            reserve(u,FOOT,.87,.85)
        for s in shops:
            x,d = s["front"],s["inset"]
            reserve(x,d*.5,3.4,d+.12)
            reserve(x+2.7,d-.70,1.72,.57)
            reserve(x-1.6*side*sign,1.6+.34*(d-2.9),1.77,1.8)
            reserve(s["center"][0],d+1.,s["width"],2.04)
            # Each case is freestanding immediately under an entrance
            # canopy, with a clear apron between it and the display.
            width = min(4.85,x-43.86-2.6)
            front = x-2.88-.5*width
            s["window"] = [round(front,3),round(width,3)]
            reserve(front,d-.579,width+.31,1.37)
        for s in shops:
            x,d = s["front"],s["inset"]
            for pid,dx,depth,rotation in PARTS[s["label"]]:
                for du,dv in ((0.,0.),(.56,.26),(-.72,.22),(.76,-.51),(-1.34,.86),(1.34,.57),
                              (2.,-.15),(-2.2,-.15),(0.,1.),(2.66,.69),(-2.66,.61),
                              (-2*dx,0.),(-2*dx+1.,.28),(-2*dx-1.,.21)):
                    u,v = x+dx+du,depth+dv
                    _,lo,hi = kit.parts[pid]
                    if pid==LIGHT:
                        lo,hi = [-.34,-.34],[.34,.34]
                    # Reflect each fixture footprint into the same positive
                    # aisle coordinates as the door and obstruction chart.
                    px = (lo[0]+hi[0])*.5*side*sign
                    py = (lo[1]+hi[1])*.5
                    phi = rotation
                    cx,cy,_ = transform((u,v,0.),phi,(px,py,0.))
                    body = OBB2D.create(cx,cy,(hi[0]-lo[0])*.5,(hi[1]-lo[1])*.5,phi)
                    if any(a<43.08 or a>133.71 or b<3.61 or b>d-.18 for a,b in body.corners()):
                        continue
                    if occupied.hits_any(body,margin=.19):
                        continue
                    occupied.add(body)
                    yaw = (market["yaw_deg"]+(180. if sign<0 else 0.)+rotation*sign*side)%360.
                    point = transform(market["origin"],market["yaw_deg"],(side*u,25.+sign*v,.08))
                    kit.site["instances"].append([kit.key(pid),kit.palette,*point,round(yaw,3)])
                    market["fixtures"].append({"shop":s["label"],"part":pid,"point":point,"yaw":round(yaw,3)})
                    break
