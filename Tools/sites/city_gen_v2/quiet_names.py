"""What each old inscription in Port Meridian becomes. A table only, no drawing.

Every row reads "look mark coat: titles". The five looks with writing use the
harbour hand for a name. Rows under PLAIN keep the real words, small, because a
traveller or a customer has to read them. See quiet_signs for the drawings.
"""

from __future__ import annotations

from collections import namedtuple
from functools import lru_cache
from zlib import crc32

Sign = namedtuple("Sign", "title look mark coat text plain turn")

# Names of houses, trades and stalls: a mark and one line of the harbour hand.
NAMES = """
timber delta cobalt: DELTA ARCADE
timber ridge cobalt: RIDGE ARCADE
timber kite cobalt: FLIGHT ARCADE
timber tree green: CEDAR ARCADE
timber house wine: UPTOWN ARCADE
timber star cobalt: CENTRAL ARCADE
timber sun wine: NEON ARCADE
timber crown wine: VICTORIA ARCADE
timber wave cobalt: ATLAS ARCADE
timber column green: CIVIC ARCADE
timber ship cobalt: ASTRA ARCADE
timber ridge green: SUMMIT ARCADE
enamel clock cobalt: TEMPO
timber needle wine: SELVEDGE
timber needle cobalt: IRON AND SILK
enamel grain green: CLEMENT
lintel petal green: ORCHID
blade gem cobalt: LUCENT
enamel cog wine: TRUNDLE
enamel broth wine: THIRD BELL TEA
ink clock cobalt: FINE INSTRUMENTS, CLOCK STUDIO, WATCHES, CLOCKS, ISOBAR
ink needle wine: FLIGHT TAILOR, FITTING ROOM, FINE CLOTH, SILK, FABRICS, TEXTILES, BOBBIN, LOOM
ink grain green: PROVISIONS, TASTING ROOM, GROCER, PANTRY, FLOUR, GRAIN, PULSES, SALT, SPICE OIL, OIL, OILS
ink petal green: APOTHECARY, CONSERVATORY, FLOWERS, CUT FLOWERS, ARBOUR, SEEDS, STEMS AND SEEDS, SEED ARCHIVE
ink gem cobalt: CRYSTAL CUTTER, LENS MAKER
ink cog wine: WORKSHOP SUPPLY, REPAIR BAY, WORKSHOP, WORKBENCH, IRON HALL, FERRY REPAIR, HOOP REPAIRS, CABLES, REPAIR, SHIP SERVICE, SHIPWRIGHTS
blade gem cobalt: STONES
blade clock cobalt: SERVICING
blade needle wine: PATTERNS
blade grain green: KITCHEN
blade petal green: REMEDIES
blade cog wine: STORES
pennant kite wine: KITES
pennant loaf wine: GRAND BAZAAR
low optic cobalt: OPTICS, LONG VIEW, OBSERVATION
low harp wine: STRINGS, MUSIC
ink harp wine: OCTAVE, HARP HALL
low loaf wine: BAKERY, BREAD, NIGHT BAKERS, PASTRY HALL, BREAD COFFEE
ink loaf wine: HEARTH
low jar cobalt: POTTERY, CERAMICS, CROCKERY, TABLEWARE, PRESERVES, HONEY, BUTTER
ink jar cobalt: CONE TEN
low broth wine: TEAHOUSE, TEA, TEA BLENDS, COFFEE, INFUSIONS, NOODLES, DINER, PEEL, MOSS, ROAST TEA, RICE SOUP, SPICE TEA, MOSS EMBER, PEEL RAIN
ink broth wine: CASSIA, TEA HOUSE, SAFFRON KITCHEN, SUNDIAL TEA, SAFFRON TEA, DOCK DINER, BAY DINER, CAFE, NOODLE LANE
low book cobalt: BOOKS, PRINTS, PAPER, COLLECTION, FIRST EDITION, ARTIST PROOFS, JOURNAL, CITY EDITION, FRONT PAGE, CITY DESK
ink book cobalt: MARGIN, MAKERS BOOK, PAPER LOFT, THE PRESS, PRESS, TIDE EDITIONS, CITY GUIDE, FOLIO, FOLIO DESK, PUBLIC ARCHIVE
low lamp wine: LIGHTS, LANTERNS, NIGHT LIGHTS
ink lamp wine: PENUMBRA, THE LANTERN SHOP, THE LANTERN ROOM, LANTERN HOUSE, LANTERN ROOM, NIGHT SKY
low garden green: NURSERY, HERBS, PRODUCE, FRUITS, CITRUS, ORCHARD, PLANTS, SPICES, DYES, SEED, ROOT, LEAF, BLOOM, THE GRAFT ROOM
ink garden green: LEAF LAB, SEA GARDEN, GLASS GARDENS, HYDRO DOME, FLOWER MARKET, SPICE QUAY
low splice cobalt: RADIOS, RECORDS, RED VINYL, ARDEN SOUND
ink splice cobalt: RELAY, LOW TIDE
low star cobalt: ORRERIES
ink star cobalt: EPICYCLE
low sun cobalt: WEATHER
ink sun cobalt: DAYMARK, SUNDIAL, SUNRISE
low petal wine: SWEETS
ink petal wine: SUGAR ICE
ink kite wine: SKY FIN, STARLING, SKYLARK, STARLING POST
enamel book cobalt: ARDEN LIBRARY
lintel column cobalt: THE VAULTS
lintel tree green: GARDEN COURT
lintel tern cobalt: TERN
ink tern cobalt: TERN HOUSE
lintel house cobalt: REGENT HOTEL, PARK SUITES
ink house cobalt: HOTEL AZUR, MARINER, BLUE ROOM, SUITES, LOUNGE, PILOTS CLUB, MOON TIDE, CANTINA
ink column cobalt: PARLIAMENT, GUILD HOUSE, TRADE GUILD, OLD EXCHANGE, THE EXCHANGE, EXCHANGE, GUILD, AVENTINE, CONSULATE
ink wave cobalt: THE RIBBON, SAILING CHARTS, LAGUNA HOUSE, CONFLUENCE, CRESCENT BAY, CRESCENT
ink crown cobalt: SAFFRON, SAFFRON NIGHT MARKET, CROWN BAZAAR, BAZAAR, SYNTH MARKET, GALLERIA
ink post cobalt: RIVER MAIL, LETTER ROOM, POSTMASTER, EAST SORTING OFFICE, SPECIAL DELIVERY
ink ridge cobalt: THE WORLDS OF HELION, RIDGE LINE, MISTRAL
ink star wine: ARDEN, KHARIS, CINDER, BRANNOCH, HELION, EMBER, LUMEN, SKY COURT, THE GATES, SOLARIUM
ink wave cobalt: MERIDIAN, PORT MERIDIAN, MERIDIAN WINTER GARDEN
ink ship cobalt: CAPITAL, CAPITAL QUAY, COAST, OLD FERRY, ASTER, BEACON, CORAL, DAWN, HARBOR FRESH, BAIT, COLD STORE
ink column wine: CONCORD, ATLAS WALK, ARCHIVE, SCIENCES
"""

# Marks without any writing.
MARKS = """
stair: UP, DOWN, STAIRS
post: POST, LETTER
ship: CQ
petal: WG
house: SLEEP
dye: WASH, LAUNDRY
arrow: WALK, WALKWAY, STAND CLEAR
star: N
"""

# Real words, small, with a line symbol in front.
PLAIN = """
tram: METRO, COAST LINE, CITY LINES, TICKETS, STATION, EAST MARKET METRO, NEON MARKET STATION, BAY LINE, COAST LINE CITY WALK, EXPRESS AND COAST LINE, NIGHT EXPRESS, UPTOWN, UPTOWN EAST, ARCADE EXPRESS, BOARD, EXPRESS, Q1, BAY, QUAY, WAIT, CONCORD CAPITOL, FOUNDRY, FOUNDRY DOCKS, HILLSIDE, CROWN QUAY, CAPITOL, EAST PORT, HARBOUR, RIVER NORTH, MIDTOWN WEST, WEST HARBOUR, WEST RIDGE, WATERFRONT, GRAND CENTRAL, WEST COVE, MIDTOWN SOUTH, WATERFRONT EXCHANGE, NORTH HILLS, NEON MARKET, UPTOWN NORTH, STARPORT, EAST COAST, WEST COAST, TAXI, WINTER GARDEN, EAST ARCADE, TO APRON
ferry: FERRY, FERRIES, TIDE LINE, THE TIDE LINE, FERRY TO CROWN QUAY, BAY CRUISE, VIA EAST MARKET, RIVER STEPS, WATERBUS, BAY FERRIES, STAY ABOARD TO RETURN, TIDES HIGHPORT, FERRY LIFT BERTHS
ship: DEPARTURES, CAPITAL DEPARTURES, FLIGHT DECK, HIGHPORT, MERIDIAN HIGHPORT, STARLING POST FREE FLIGHTS, SPICE PIER, PIER, HANGAR TRAIN BERTH, WINDOW SEAT FREE FLIGHT, SKY POST, FIRST FLIGHT
berth: MAIN TERMINAL, TERMINAL, CAPITAL BERTHS, BERTHS, ARRIVALS, STAIRS TO BERTH 01, CROWN QUAY BERTH 01, HARBOUR OFFICE, PORT OFFICE, PILOT REGISTRY, CHECK IN, CHECK OUT, RIM TRANSFER, EXPRESS TO BERTHS, TRANSFER
lift: LIFT, GARDEN LIFT, LANTERN LIFT, LIFT AND BERTHS
bridge: BRIDGE, SKY BRIDGE, BRIDGE TO STATION, THE NEW CROSSING, KITCHEN TURN RIGHT
stair: SAFFRON STEPS, UPPER TERRACE, CIVIC STEPS, ROOF
bridge: RAIL WALK
gate: EXIT, WAY OUT, FINISH, CUSTOMS, WEST MARKET, EAST MARKET, EAST WALK, MARKET, SHOPS, ARCADE, INFORMATION, PRECINCT, LOBBY, RECEPTION
post: AIR MAIL, INBOUND, LOCAL, SORTING, OUTGOING, OUTBOX, PARCEL OFFICE, LEFT LUGGAGE, BAGGAGE, DISPATCH, FREIGHT AND MAIL, POST OFFICE, CITY MAIL, CIVIC MAIL, CIVIC POST, FOLIO POST, FOLIO VAN, POST ROOM, PICK UP, COLLECT AT CURB
book: READING, READING ROOM, CIVIC READING ROOM, LIBRARY, LIBRARY 14, LAND SURVEYS, TIDE TABLES, BEFORE ARCHIVE WAY, ARCHIVE WAY, FIRST SURVEY 2178, RESTORATION, PHOTO LAB, FLIGHT LOGS, LOG
dye: LOW WATER, HIGH WATER
house: HOMES, ROOMS, GUEST, HOTEL
tree: GARDEN
broth: BREAKFAST
star: CLINIC, FIRST AID, INTAKE VITALS
crown: CROWN
cog: WORKS, YARD, ORE TERMINAL, EAST FOUNDRY
wave: DOCKS, ADMIRALTY
house: FLATS
optic: LABS
tree: ATRIUM
jar: BREWERY
crown: EMBASSY
column: CIVIC, WEST EXCHANGE
ship: SKYPORT, OUTER REACH
berth: BLUE YARD
tram: EXPRESS CROWN QUAY, 01 DIRECT
arrow: MIND THE STEP, DOORS OPEN, NEXT CROWN QUAY, NEXT EAST ARCADE, NEXT PARLIAMENT, NEXT WINTER GARDEN
"""

# Written in full wherever they point the way instead of naming a front.
DESTINATIONS = {"TERN HOUSE", "MAKERS BOOK", "ARDEN LIBRARY", "GLASS GARDENS", "PARLIAMENT", "CRESCENT BAY",
                "THE EXCHANGE", "FOLIO", "RIDGE LINE", "SEA GARDEN", "SAFFRON", "CAPITAL", "COAST", "RIVER MAIL",
                "OLD FERRY", "HARBOR FRESH", "SUITES", "LOUNGE", "BAZAAR", "CANTINA", "GUILD", "EXCHANGE", "DINER",
                "BAKERY", "ARCHIVE", "REPAIR", "ASTER", "BEACON", "CORAL", "DAWN", "EMBER"}

# Places which are plain on a line sign, but sign their own gate by hand.
FRONTS = {"CROWN QUAY": "crown", "WINTER GARDEN": "petal", "UPTOWN EAST": "ridge", "HIGHPORT": "ship", "SPICE PIER": "wave",
          "MAIN TERMINAL": "ship", "HARBOUR OFFICE": "wave", "GARDEN LIFT": "petal", "LANTERN LIFT": "lamp"}

_BY_NUMBER = (("GATE", "berth"), ("BERTH", "berth"), ("APRON", "ship"), ("LIBRARY", "book"), ("PHOTO", "book"),
              ("ROOMS", "house"), ("GARDEN", "garden"), ("CANOPY", "tree"), ("RECEPTION", "house"), ("LANTERN", "lamp"),
              ("ORCHARD", "tree"), ("EAST", "arrow"), ("PRESS", "book"), ("CONCORD", "tram"), ("WATERFRONT", "tram"),
              ("LINE", "tram"), ("COAST", "tram"), ("EXPRESS", "tram"), ("SHUTTLE", "ferry"), ("SKYLARK", "ship"), ("WELLHOUSE", "dye"))


def _rows(text):
    for row in text.strip().splitlines():
        head, names = row.split(":", 1)
        for name in names.split(","):
            yield " ".join(name.split()), head.split()


@lru_cache(None)
def _tables():
    names = {t: h for t, h in _rows(NAMES)}
    marks = {t: h[0] for t, h in _rows(MARKS)}
    plain = {t: h[0] for t, h in _rows(PLAIN)}
    return names, marks, plain


@lru_cache(None)
def find(title):
    t = " ".join(title.upper().split())
    turn = crc32(t.encode()) & 0xFFFF
    names, marks, plain = _tables()
    if t.replace(" ", "").isdigit():
        if " " in t:  # a run of door numbers
            return Sign(t, "ink", None, "cobalt", t, True, turn)
        return Sign(t, "count", None, "cobalt", t, True, turn)
    if len(t) == 1 and t != "N":  # a point of the compass or a pigeonhole
        return Sign(t, "count", None, "cobalt", t, True, turn)
    if t in marks:
        return Sign(t, "ink", marks[t], "cobalt", "", True, turn)
    if t in names:
        look, key, coat = names[t]
        return Sign(t, look, key, coat, "" if look in ("lintel", "pennant") else t, False, turn)
    if t in plain:
        return Sign(t, ("ink", "low", "ink")[turn % 3], plain[t], "cobalt", t, True, turn)
    if len(t) == 3 and t[1:].isdigit():  # platform bays W01, E05
        return Sign(t, "ink", None, "cobalt", t, True, turn)
    if any(c.isdigit() for c in t):
        key = next((k for s, k in _BY_NUMBER if s in t), "berth")
        return Sign(t, "ink", key, "cobalt", t, True, turn)
    # Unlisted titles stay readable: small plain words and no symbol.
    return Sign(t, "ink", None, "cobalt", t, True, turn)
