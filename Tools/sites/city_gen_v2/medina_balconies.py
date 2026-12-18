"""Usable upper shops on the original paired Old Medina balconies.

Build in the frame of the existing 132 m streets. A north and south
balcony face a common street. Both carry rows of furnished single-bay
shops and a handrail-free central promenade. The lower frontage has a
different floor datum at almost every bay, so each stair is fitted to the
measured plaza tile and the actual deck edge, in that order.
"""

from __future__ import annotations

import math

from .geom2d import OBB2D, OBBIndex
from .medina_rooms import FitOut
from .next_routes import transform, turn
from .sidewalk_walks import _footprint


OLD_STAIR = "sh2_stair_terrace_flight_4m"
STAIR = "fs_int_stair_flight_4m"
LANDING = "fs_int_floor_4m"
CROSSING = "fs_courtyard_arch_8m"
BEACON = "fs_street_lantern_post"


def _tidy(values):
    return [round(float(q),3) for q in values]


class BalconyStreet:
    def __init__(self, site, houses):
        self.site = site
        self.rows = site["instances"]
        self.parts = site["block_part_ids"]
        self.initial = len(self.rows)
        paths = {r["name"]:r for r in site["walk_paths"]}
        self.trails = [paths[f"walk_rooftop_trail_{i:02d}_old_medina_{name}"]
                       for i,name in enumerate(("north","south"),1)]
        self.crossings = [paths[f"walk_rooftop_trail_bridge_{i:02d}"] for i in (1,2)]
        self.origin = self.trails[0]["points"][0][:2] + [0.]
        self.length = round(math.dist(self.origin[:2],self.trails[0]["points"][-1][:2]))
        first = min((r for r in self.rows if self.parts[r[0]]==LANDING),
                    key=lambda r:math.dist(r[2:5],self.trails[0]["points"][0]))
        self.yaw = first[5]
        self.south = round(self.local(self.trails[1]["points"][0])[1],1)
        self.decks = [0., self.south]
        self.heights = [{}, {}]
        self.edits, self.stair_ids = set(), {}
        self.flights, self.rooms = [], []
        self.bays = [[],[]]
        self.bridges = []
        self.reserved = OBBIndex(8.)
        if self.length<100 or not -11.<self.south<-10.:
            raise ValueError("Old Medina streets no longer match this arrangement")

        for i,r in enumerate(self.rows):
            if self.parts[r[0]] not in (LANDING, OLD_STAIR):
                continue
            x,y = self.local(r[2:5])
            for side,d in enumerate(self.decks):
                if self.parts[r[0]]==LANDING and abs(y-d)<.055 and abs(x-4*round(x/4))<.055:
                    self.heights[side][round(x)] = r[4]
        for side,trail in enumerate(self.trails):
            self.require_deck(side)
            sign = 1.-2.*side
            for h in houses:
                if h.depth!=4 or h.width!=8:
                    continue
                x,y = self.local(h.center)
                if abs(y-self.decks[side]-4.*sign)<.06 and -4.<x<self.length+4:
                    self.bays[side].append(h)
            self.bays[side].sort(key=lambda h:self.local(h.center)[0])
            for j in range(3):
                p = paths[f"walk_rooftop_stair_0{side+1}_0{j}"]
                near = min((i for i,r in enumerate(self.rows) if self.parts[r[0]]==OLD_STAIR),
                           key=lambda i:math.dist(self.rows[i][2:5],p["points"][1]))
                if math.dist(self.rows[near][2:5],p["points"][1])>3.:
                    raise ValueError("Missing expected public stair")
                self.stair_ids[near] = side,p
        if len(self.stair_ids)!=6:
            raise ValueError("Expected six stair positions")

    def require_deck(self, side):
        for x in range(-4,self.length+5,4):
            if x not in self.heights[side]:
                raise ValueError(f"Missing deck slab at {side} / {x}")

    def wp(self,x,y,z):
        return transform(self.origin,self.yaw,(x,y,z))

    def local(self,point):
        return turn(point[0]-self.origin[0],point[1]-self.origin[1],-self.yaw)

    def deck(self,side,x):
        return self.heights[side][4*round(x/4)]

    def box(self,x,y,hx,hy):
        return OBB2D.create(*self.wp(x,y,0.)[:2],hx,hy,self.yaw)

    def add(self,pid,position,yaw,scale=1.,palette=0):
        row = [self.parts.index(pid),palette,*_tidy((*position,yaw%360.))]
        if abs(scale-1.)>.0001:
            row += [0.,0.,round(scale,4)]
        self.rows.append(row)
        return len(self.rows)-1

    def connect(self):
        """Connect the original bridge halves and seat both arch crowns
        under the paving. One bridge shares its arch with the street gate.
        Pair the two spandrels under opposite edges of the same crossing.
        """
        for bridge in self.crossings:
            x = round(self.local(bridge["points"][0])[0],1)
            center = self.south*.5
            self.bridges.append(x)
            nearby = {LANDING:[], CROSSING:[], BEACON:[]}
            for i,r in enumerate(self.rows):
                pid = self.parts[r[0]]
                if pid not in nearby:
                    continue
                u,v = self.local(r[2:4])
                if abs(u-x)<.08 and abs(v-center)<3.03:
                    nearby[pid].append(i)
            if len(nearby[LANDING])!=2 or not nearby[CROSSING]:
                raise ValueError(f"Missing bridge at {x}")
            # Two 3.52 m slabs overlap the north and south deck edges.
            # Stagger height to break coplanarity with those decks.
            z = round(max(self.deck(side,x) for side in (0,1))+.029,3)
            for i in nearby[LANDING]:
                r = self.rows[i]
                sign = 1. if self.local(r[2:4])[1]>center else -1.
                r[2:5] = self.wp(x,center+sign*1.757,z+(sign+1.)*.002)
                self.edits.add(i)
            # Existing arches have different scales. Leave room underneath
            # for a standing visitor through the center of the street.
            arches = nearby[CROSSING]
            for j,i in enumerate(arches):
                r = self.rows[i]
                u = x if len(arches)==1 else x+(.82 if j else -.82)
                r[2:5] = self.wp(u,center,z-.246-5.5*r[8])
                self.edits.add(i)
            for i in nearby[BEACON]:
                r = self.rows[i]
                r[2:5] = self.wp(x+2.36,center-2.47,r[4])
                self.edits.add(i)
            bridge["points"] = [self.wp(x,0.,self.deck(0,x)),self.wp(x,center,z),
                                self.wp(x,self.south,self.deck(1,x))]
            bridge["width_m"] = 2.5
            self.reserved.add(self.box(x,center,2.85,6.2))
        # Keep hanging lamps out of the wall, move any post on an
        # upstairs threshold to its jamb, and rest shade poles on paving.
        for i,r in enumerate(self.rows):
            pid = self.parts[r[0]]
            if pid not in (BEACON,"fs_awning_canopy_4m"):
                continue
            x,y = self.local(r[2:5])
            if x<0. or x>self.length:
                continue
            for side,d in enumerate(self.decks):
                if abs(y-d)>1.65 or abs(self.deck(side,x)-r[4])>.12:
                    continue
                if pid==BEACON:
                    x = round(x)
                    if abs(x-12*round(x/12))<1.5:
                        x += 1.67 if side else -1.67
                    r[2:5] = self.wp(x,d+1.43*(1-2*side),self.deck(side,x))
                    r[5] = (self.yaw+180*(1-side))%360
                else:
                    r[2:5] = self.wp(round(x),d,self.deck(side,x))
                    r[5] = self.yaw
                self.edits.add(i)
        for side,trail in enumerate(self.trails):
            trail["points"] = [self.wp(x,self.decks[side],self.deck(side,x)) for x in range(0,self.length+1,4)]
            trail["width_m"] = 1.8
        for side in range(2):
            for h in self.bays[side]:
                # These small upper rooms have doors and roofs in V4, but
                # rely on the balcony deck a full bay away as their floor.
                for dx in (-2.,2.):
                    self.add(LANDING,transform(h.center,h.yaw,(dx,0.,0.)),h.yaw)

    def lower_trim(self,pieces):
        """Keep the flared tops of piers and alley fixtures below the
        promenade. The buttress cap extends 24 cm above its own collider.
        """
        trim = {"fs_corner_buttress_4m","mkst_wall_alley_sconce_pair_2m",
                "mku_hanging_cage_floodlight_2m","mku_tangled_pipe_manifold_4m",CROSSING}
        for i,r in enumerate(self.rows):
            pid = self.parts[r[0]]
            if pid not in trim:
                continue
            x,y = self.local(r[2:4])
            if not -6.25<x<self.length+6.25 or not self.south-6.61<y<6.61:
                continue
            scale = r[8] if len(r)>8 else 1.
            top = r[4]+scale*pieces[pid]["bounds"][5]
            height = []
            for side,d in enumerate(self.decks):
                a = (y-d)*(1.-2.*side)
                if not -2.84<a<6.42 and not (pid==CROSSING and abs(a+5.25)<.075):
                    continue
                for dx,z in self.heights[side].items():
                    if abs(x-dx)<2.82:
                        height.append(z)
            if not height or r[4]>min(height)-.155 or top<=min(height)-.028:
                continue
            # Keep walkable headroom through the lower arch. It touches
            # both edges of the upper street, and shares the deck as a cap.
            offset = .044 if pid in (CROSSING,"fs_corner_buttress_4m") else .129
            new_z = min(height)-offset-scale*pieces[pid]["bounds"][5]
            if r[4]-new_z>1.99:
                continue
            r[4] = round(new_z,3)
            self.edits.add(i)

    def clear_shop_floors(self,grid):
        # A few arches and service ducts in the lower alley extend up
        # above the missing shop floors. Seat them under the 26 cm slab.
        shifts = {}
        for bays in self.bays:
            for h in bays:
                area = OBB2D.create(*h.center[:2],h.width*.5-.23,h.depth*.5-.23,h.yaw)
                for q in grid.scene.intersecting_items(area):
                    low,high,i = q.meta
                    if low>=h.center[2] or q.tag not in (CROSSING, "fs_pipe_gantry_4m",
                                                        "mku_hanging_cage_floodlight_2m"):
                        continue
                    shifts[i] = max(shifts.get(i,0.),high-h.center[2]+.277)
        for i,dz in shifts.items():
            if .001<dz<.79:
                self.rows[i][4] = round(self.rows[i][4]-dz,3)
                self.edits.add(i)

    def fit_stairs(self,grid):
        """Keep stair foot and upper landing out of all through lanes.
        The old stair's visual treads have a single 3.6 m high box as their
        collider. Use the equivalent kit flight with real tread collision.
        """
        def blocked(area,low,high):
            return any(o.meta[2] not in self.stair_ids and o.meta[0]<high and o.meta[1]>low
                       for o in grid.scene.intersecting_items(area))

        def fit(side,x,facing,setback):
            sign = 1.-2.*side
            axis = self.decks[side]
            y = axis-sign*setback
            if x<-.2 or x>self.length:
                return
            level = self.deck(side,x)
            start = self.wp(x,y,0.)
            land = round(grid.floor_z(*start[:2]),3)
            scale = round((level-land+.017)/3.6,4)
            if not .88<=scale<=1.12:
                return
            landing_x = x+facing*(4.*scale+1.45)
            if landing_x < -4. or landing_x>self.length+4.:
                return
            if abs(level-self.deck(side,landing_x))>.14:
                return
            center = x+facing*scale*2.
            footprint = self.box(center,y,2.*scale+.035,.961*scale)
            platform = self.box(landing_x,axis-sign*3.42,1.587,1.587)
            apron = self.box(x-facing*.91,y,.94,.47)
            if any(self.reserved.hits_any(piece) for piece in (footprint,platform,apron)):
                return
            if blocked(footprint,land+.12,level+1.03) or blocked(platform,level+.153,level+2.14):
                return
            if blocked(apron,land+.15,land+2.09):
                return
            # Keep the adjacent ground-floor doorway open to the street.
            doorway = self.box(center,axis-sign*2.,2.*scale+1.12,.15)
            if any(q.tag=="fs_wall_arch_door_4m" and doorway.contains_point(*self.rows[q.meta[2]][2:4])
                   and land-1.<q.meta[0]<land+3.5
                   for q in grid.scene.intersecting_items(doorway)):
                return
            entry = self.wp(x-facing*1.38,y,land)
            entry[2] = round(grid.floor_z(*entry[:2]),3)
            if abs(entry[2]-land)>.15:
                return
            for dx in (-.2,0.,.2):
                for dy in (-.54,.0,.54):
                    g = grid.floor_z(*self.wp(x+dx,y+dy,.0)[:2])
                    if abs(g-land)>.065:
                        return
            center_xy = self.wp(center,y,land)
            treads = [self.wp(x+facing*(n+.5)*scale*.25,y,land+(n+1)*scale*.225) for n in range(16)]
            for floor in treads:
                if blocked(OBB2D.create(*floor[:2],.424,.424,self.yaw),floor[2]+.19,floor[2]+2.09):
                    return
            high = self.wp(landing_x,axis-sign*3.42,level+.018)
            top = self.wp(landing_x,axis,self.deck(side,landing_x))
            if blocked(_footprint(high,top,.49),min(high[2],top[2])+.19,max(high[2],top[2])+2.09):
                return
            return (footprint,platform,apron),center_xy,scale,high,[entry,treads[0],treads[-1],high,top]

        for i,(side,trail) in self.stair_ids.items():
            x0 = self.local(trail["points"][0])[0]
            trials = [(abs(.5*k)+1.4*int(f!=(1 if side else -1))+7.*(s-3.77),x0+.5*k,f,s)
                      for f in (-1,1) for k in range(-53,54) for s in (3.77,3.92,4.18,4.365)]
            for _,x,facing,setback in sorted(trials):
                candidate = fit(side,x,facing,setback)
                if not candidate:
                    continue
                boxes,foot,scale,high,points = candidate
                for q in boxes:
                    self.reserved.add(q)
                yaw = (self.yaw-facing*90.)%360.
                self.rows[i] = [self.parts.index(STAIR),0,*foot,round(yaw,3),0.,0.,scale]
                self.add(LANDING,high,self.yaw,.795)
                trail.update(points=points,width_m=1.31)
                self.flights.append(trail)
                break
            else:
                raise ValueError(f"No clear stair for {i}")

    def rooms_on_deck(self, pieces, definitions, cell_for, grid):
        choices = ("tea_room","dispatch","spice_shop","book_shop","courier_office","repair_workshop",
                   "water_trade","signal_shop","salvage_shop","dry_goods_market","diner","hostel_lobby")
        for side,bays in enumerate(self.bays):
            for j,h in enumerate(bays):
                cell = cell_for(h.center)
                h.floor = .004
                shop = FitOut(pieces,definitions,h,cell)
                shop.uid = f"medina_gallery_{h.index:05d}"
                shop.program = choices[(5*j+3*side)%len(choices)]
                unit = shop.finish("mk2_d3_old_medina_residential",cell,grid.scene,[])
                if not unit:
                    continue
                # The floor is a permanent HISM on this level. Avoid a
                # second independently streamed surface at the same height.
                unit["structural_details"] = [q for q in unit["structural_details"] if q["kind"]!="medina_floor"]
                door = unit["flush_street_doorway"]
                x = self.local(door["world_pos"])[0]
                unit["balcony_access"] = {"trail":self.trails[side]["name"],
                                           "point":self.wp(x,self.decks[side],self.deck(side,x))}
                self.rooms.append(unit)
        return self.rooms


    def public_paths(self):
        # A circuit runs out to the east crossing and returns by the
        # western span. The two main promenades and stairs double back
        # because the gameplay walk graph always connects last to first.
        left,right = self.bridges
        circuit = []
        for side,d in enumerate(self.decks):
            corners = [left,*range(4*(int(left)//4+1),int(right),4),right]
            if side:
                corners.reverse()
            circuit.extend(self.wp(x,d,self.deck(side,x)) for x in corners)
            circuit.append(self.crossings[1-side]["points"][1])
        ring = {"name":"walk_rooftop_span_gallery", "points":circuit,"width_m":1.66}
        paths = [ring]
        for source in [*self.trails,*self.flights]:
            points = source["points"]
            paths.append(dict(source,points=points+points[-2:0:-1]))
        return paths

    def markers(self):
        spots = self.site["player_spots"]
        def marker(name,p,q,note):
            dx,dy = q[0]-p[0],q[1]-p[1]
            length = math.hypot(dx,dy)
            spots["medina_"+name] = {"point":p,"facing":[round(dx/length,5),round(dy/length,5),0.],
                                      "note":note}
        steps = self.flights[0]["points"]
        marker("high_stair",steps[0],steps[2],"Old Medina north steps")
        marker("high_street",steps[-1],self.trails[0]["points"][9],"Old Medina upper street")
        crossing = self.crossings[0]["points"]
        marker("high_bridge",crossing[0],crossing[-1],"Bridge across the spice lane")
        if self.rooms:
            choice = min(self.rooms,key=lambda u:math.dist(u["origin"],steps[-1]))
            marker("high_shop",choice["balcony_access"]["point"],
                   choice["flush_street_doorway"]["world_pos"],choice["unit_id"])

