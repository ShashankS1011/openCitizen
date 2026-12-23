"""Colour keys for the orbital workwear collection, shared by Unreal and Blender.

Values are display sRGB. Surface order is also the contract for the second UV set.
Keep the surface index stable when adding materials to this list.
"""
from __future__ import annotations

import math
import os

# role, sRGB, roughness, metallic, weave amplitude, emission in scene-linear units
SWATCHES = (
    ("Drill",     "264352", .69, .00, 1.,    .00),
    ("Knit",      "131e28", .82, .00, 1.26,  .00),
    ("Seal",      "151b20", .50, .02, .10,   .00),
    ("Shell",     "e3dace", .36, .20, .14,   .00),
    ("Accent",    "dc6429", .39, .12, .22,   .00),
    ("Web",       "373e41", .74, .02, 1.4,   .00),
    ("Metal",     "9d9a8f", .31, .83, .08,   .00),
    ("Insert",    "34434a", .33, .62, .06,   .00),
    ("Label",     "e3ebdf", .41, .14, .50,   .00),
    ("Signal",    "4ae8e7", .23, .08, .00,   2.0),
    ("Panel",     "07272f", .19, .56, .00,   .00),
    ("Leather",   "322e2b", .59, .00, .24,   .00),
    ("Piping",    "87948c", .40, .15, .8,    .00),
    ("Second",    "486574", .60, .01, .94,   .00),
    ("Trouser",   "3a3833", .78, .00, 1.1,   .00),
    ("Hide",      "4a3b30", .57, .00, .24,   .00),
)
SWATCH_INDEX = {spec[0]: i for i, spec in enumerate(SWATCHES)}

# Distinctive, recognizable colours for each line of work. One shader and
# one draw section per suit even with the contrasting hardware and status LEDs.
PROFILES = {
    "flight_pilot": ("pressure", "273b45", "bdb6a5", "de5c23", "465863", "a0f0eb"),
    "pilot":        ("pressure", "233e4c", "e4dcc9", "e5642d", "4b6574", "4ae8e7"),
    "guard":        ("watch",    "242d38", "445462", "c99649", "363f47", "86d7ff"),
    "dock_master":  ("quay",     "3d4549", "e0a039", "ece1c1", "666a60", "ffe08d"),
    "engineer":     ("service",  "455053", "ba6441", "f7cb52", "6d756c", "99edcd"),
    "mechanic":     ("service",  "594339", "cb7b3a", "e9dbc0", "7c6050", "b0ffe1"),
    "colonist":     ("ranger",   "555643", "aeae91", "db9e42", "89816d", "b8e3c2"),
    "medbay_medic": ("aid",      "235657", "e4e8db", "ce443b", "407a72", "99ffdd"),
    "trader":       ("carrier",  "42525c", "a88557", "e4d5bd", "78898e", "ffc76a"),
    "merchant":     ("wrap",     "553643", "844451", "d0bc91", "715266", "ffd192"),
    "averagemale":   ("street",   "354949", "6f806e", "e4a861", "5a6b65", "dfbe85"),
    "averagefemale": ("carrier",  "4c3840", "bf794d", "deb98c", "7e5550", "b9e2dc"),
    "heavysetmale":  ("carrier",  "364751", "d8bd91", "b89254", "566776", "a3e2dc"),
    "heavysetfemale":("wrap",     "304052", "487777", "cfaa73", "476476", "fddc96"),
    "shortmale":     ("ranger",   "64443b", "c49861", "bd7950", "896454", "d5e6d0"),
    "shortfemale":   ("street",   "414054", "7f7569", "e9c59c", "6a6376", "c6d9ec"),
    "tallmale":      ("court",    "21354a", "647488", "baa77b", "435468", "e5c472"),
    "tallfemale":    ("ranger",   "585741", "ae886c", "bd7e49", "818164", "b6e1cc"),
    "officer":      ("court",    "303c49", "acb8be", "cda065", "1e2731", "b5dbff"),
    "meridian_citizen_a": ("street", "37384c", "6d719d", "cfe2f2", "646276", "e1bbff"),
    "senate_aide":  ("court",    "563641", "e1d8ce", "c49852", "79606d", "ffc569"),
}


CIVILIAN = frozenset(("ranger", "carrier", "wrap", "street", "court", "frontier"))
FORMS = {name.lower(): name for name in (
    "AverageFemale", "AverageMale", "HeavysetFemale", "HeavysetMale",
    "ShortFemale", "ShortMale", "TallFemale", "TallMale")}

# Travellers' padded jackets use a darker proofed yoke over a lighter
# canvas front. The brass pass pinned to the left pocket faces the desk.
TRAVEL_FORMS = tuple(FORMS) + ("meridian_citizen_a", "colonist")
for index, body in enumerate(TRAVEL_FORMS):
    PROFILES["transit_" + body] = (
        ("ranger", "42302c", "987451", "ecb46c", "396567", "81c8cd"),
        ("ranger", "133539", "897363", "e79451", "697365", "d0eae0"),
        ("ranger", "3e312f", "997959", "edac62", "7f4034", "e7ba8f"),
        ("ranger", "192737", "957144", "eb884a", "49677a", "9fe1d4"),
        ("ranger", "412835", "b48359", "d8a76c", "974335", "ffe9bb"),
        ("ranger", "343332", "ceb892", "e18541", "635854", "bcecee"),
    )[index % 6]


# The house colours are shared by the two lounges and the transfer kiosk.
# Each uniform is cut over its own assembled figure, including the two
# individually sculpted hosts. Reuse the twill response for apron canvas.
SERVICE_FORMS = tuple(FORMS) + ("trader", "merchant", "dock_master")
for index, body in enumerate(SERVICE_FORMS):
    PROFILES["host_" + body] = (
        ("court", "d8c7a2", "b98648", "eec67c", "77382d", "ffde9a"),
        ("court", "d2cec0", "ae8151", "efc98a", "254147", "ffde9a"),
        ("court", "b8b8a4", "ac7944", "e4c798", "492535", "ffde9a"),
    )[index % 3]


# Independent packet crews share the cut of a reinforced, strapped
# waistcoat, but choose their own shirting and the colour of the facing.
PACKET_FORMS = tuple(FORMS) + ("colonist", "trader", "pilot")
for index, body in enumerate(PACKET_FORMS):
    PROFILES["packet_" + body] = (
        ("carrier", "a29b80", "a87741", "d89f5a", "362e2c", "fbdcb4"),
        ("carrier", "777f83", "a36c57", "bc7246", "252e33", "adedd9"),
        ("carrier", "997059", "956042", "d0b184", "453328", "efc672"),
        ("carrier", "71796a", "977b65", "ba693f", "30252c", "f9ab71"),
    )[index % 4]


# Independent dyers at Mos Karris. The wrapped stole and sash use the
# second cloth. Keep the pale edging separate from the metal clasps.
CARAVAN_FORMS = tuple(FORMS) + ("trader", "merchant", "colonist", "senate_aide", "meridian_citizen_a")
for index, body in enumerate(CARAVAN_FORMS):
    PROFILES["caravan_" + body] = (
        ("wrap", "b69169", "ac7043", "efd082", "72313b", "eec477"),
        ("wrap", "d4bb90", "976536", "f6c677", "2d5959", "fbdcb4"),
        ("wrap", "43354b", "ab7352", "f1d2ae", "b9583e", "ffedbc"),
        ("wrap", "855b39", "b38d64", "dbc18e", "343e55", "f9ab71"),
        ("wrap", "393f43", "b87342", "e5cca3", "9f6436", "fac478"),
        ("wrap", "aa8055", "725035", "f4c87c", "523551", "ade2dd"),
        ("wrap", "64645c", "ba7c5a", "fee5b6", "8c472f", "e8c7a7"),
    )[index % 7]


# The exchange clerks wear a short, open-front greatcoat with a metal
# guild tally. Use matte moleskin beside the lighter turned facing.
EXCHANGE_FORMS = tuple(FORMS) + ("trader", "merchant")
for index, body in enumerate(EXCHANGE_FORMS):
    PROFILES["exchange_" + body] = (
        ("court", "1f484a", "b08d45", "e4ca88", "8d6c50", "ffd39e"),
        ("court", "523847", "925230", "ffc477", "c89f6d", "b1fcff"),
        ("court", "253850", "bd8352", "f2d697", "965331", "9cddea"),
        ("court", "46302a", "8e6440", "fece71", "b89d74", "cbecec"),
        ("court", "2d434e", "9d6c45", "cbdedc", "507778", "ffcd78"),
    )[index % 5]


# Three departments. The dock jacket belongs to the named dispatcher.
# Workshop and record-room staff may come from the whole visiting cast.
PORT_FORMS = {
    "quay": ("dock_master",),
    "shop": ("mechanic", "engineer", *FORMS),
    "folio": ("medbay_medic", "senate_aide", "engineer", *FORMS),
}
PROFILES["quay_dock_master"] = ("court", "1d3249", "b99453", "e2bb74", "586779", "bfe4ec")
for index, body in enumerate(PORT_FORMS["shop"]):
    PROFILES["shop_" + body] = (
        ("ranger", "ab4927", "e6b079", "efdbb0", "413836", "ffb567"),
        ("ranger", "546364", "c0743f", "eac077", "29343d", "98e5ca"),
        ("ranger", "926033", "cb994e", "e7c999", "3d3330", "fbd396"),
        ("ranger", "30535b", "bd7447", "e0af83", "383937", "9ddad7"),
    )[index % 4]
for index, body in enumerate(PORT_FORMS["folio"]):
    PROFILES["folio_" + body] = (
        ("court", "542137", "af8153", "d8bb89", "977862", "fddbb1"),
        ("court", "194642", "ae835b", "e4bc84", "758781", "ffdeb0"),
        ("court", "33314b", "c09359", "e6ca93", "84778a", "ffe4c1"),
    )[index % 3]


# Specify the two broad areas of cloth separately from clasps and hardware.
# The body and the shoulder yoke need a value break even in shadow under
# the arcades. Keep the small metal and signal colours of each occupation.
DYE_PAIRS = {
    # shirt or sleeves, outer panel
    "averagemale": ("193432", "477564"), "averagefemale": ("381c29", "99522d"),
    "heavysetmale": ("1c3447", "49667c"), "heavysetfemale": ("16253c", "226462"),
    "shortmale": ("60251c", "9b5736"), "shortfemale": ("30213f", "625580"),
    "tallmale": ("11283d", "345473"), "tallfemale": ("323520", "7b703e"),
    "meridian_citizen_a": ("202345", "635188"), "colonist": ("303621", "6c743e"),
    "medbay_medic": ("0c494b", "178073"), "pilot": ("0e2e41", "2f596f"),
    "flight_pilot": ("152c3a", "34546a"), "trader": ("1a3041", "316772"),
    "merchant": ("441626", "813849"), "officer": ("21334c", "0b1a2e"),
    "mechanic": ("51251c", "9c5433"), "dock_master": ("23303b", "46636c"),
    "engineer": ("1f3a44", "466967"), "guard": ("152131", "334251"),
    "senate_aide": ("541328", "8b4e50"),
}
for body, dyes in zip(TRAVEL_FORMS, (
    ("52231c","245861"), ("073039","52623a"), ("382019","9e4c27"),
    ("121b2c","27587a"), ("32152a","952d26"), ("402921","937044"),
    ("192739","28686b"), ("133449","8b3531"), ("422416","905432"),
    ("192a32","52705f"),
)):
    DYE_PAIRS["transit_"+body] = dyes

for role, (shirt, panel) in DYE_PAIRS.items():
    line, _, shell, accent, _, signal = PROFILES[role]
    PROFILES[role] = line, shirt, shell, accent, panel, signal


# Hired hands aboard the player's own ship. One livery for the whole crew, on
# every figure that signs on in a bar: the sealed deck suit, without the pack.
CREW_FORMS = tuple(FORMS) + ("dock_master", "mechanic", "trader", "guard", "engineer",
                             "pilot", "merchant", "colonist", "medbay_medic", "meridian_citizen_a", "senate_aide")
for body in CREW_FORMS:
    PROFILES["crew_" + body] = ("deck", "26313a", "a9b2b3", "e0682c", "4d5f6a", "8fe9ee")


# The watch: the guard's own armour on the other builds, so a patrol is not one face four times over.
WATCH_FORMS = tuple(f for f in FORMS if not f.startswith("heavyset")) + ("colonist",)
for body in WATCH_FORMS:
    PROFILES["watch_" + body] = PROFILES["guard"]


# Lived-in clothes for the ports, outposts and working decks (frontier_tailoring.py): worn natural
# dyes. Half of them undyed or earth, half with a colour that still reads across a street.
# shirt, hard trim, note, outer layer, trousers, light leather
FRONTIER_CLOTH = (
    ("9b8f7a", "8f8a7c", "3f6a6c", "6c3d2c", "3b3a36", "4f3d2e"),   # undyed, rust
    ("57646c", "8d8672", "b98a45", "2e3941", "4a4335", "3b3027"),   # slate blue, deep blue
    ("a99d86", "91897a", "a4552f", "434936", "43392f", "584632"),   # cream, moss
    ("927140", "8b8d88", "35504f", "413127", "33383a", "463930"),   # ochre, dark brown
    ("485e5d", "8a8272", "b5663a", "5e4b38", "2f3334", "392f29"),   # petrol, earth
    ("623531", "908b7f", "c08a3e", "36393a", "5a5241", "493a2f"),   # oxblood, charcoal
    ("97a4a6", "8f8877", "9a3f2e", "574659", "3a3a40", "5e4b38"),   # pale grey, plum
    ("b1a68d", "877f70", "b5663a", "2d4342", "4d4639", "40352c"),   # sand, petrol
    ("8c5840", "8f8a7c", "8fa08c", "5e5a4c", "37342f", "4f3d2e"),   # terracotta, putty
    ("3e4555", "91897a", "c08a3e", "7b6c54", "3d342c", "584632"),   # indigo, sand
    ("6b6d49", "8a8272", "9a3f2e", "60452d", "363a3b", "392f29"),   # olive, saddle brown
    ("4b4e4d", "908b7f", "6f8f8a", "826634", "2f3032", "463930"),   # charcoal, mustard
)
FRONTIER_FORMS = tuple(f for f in FORMS if not f.startswith("heavyset")) + (
    "pilot", "guard", "dock_master", "engineer", "mechanic", "colonist", "medbay_medic",
    "trader", "merchant", "meridian_citizen_a", "senate_aide")
FRONTIER_CUTS = ("rigger", "drifter", "broker", "hand", "tunic", "fitter", "tabard")
# Cut and drawn, but their models are not exported yet: only their own builds see them. Empty this when they are.
PENDING_CUTS = () if os.environ.get("SPACEGAME_PENDING_CUTS") else ("tunic", "fitter", "tabard")
FRONTIER_WEAR = {}
for index, body in enumerate(FRONTIER_FORMS):
    for turn, cut in enumerate(FRONTIER_CUTS):
        if cut in PENDING_CUTS:
            continue
        shirt, trim, note, outer, trouser, hide = FRONTIER_CLOTH[(index*5 + turn*7) % len(FRONTIER_CLOTH)]
        # The coat's sleeves are the shirt's: one dye for both. So are the tunic's; an overall is one cloth, that of the trousers.
        PROFILES[cut + "_" + body] = ("frontier", trouser if cut == "fitter" else outer if cut in ("broker", "tunic") else shirt, trim, note, outer, "ffcf8f")
        FRONTIER_WEAR[cut + "_" + body] = (trouser, hide)

# The infirmaries: the long tunic in one off-white with a coral note over deep green trousers. No armour, no air pack.
AID_FORMS = WATCH_FORMS + ("medbay_medic",)
for body in AID_FORMS:
    PROFILES["aid_" + body] = ("frontier", "a9ada1", "7f8a86", "b0503f", "a9ada1", "ffcf8f")
    FRONTIER_WEAR["aid_" + body] = ("1f4746", "3b3a36")


# In sunlight the film curve washes middling dyes out to pastels: terracotta came out salmon. A denser dye is darker and
# deeper in one. SpaceMetaHuman.cpp (-PriorClothTone) and M_StreetPeople know the number too.
DYE_DEPTH = 1.17


def finish_profile(role: str) -> tuple[float, float, float]:
    """Yarn type, pigment density, variation at worn edges."""
    yarn, density, worn = _finish(role)
    return yarn, density*DYE_DEPTH, worn


def _finish(role: str) -> tuple[float, float, float]:
    line = PROFILES[role][0]
    if line == "frontier":
        return (1. if role.startswith("broker_") else 3.), 1., .24
    if role.startswith("caravan_") or line == "wrap":
        return 2., .96, .26
    if role.startswith("folio_") or line == "court":
        return 1., 1.08, .06
    if role.startswith(("transit_", "packet_")) or line in ("street", "ranger", "carrier"):
        return 3., 1.02, .16
    return 0., 1.04, .10


def local_wear(role: str) -> bool:
    """UV2 follows hands, hems, elbows and knees on the dressed body."""
    return role == "flight_pilot" or role.partition("_")[0] in PORT_FORMS


def form_name(role: str) -> str:
    prefix, _, body = role.partition("_")
    if prefix in PORT_FORMS:
        role = body
    role = role.removeprefix("transit_").removeprefix("flight_").removeprefix("host_").removeprefix("packet_").removeprefix("caravan_").removeprefix("exchange_").removeprefix("crew_").removeprefix("watch_")
    if prefix in FRONTIER_CUTS or prefix == "aid":
        role = body
    return FORMS.get(role, role)


def aged(hex_colour: str, room: float = .058) -> str:
    """The dye after some years of sun and washing. Weak colours stay, strong ones lose most of what is over `room`
    (chroma in OKLab), and pink, violet and turquoise lean to clay, slate and verdigris."""
    r, g, b = linear(hex_colour)
    l, m, s = (v ** (1/3) for v in (.4122*r+.5363*g+.0515*b, .2119*r+.6807*g+.1074*b, .0883*r+.2817*g+.6300*b))
    light, x, y = .2105*l+.7936*m-.0041*s, 1.9780*l-2.4286*m+.4506*s, .0259*l+.7828*m-.8087*s
    strong, hue = math.hypot(x, y), math.degrees(math.atan2(y, x)) % 360.

    def near(middle, width):
        return max(0., 1.-abs((hue-middle+180.) % 360.-180.)/width)
    # (yellow, ochre and rust are what earth pigments do anyway: they may keep more)
    kept = room*(1.+.75*near(66., 50.))
    if strong > kept:
        # (paler alone would turn orange into salmon)
        light -= .9*(strong-kept)
        hue += min(12., 160.*(strong-kept))*near(45., 30.)
        strong = kept+(strong-kept)*.28
    strong *= 1.-.40*near(325., 55.)-.18*near(205., 40.)-.22*near(285., 40.)
    hue += 38.*near(0., 45.)+26.*near(335., 40.)-22.*near(205., 40.)-16.*near(285., 40.)
    x, y = strong*math.cos(math.radians(hue)), strong*math.sin(math.radians(hue))
    l, m, s = (v ** 3 for v in (light+.3963*x+.2158*y, light-.1056*x-.0639*y, light-.0894*x-1.2915*y))
    out = (4.0767*l-3.3077*m+.2310*s, -1.2684*l+2.6098*m-.3413*s, -.0042*l-.7034*m+1.7076*s)
    return "".join(f"{round(255.*min(1., max(0., 12.92*v if v <= .0031308 else 1.055*v ** (1/2.4)-.055))):02x}" for v in out)


# The knitted front under the long coat. It was one mint for everybody, and four such people stood in one street.
KNITS = ("b9ab90", "4f342f", "3d4851", "8d6b3b", "64705c", "33373a", "8f6a5b")


def palette(role: str) -> dict[str, tuple]:
    line, textile, shell, accent, second, signal = PROFILES[role]
    if line != "pressure":
        textile, shell, accent, second = aged(textile), aged(shell), aged(accent, .075), aged(second)
    choices = {"Drill": textile, "Shell": shell, "Accent": accent, "Second": second, "Signal": signal}
    if role in FRONTIER_WEAR:
        choices["Trouser"], choices["Hide"] = FRONTIER_WEAR[role]
    if role.startswith("broker_") and role[7:] in FRONTIER_FORMS:
        choices["Piping"] = KNITS[list(FRONTIER_FORMS).index(role[7:]) % len(KNITS)]
    return {name: (choices.get(name, colour), roughness, metal, weave, light)
            for name, colour, roughness, metal, weave, light in SWATCHES}


def linear(hex_colour: str) -> tuple[float, float, float]:
    def channel(v):
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return tuple(channel(int(hex_colour[i:i + 2], 16) / 255.) for i in range(0, 6, 2))


# The wear of an ordinary working coat. SpaceMetaHuman.cpp gives everybody their own (OutfitWearAmount).
USUAL_WEAR = .35


def worn_colour(name: str, pigment, edge: float, hollow: float, yarn, wear: float = USUAL_WEAR) -> tuple[float, float, float]:
    """What the near figure's shader (import_orbital_workwear.py) makes of a dye on average, its textures at their means.
    The distant figures are painted with it: rubbed knees and boots are three times as light as their dye alone, and people
    changed colour as one walked up to them. Whoever changes that shader changes this too."""
    def smooth(v, a, b):
        t = min(1., max(0., (v-a)/(b-a)))
        return t*t*(3.-2.*t)
    weave = SWATCHES[SWATCH_INDEX[name]][4]
    hide = name == "Hide"
    grain = min(1., weave)
    hard = 0. if hide else 1.-smooth(grain, .24, .48)
    shut = min(1., smooth(hollow, .022, .76)+.05)
    scuff = .30
    rub = min(1., (.32+wear)*edge*(.22+.78*scuff))
    dust = wear*(.46*shut+.19*scuff+.03)
    hardware = 0. if hide else 1.-grain
    bare = min(1., edge*edge*(wear+yarn[2])*(.6+.8*scuff))
    woven = smooth(grain, .41, .89)
    out = []
    for dye, metal_c, dirt, thread in zip(pigment, (.33, .301, .261), (.16, .122, .082), (.76, .61, .46)):
        c = dye*(1.-.05*grain)*(.89 if hide else 1.)*(1.-(.27+.31*hard)*shut)
        rubbed = (c*1.34+.028)*(1.-hardware)+metal_c*hardware
        c += (rubbed-c)*.82*rub
        c += (dirt-c)*.34*dust
        cloth = max(c, .0007)**(yarn[1]*1.045)*(.87+.21*bare)*(1.-.10*min(1., 1.64*shut))+.075*bare*thread
        out.append(min(1., max(0., c+(cloth-c)*woven)))
    return tuple(out)
