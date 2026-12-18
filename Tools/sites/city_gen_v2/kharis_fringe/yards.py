"""Workyards at the old north, east, south and salvage roads."""

from .earth import Plot


def landmarks():
    # Station number, position and headings measured in the fitted site frame.
    for trade, rows in {
        "water": [
            ("gallery", 146.0, 349.0, -8.0),
            ("dewcomb", 167.0, 344.0, -17.0),
            ("dewcomb", 307.0, 321.0, 149.0),
            ("gallery", 327.0, 342.0, 24.0),
            ("dewcomb", -222.0, 337.0, 171.0),
            ("gallery", -247.0, 338.0, 146.0),
        ],
        "exchange": [
            ("exchange", 146.0, -392.0, 81.0),
            ("exchange", -252.0, -353.0, 21.0),
        ],
        "repair": [
            ("keel", -436.0, -231.0, 57.0),
            ("keel", -462.0, 45.0, 77.0),
        ],
    }.items():
        for row in rows:
            yield Plot(*row, trade)


# Local wind direction kinks behind the surviving wall buttresses. Leave
# clear gaps between banks so the shadow never traces a new outer ring.
BANKS = (
    ((-208.0, 312.0), 18.0, 81.0, 9.0, 1.82, 0.63),
    ((-167.0, 433.0), 24.0, 74.0, 9.0, 1.77, -1.96),
    ((-12.0, 365.0), 26.0, 61.0, 7.8, 1.36, 0.17),
    ((143.0, 333.0), -6.0, 51.0, 7.0, 1.78, -2.3),
    ((349.0, 288.0), -29.0, 64.0, 8.2, 2.74, 0.84),
    ((320.0, 370.0), 54.0, 49.0, 7.0, 1.62, 2.67),
    ((408.0, 223.0), 19.0, 69.0, 8.4, 2.36, 1.98),
    ((457.0, -142.0), -133.0, 81.0, 11.0, 2.43, 1.6),
    ((297.0, -319.0), 193.0, 79.0, 9.0, 2.79, -1.63),
    ((186.0, -350.0), 11.0, 82.0, 10.8, 2.11, -0.48),
    ((-281.0, -322.0), -34.0, 62.0, 7.1, 1.87, -0.53),
    ((-386.0, -256.0), -15.0, 77.0, 9.5, 2.17, 2.11),
    ((-452.0, 16.0), 71.0, 78.0, 9.0, 2.45, -1.64),
    ((-440.0, 142.0), 44.0, 58.0, 8.7, 2.34, -2.236),
)


# Starting at the filter houses and rounding the east wall clockwise.
# Values are in the old survey coordinates, never radial slots around a centre.
# Each cluster follows its own earlier road. The names are planning labels.
SECTIONS = {
    "watchgate": (
        ("pan", 123.0, 350.0, 16.0),
        ("still", 164.0, 359.0, -33.0),
        ("header", 142.0, 338.0, 14.0),
        ("header", 179.0, 349.0, -62.0),
        ("bank", 124.1, 336.3, -20.4),
        ("shale", 150.0, 360.0, 22.0),
        ("shale", 190.0, 349.0, 34.0),
        ("still", 107.0, 360.0, 11.0),
    ),
    "basin": (
        ("pan", 305.1, 342.8, 141.4),
        ("pan", 325.0, 319.0, 19.0),
        ("pan", 340.2, 331.3, -46.4),
        ("still", 331.0, 308.0, 11.0),
        ("still", 340.0, 316.0, 9.0),
        ("still", 301.0, 360.0, 24.0),
        ("header", 343.0, 303.0, 133.0),
        ("header", 295.0, 331.0, 71.0),
        ("header", 319.0, 367.0, 31.0),
        ("bank", 344.9, 349.3, 45.8),
        ("rampart", 314.0, 305.0, -22.0),
        ("rampart", 332.0, 356.0, 29.0),
        ("bank", 292.2, 313.5, 54.7),
        ("shale", 355.0, 326.0, 36.0),
        ("shale", 294.6, 348.3, 84.8),
        ("shale", 310.0, 372.0, 5.0),
        ("bank", 353.1, 302.3, 74.6),
        ("header", 318.8, 329.8, 165.9),
    ),
    "basin_outer": (
        ("header", 356.0, 271.0, 17.0),
        ("still", 371.0, 277.0, 23.0),
        ("pan", 385.0, 269.0, -36.0),
        ("rampart", 377.0, 255.0, -32.0),
        ("bank", 410.0, 237.0, -45.0),
        ("shale", 396.0, 257.0, 16.0),
        ("pan", 426.0, 211.0, -17.0),
        ("header", 431.6, 223.8, 25.9),
        ("still", 415.6, 218.3, -182.2),
        ("bank", 454.0, 164.0, 48.0),
        ("shale", 457.0, 180.0, 39.0),
        ("header", 468.0, 159.0, 91.0),
    ),
    "windward": (
        ("still", -205.0, 333.0, 189.0),
        ("still", -198.0, 341.0, 211.0),
        ("pan", -225.0, 356.0, 38.0),
        ("pan", -249.0, 358.0, -171.0),
        ("header", -258.0, 326.0, 39.0),
        ("header", -216.0, 321.0, 11.0),
        ("header", -186.4, 342.8, 6.9),
        ("bank", -177.9, 333.8, -42.6),
        ("rampart", -240.0, 320.0, 23.0),
        ("rampart", -268.9, 333.8, -54.6),
        ("shale", -184.0, 353.0, 17.0),
        ("shale", -215.8, 349.3, 59.6),
        ("shale", -281.0, 292.0, 64.0),
    ),
    "well": (
        ("still", -24.0, 357.0, 53.0),
        ("header", -36.0, 351.0, 191.0),
        ("bank", -21.0, 369.0, 179.0),
        ("shale", -16.0, 342.0, 13.0),
        ("pan", -45.0, 362.0, -61.0),
        ("header", -35.4, 371.3, -31.2),
    ),
    "ropewalk": (
        ("screen", 133.7, 360.2, 164.8),
        ("casks", 159.0, 338.0, -18.0),
        ("casks", -237.0, 346.0, -34.0),
        ("casks", -202.0, 352.0, 27.0),
        ("screen", -220.0, 326.0, 183.0),
        ("casks", 317.0, 353.0, 114.0),
        ("reel", 315.9, 313.1, 146.1),
        ("kiln", 309.0, 389.0, 177.0),
        ("casks", 322.8, 389.6, 17.4),
        ("bank", 301.0, 403.0, 7.0),
        ("shale", 299.0, 378.0, -18.0),
        ("shale", 363.0, 264.0, 11.0),
    ),
    "east_sluice": (
        ("kiln", 459.0, 144.0, -47.0),
        ("pan", 479.1, 149.3, 35.6),
        ("still", 479.8, 163.3, 11.2),
        ("screen", 469.1, 140.3, -121.4),
        ("shale", 450.0, 171.1, 75.0),
        ("header", 481.0, 130.0, 72.0),
    ),
    "rigging": (
        ("derrick", 472.0, -132.0, -81.0),
        ("exchange", 463.0, -156.0, -132.0),
        ("rampart", 484.2, -143.1, 55.4),
        ("hall", 439.0, -161.0, -41.0),
        ("cowl", 461.6, -120.7, -18.2),
        ("reel", 470.0, -119.0, 14.0),
        ("screen", 462.0, -136.0, 99.0),
        ("bank", 452.2, -170.7, 142.6),
        ("shipment", 465.0, -174.0, 173.0),
        ("screen", 471.9, -175.9, 50.1),
        ("shale", 454.0, -140.0, -73.0),
        ("bank", 463.0, -199.0, 27.0),
        ("rampart", 483.0, -92.0, 39.0),
        ("shale", 460.0, -185.0, 62.0),
        ("shipment", 486.0, -100.0, -53.0),
        ("header", 491.6, -76.2, 84.9),
        ("shale", 478.0, -111.0, 78.0),
    ),
    "sump": (
        ("pan", 410.0, -214.0, 48.0),
        ("header", 402.0, -202.0, 54.0),
        ("header", 415.0, -198.0, 41.0),
        ("bank", 421.1, -216.7, 49.6),
        ("still", 431.0, -199.0, -47.0),
        ("shale", 390.0, -218.0, 19.0),
        ("header", 443.0, -205.0, -14.0),
        ("shale", 422.0, -191.0, 117.0),
        ("bank", 401.0, -231.0, -11.0),
    ),
    "stripping": (
        ("derrick", 338.0, -291.0, 143.0),
        ("keel", 320.6, -291.0, 143.4),
        ("kiln", 343.0, -278.0, 134.0),
        ("hall", 316.8, -304.6, -50.5),
        ("rampart", 345.8, -304.6, 152.5),
        ("rampart", 314.6, -269.5, 108.7),
        ("screen", 328.0, -277.9, -7.0),
        ("shipment", 327.2, -271.7, 57.8),
        ("bank", 334.0, -312.0, 171.0),
        ("shale", 350.2, -288.1, 16.4),
        ("cowl", 323.6, -316.8, 141.4),
        ("cowl", 310.2, -312.5, 97.7),
        ("cowl", 315.1, -321.6, 174.3),
        ("screen", 304.8, -304.2, 88.9),
        ("reel", 338.8, -282.7, 134.2),
        ("reel", 322.2, -282.2, 40.7),
        ("shipment", 305.0, -295.0, -21.0),
        ("shale", 366.0, -282.0, 37.0),
        ("header", 353.0, -267.0, 58.0),
        ("shale", 293.0, -314.0, 7.0),
        ("cowl", 300.2, -318.5, 25.7),
        ("shale", 320.0, -256.0, 39.0),
    ),
    "lookout": (
        ("still", 259.0, -364.0, -70.0),
        ("pan", 265.0, -378.0, -29.0),
        ("header", 250.0, -372.0, -53.0),
        ("bank", 246.0, -386.0, 161.0),
        ("shale", 272.0, -368.0, -67.0),
        ("bank", 257.0, -354.0, -1.0),
        ("shale", 229.0, -365.0, 73.0),
    ),
    "salttrail": (
        ("hall", 163.0, -377.0, 159.0),
        ("kiln", 180.0, -386.0, 122.0),
        ("hall", 144.0, -422.0, -23.0),
        ("screen", 132.0, -396.0, 95.0),
        ("screen", 171.0, -408.0, -46.0),
        ("shipment", 164.0, -388.0, -27.0),
        ("casks", 169.2, -392.7, -26.4),
        ("casks", 151.0, -415.0, 66.0),
        ("bank", 129.0, -419.9, 50.1),
        ("bank", 124.0, -379.0, -47.0),
        ("rampart", 143.0, -366.0, 167.0),
        ("rampart", 191.5, -395.5, 66.9),
        ("reel", 175.1, -394.7, 131.6),
        ("shale", 207.0, -417.0, -48.0),
        ("reel", 135.6, -410.2, 55.9),
        ("bank", 169.0, -431.0, -16.0),
        ("pan", 197.6, -377.2, -13.1),
        ("shale", 191.0, -366.0, 6.0),
        ("shale", 117.0, -409.0, 91.0),
        ("shale", 188.0, -439.0, 25.0),
        ("screen", 155.9, -400.9, 77.1),
        ("shipment", 161.1, -401.7, 161.6),
        ("shale", 134.5, -357.8, -147.2),
        ("shale", 102.8, -390.0, 38.5),
        ("screen", 169.0, -417.0, -48.0),
        ("bank", 194.0, -430.0, 23.0),
    ),
    "oldroad": (
        ("screen", -269.1, -350.2, -64.5),
        ("kiln", -278.1, -351.2, 79.5),
        ("bank", -281.1, -364.9, 16.1),
        ("rampart", -306.0, -324.0, 52.0),
        ("shipment", -265.0, -344.8, 115.4),
        ("shipment", -243.0, -362.0, 17.0),
        ("casks", -234.0, -353.0, 48.0),
        ("screen", -239.0, -346.0, 108.0),
        ("casks", -268.0, -358.0, 21.0),
        ("shale", -217.0, -355.0, -27.9),
        ("shale", -296.0, -355.0, 22.0),
        ("header", -303.0, -341.0, -41.0),
        ("shale", -246.3, -338.5, 14.7),
        ("shale", -225.0, -358.0, -44.0),
    ),
    "breakers": (
        ("derrick", -417.0, -223.0, -91.0),
        ("hall", -414.0, -254.0, -14.0),
        ("cowl", -423.4, -238.8, 18.4),
        ("cowl", -411.8, -238.2, 15.3),
        ("rampart", -437.0, -249.0, 17.0),
        ("casks", -442.0, -222.0, 61.0),
        ("reel", -424.0, -248.0, 76.0),
        ("screen", -449.0, -234.0, -113.0),
        ("screen", -414.4, -245.8, -7.6),
        ("shipment", -426.0, -232.0, -25.9),
        ("bank", -411.0, -267.0, 26.0),
        ("bank", -389.0, -240.0, 76.0),
        ("shale", -453.0, -227.0, 16.0),
        ("shale", -401.0, -213.0, -76.0),
        ("cowl", -405.0, -226.0, 63.0),
        ("screen", -402.0, -256.0, 57.0),
        ("shale", -390.0, -256.0, 177.0),
        ("cowl", -389.4, -264.8, 51.4),
        ("shale", -391.0, -286.0, 39.0),
        ("header", -382.0, -273.0, 34.0),
    ),
    "crossing": (
        ("hall", -457.9, 27.3, -4.4),
        ("bank", -444.0, 46.0, 86.0),
        ("cowl", -473.0, 51.0, -77.0),
        ("cowl", -474.0, 39.0, -72.0),
        ("reel", -452.0, 36.0, 3.0),
        ("screen", -469.9, 24.3, 77.6),
        ("casks", -453.3, 57.2, -22.2),
        ("shale", -463.0, 63.0, -27.0),
        ("bank", -459.0, 81.0, 34.0),
        ("shale", -467.5, 18.5, 76.9),
        ("rampart", -453.0, -30.0, -127.0),
        ("shale", -468.0, -32.0, 118.0),
        ("shale", -453.0, -18.0, 41.0),
        ("bank", -444.0, -83.0, 64.0),
        ("header", -471.0, -99.0, 18.0),
        ("shale", -478.0, -112.0, 21.0),
        ("header", -482.0, -93.0, -31.0),
    ),
    "far_rise": (
        ("still", -436.0, 132.0, 123.0),
        ("pan", -428.0, 149.0, 34.0),
        ("header", -444.0, 150.0, -65.0),
        ("bank", -424.0, 167.0, 52.0),
        ("header", -422.0, 130.0, 68.0),
        ("shale", -415.0, 178.0, -18.0),
        ("shale", -427.0, 117.0, -161.0),
        ("shale", -447.0, 94.0, 47.0),
    ),
}


# A load occupies real space beneath its host shelter. Key by host type
# and its surveyed site X. Interior positions and headings are local to it.
LOADS = {
    ("exchange", 146.0): (
        ("casks", 4.89, 4.01, -4.0),
        ("shipment", 4.64, -4.86, 3.0),
        ("reel", -5.1, -4.52, 88.0),
    ),
    ("exchange", 463.0): (("shipment", -4.74, 4.01, 180.0), ("casks", 4.68, -3.91, 3.5)),
    ("exchange", -252.0): (("reel", 5.32, 4.47, 91.0), ("shipment", -4.78, -4.89, 178.0)),
    ("keel", -436.0): (("reel", -3.92, 0.04, 90.0), ("shipment", 3.96, -0.225, -90.0)),
    ("keel", 320.6): (("reel", 3.76, -0.27, -90.0), ("casks", -3.76, 0.29, 90.0)),
    ("keel", -462.0): (("reel", -3.69, 0.507, 90.0),),
}


def placements(layout):
    """Keep a changed source from silently shuffling or omitting a yard."""

    def place(plot, limits):
        error = layout.add(plot, gap=limits[0], quiet=limits[1], limit=limits[2])
        if error:
            raise ValueError(f"Conflict in {plot} at {error}")

    for plot in landmarks():
        place(plot, (1.8, 1.6, 1.64))
    # Clear gap to other structures in the new yard, margin on top of
    # the old-city and traffic reservations, maximum initial grade error.
    clear = {
        "shale": (0.62, 0.81, 1.11),
        "bank": (0.91, 1.04, 1.19),
        "header": (0.921, 1.21, 1.31),
        "still": (1.39, 1.54, 1.17),
        "rampart": (1.13, 1.34, 1.52),
        "pan": (1.38, 1.66, 1.33),
        "reel": (0.71, 0.81, 1.27),
        "casks": (0.71, 0.81, 1.27),
    }
    for trade, rows in SECTIONS.items():
        for row in rows:
            place(Plot(*row, trade), clear.get(row[0], (1.72, 1.51, 1.62)))
    return layout.accepted


def fill(layout):
    """Produce interior loads at the same level as their host, after grading."""
    from .earth import Seat

    loads = []
    owners = set()
    for parent in layout.accepted:
        p = parent.plan
        key = (p.name, p.x)
        if key not in LOADS:
            continue
        if key in owners:
            raise ValueError(f"Ambiguous shelter {key}")
        owners.add(key)
        for name, x, y, yaw in LOADS[key]:
            a, b = p.frame((x, y))
            seat = Seat(
                Plot(name, round(float(a), 4), round(float(b), 4), round(p.yaw + yaw, 4), p.trade),
                layout.boxes[name],
            )
            seat.foot = parent.foot
            loads.append((seat, parent))
    if set(LOADS) != owners:
        raise ValueError("A shelter is missing")
    return loads
