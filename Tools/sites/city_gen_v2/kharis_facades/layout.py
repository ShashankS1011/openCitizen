"""Fabric, joinery and air circulation respond to a shop's use and its district.

Each motif is chosen from the permanent address of the shop.
A missing or obstructed wall cannot reseed its neighbours. In particular,
never mirror a shell with a second door or fit anything over a real window.
"""

from hashlib import blake2s

from .halls import DOORS, VISOR_BEAM, VISORS, WINDOWS, Seat, dimensions


def variants(buildings):
    """Keep adjacent craftsmen distinct within each trade.

    Build three short minimum spanning trees, rooting each at the
    lexically first address. Alternate the trade's two assortments
    along the short edges. Fitting a later shop never depends on
    which of the earlier displays found suitable space on the wall.
    """
    stock = {}
    groups = {("arcade", "samovar"): [], ("looms", "bolts"): [], ("cooler", "still"): []}
    for b in buildings:
        kind = dimensions(b.part, 0)[0]
        if kind in ("bar", "diner"):
            family = ("arcade", "samovar")
        elif kind == "shop" or (kind == "den" and int(b.district.split("_")[1][1:]) in (1, 3, 7)):
            family = ("looms", "bolts")
        else:
            family = ("cooler", "still")
        groups[family].append(b)
    for family, hosts in groups.items():
        if not hosts:
            continue
        hosts.sort(key=lambda b: b.address)
        first = hosts[0]
        stock[first.index] = family[0]
        # Reconsider the nearest neighbour of each site only when
        # the newly assigned address is closer, with stable tie order.
        todo = {b.address: b for b in hosts[1:]}
        ranks = {}
        previous = first
        while todo:
            x, y = previous.row[2:4]
            for key, b in todo.items():
                d2 = (b.row[2] - x) ** 2 + (b.row[3] - y) ** 2
                choice = (d2, key, previous.address, previous.index)
                if key not in ranks or choice < ranks[key]:
                    ranks[key] = choice
            _, key, _, parent = min(ranks.values())
            previous = todo.pop(key)
            ranks.pop(key)
            stock[previous.index] = family[1] if stock[parent] == family[0] else family[0]
    return stock


class Workshop:
    def __init__(self, building, profile, stock):
        self.service = stock[building.index]
        self.ends = set()
        self.repairs = []
        self.owner = building
        self.address = building.address
        self.district = int(building.district.split("_")[1][1:])
        self.kind = dimensions(building.part, 0)[0]
        self.install = profile

    def draw(self, reason, *choices):
        text = (self.address + "|" + str(reason)).encode()
        number = int.from_bytes(blake2s(text, digest_size=4).digest(), "big")
        return choices[number % len(choices)] if choices else number / 2**32

    def front(self):
        k = self.kind

        def add(name, x, lift=0.0, stand=0.0):
            return self.install(self.owner, Seat(0, name, x, lift, stand))

        if k in VISORS:
            h, d = VISORS[k]
            portal = {"bar": "wine", "diner": "bread", "clinic": "resin", "shop": "cloth"}[k]
            add(portal, DOORS[k, 0][0][0])
            cooler = k in ("diner", "clinic")
            blue = cooler if self.draw("dyes") > 0.22 else not cooler
            for x, *_ in WINDOWS[k, 0][:2]:
                if k == "bar" and x < 0.0:
                    x -= 0.176
                add(
                    "indigo" if blue else "madder", x, VISOR_BEAM.get(k, h) - (0.09 if k == "diner" else 0.057), d
                )
        elif k == "guild":
            for s in (-1.0, 1.0):
                add("track", 2.86 * s, -0.761)
                add("flaps", 5.0 * s, 4.529, 0.019)
                if s > 0.0 and self.draw("panel") < 0.266:
                    add("filterbank", 4.87, 4.348, 0.118)
                else:
                    add("shroud", 4.87 * s, 4.893, 0.118)
            if self.district in (2, 4, 5):
                add("windpots", 0.0, 2.317, 0.118)
            else:
                add("lattice", 0.0, 4.31, 0.118)
        elif k == "garage":
            # The port jamb already has a motor on its left side.
            for x in (-9.248, 2.761, 9.113):
                add("track", x)
            for x in (-6.8, 5.8):
                add("sailing", x, 5.241)
                if x < 0.0:
                    add("windpots", x, 2.372)
                else:
                    add("pantry", x, 2.473)
        else:
            for x in (-8.119, -3.032, 2.27, 7.856):
                add("track", x)
            add("flaps", 5.4, 4.539)
            add("shroud", 5.4, 4.722)

        # The original sills range from 40 cm to 130 cm above FFL.
        # The wares never occlude a transparent part of a window.
        goods = {
            "guild": ("spools",),
            "garage": ("spools",),
            "den": ("spools", "tea"),
            "bar": ("cups", "distiller"),
            "diner": ("tea", "cups"),
            "clinic": ("distiller",),
            "shop": ("grate",),
        }[k]
        start = self.draw("wares", 0, 1)
        for i, (x, *_) in enumerate(WINDOWS[k, 0][:2]):
            if k == "shop" or i == start or self.draw("stock") > 0.58:
                add(goods[(i + start) % len(goods)], x)

    def bays(self, j):
        """Use both two-bay and three-bay runs. Reserve the two unglazed
        end walls either side of each diner, never its rear shop windows.
        """
        k, half, _, h = dimensions(self.owner.part, j)
        if j == 2 and k == "diner":
            return (), ()
        right = self.draw((j, "hand"), -1.0, 1.0)
        if k != "garage" and not (j == 2 and k == "den") and self.draw((j, "pitch")) < 0.33:
            pitch = {7.0: 3.055, 8.0: 3.52}[half]
            return (pitch * right, -pitch * right), (-pitch * 2.0, 0.0, pitch * 2.0)
        pitch = {7.0: 4.362, 8.0: 4.894, 9.0: 5.39, 10.0: 5.934}[half]
        return (pitch * right, 0.0, -pitch * right), tuple(r * pitch for r in (-1.5, -0.5, 0.5, 1.5))

    def glass(self):
        """Fit the old steel stops, leaving the full window clear."""
        k = self.kind
        if k in VISORS:
            for x, w, _, head in WINDOWS[k, 0][:2]:
                reach = 0.5 * w + 0.083
                self.install(self.owner, Seat(0, "fin_left", x - reach, head))
                self.install(self.owner, Seat(0, "fin_right", x + reach, head))
        if k == "bar":
            self.install(self.owner, Seat(0, "crest", -5.0, 7.268))
            self.install(self.owner, Seat(0, "long_crest", 3.4, 7.268))
        elif k == "garage":
            # The gable end provides clearance. The sloped roof already
            # crosses the two long sides directly above the glazing.
            self.install(self.owner, Seat(2, "long_crest", -3.2, 6.897))

    def quoins(self):
        """Join both street corners. Through the back lanes emphasise
        only a few of the yards, leaving their service runs exposed.
        """
        for j in range(4):
            k, half, _, h = dimensions(self.owner.part, j)
            if j == 3 and k == "diner":
                # The enamel blade hangs low alongside this corner.
                continue
            if j in (1, 2) and self.draw((j, "end")) < 0.55:
                continue
            if (j in (0, 3) and k in VISORS) or (k == "guild" and j == 3):
                name = "turn"
            elif k == "garage" or h < 7.5:
                name = "elbow"
            else:
                name = "corner"
            if self.install(self.owner, Seat(j, name, half)):
                self.ends.add(j)

    def stalls(self):
        """At most one wares display or sand trap per address. Give the
        street end of a side wall first choice. The end of a hung dryer
        must not graze a neighbouring shop or the nearest path.
        """
        k = self.kind
        feature = self.service
        self.features = {}
        first = self.draw("service", 1, 3)
        # Face 1 has the entrance at negative X. Face 3 reverses that.
        order = (first, 4 - first, 2)

        def try_one(name):
            for j in order:
                spots, _ = self.bays(j)
                for x in sorted(spots, reverse=j != 1):
                    if (j, x) in self.features or (j == 2 and k in ("den", "garage") and x != 0.0):
                        continue
                    if self.install(self.owner, Seat(j, name, x)):
                        self.features[j, x] = name
                        return

        try_one(feature)
        if k in ("guild", "den", "bar") and self.draw("cistern") < (0.93 if self.district == 6 else 0.52):
            try_one("hydria")

    def flank(self, j):
        k, half, _, h = dimensions(self.owner.part, j)

        def at(key, *choices):
            return self.draw((j, key), *choices)

        def add(name, x, lift=0.0):
            return self.install(self.owner, Seat(j, name, x, lift))

        tall = h > 7.5 and k != "garage"
        trade = k in ("garage", "den", "guild") or self.district in (2, 4, 5)
        blue = at("tiles") < (0.66 if self.district in (1, 3, 6) else 0.32)
        bays, jambs = self.bays(j)
        if k == "diner" and j == 2:
            # Awning, old kitchen equipment and high windows on the rear.
            # Only the side jambs clear the lamps and their cable trays.
            add("track", -1.783)
            add("track", 3.285)
            if 1 not in self.ends:
                add("splint", -7.223)
            if 2 not in self.ends:
                add("splint", 7.21)
            return

        # The upper chamber, wind fittings and opening below share a
        # datum on each bay. The individual arrangements follow the trade.
        service = "filterbank" if trade else "lattice"
        wood = "salt" if blue else "reed"
        normal = "comb" if blue else "ochre"
        rooms = ("lapis" if blue else "oriel", normal, "fan" if trade else normal)
        if at("stack") < 0.21:
            rooms = (normal, "fan" if trade else "oriel", "oriel" if trade else normal)
        windows = [service, wood, "lattice" if trade else "filterbank"]
        if at("gates") < 0.39:
            windows[1], windows[0] = windows[0], windows[1]
        if at("shade") < 0.29:
            windows[2] = "salt" if wood == "reed" else "reed"
        air = at("inlet", 0, 1)
        for i, x in enumerate(bays):
            intake = "throat" if (i + air) % 2 else "pantry"
            special = self.features.get((j, x))
            if special == "hydria":
                continue
            rear = j == 2 and k in ("garage", "den") and x != 0.0
            if tall:
                if special in ("arcade", "samovar"):
                    add("shroud", x, 4.671)
                else:
                    used = add(rooms[i], x, 0.113 if rear else 0.0)
                    if not used:
                        add(intake, x, 2.561)
            elif special not in ("arcade", "samovar"):
                # Keep large lateral windows on the garage above 4.60 m.
                if k == "garage" and j == 2 and x > 0.0:
                    add("fan", x - 1.811)
                elif i == 1 or special or at(("vent", i)) < 0.55:
                    part = "windpots" if trade and i == 1 else intake
                    add(part, x, 0.0 if k == "garage" else at("shelf", 0.0, 0.196))

            if rear or special:
                continue
            fitted = False
            if i == 1 or at(("base", i)) < 0.819:
                fitted = add(windows[i], x)
            elif not trade or at(("pipe", i)) < 0.72:
                # A short repair in a few deliberately unshuttered bays.
                # Offset the exposed return toward the original wall joint.
                self.repairs.append(Seat(j, "bypass", x + at(("chase", i), -0.493, 0.169, 0.372)))
            # The pull-out strainers run low. Keep their bottom collars
            # clear of the projecting stonework in the splash courses.
            if at(("weather", i)) < (0.427 if fitted else 0.761):
                repair = "drain" if windows[i] == "filterbank" or (trade and i == 1) else "coping"
                add(repair, x)

        for t, x in enumerate(jambs):
            if half - abs(x) < 1.6 and (j if x > 0 else (j - 1) % 4) in self.ends:
                continue
            if at(("wall", t)) < (0.19 if t in (0, len(jambs) - 1) else 0.29):
                continue
            flush = at(("depth", t)) < 0.589
            if k == "garage":
                # The steel frame already supplies the outside corner.
                if abs(x) > 6.7:
                    continue
                add("track", x, -0.721 if j == 2 else 0.0)
            elif tall:
                add("stave" if flush else ("channel" if trade else "pier"), x)
            else:
                add("splint" if flush else ("sill" if trade else "foot"), x)

    def dress(self):
        self.front()
        self.quoins()
        self.glass()
        self.stalls()
        for j in (1, 2, 3):
            self.flank(j)
        for seat in self.repairs:
            self.install(self.owner, seat)
        if self.kind in ("bar", "shop", "clinic"):
            level = VISORS[self.kind][0]
            for x in (-7.584, 7.584):
                self.install(self.owner, Seat(0, "shoe", x, level))


def layout(field, hosts=None):
    stock = variants(field.city.buildings)
    for owner in field.city.buildings if hosts is None else hosts:
        Workshop(owner, field.eligible, stock).dress()
