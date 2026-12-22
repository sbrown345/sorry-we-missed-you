"""What happens in each level: the script, the looks, and the words. bake.py turns it into resources."""

# crew is who the boss calls in.
# The order is the watch's numbering. Everything before BARREL shoots, bites or explodes at the hero.
KINDS = ["SOLDIER", "TROOPER", "SHIELD", "DOG", "GUNQUAD", "QUAD", "COURIER",
         "BARREL", "CRATE", "INTERN", "TOILET", "SELFIE", "DECKCHAIR", "VACUUM", "SEAGULL", "GOOSE", "CABIN", "COW", "MONKEY",
         "GATE", "SAY", "BOSS", "LAND"]

# Where an event puts its thing: past the right edge, past the left edge, or at a place in the level.
RIGHT, LEFT, AT = range(3)


def right(when, kind, *offsets, up=0):
    return [(when, kind, RIGHT, o, up) for o in offsets or (0,)]


def left(when, kind, *offsets, up=0):
    return [(when, kind, LEFT, o, up) for o in offsets or (0,)]


def at(when, kind, *places):
    """places are (x, row). A walker or a prop drops onto the first surface below its row."""
    return [(when, kind, AT, x, y) for x, y in places]


def gate(when):
    return [(when, "GATE", 0, 0, 0)]


def say(when, line):
    return [(when, "SAY", 0, line, 0)]


def boss(when):
    return [(when, "BOSS", 0, 0, 0)]


PIER = [
    *at(0, "BARREL", (520, 300), (700, 300)), *at(0, "CRATE", (742, 300), (660, 190)),
    *right(0, "SOLDIER", 0, 60), *right(40, "SOLDIER", 30),
    *say(60, "GOOD MORNING, DEAR. DO GO HOME."),
    *right(150, "SOLDIER", 0), *right(170, "SOLDIER", 20), *right(190, "SOLDIER", 70), *right(230, "GUNQUAD", 40, up=150),
    *gate(300),
    *at(300, "SEAGULL", (1180, 110)), *at(560, "SOLDIER", (1180, 130)),
    *right(320, "SOLDIER", 0), *right(330, "SOLDIER", 50), *right(340, "QUAD", 90, 150, up=120),
    *at(480, "INTERN", (1000, 130)), *at(500, "BARREL", (1030, 280), (1070, 280)),
    *right(560, "TROOPER", 0), *right(580, "SOLDIER", 30, 80),
    *gate(660),
    *at(690, "CABIN", (1390, 280)), *at(700, "BARREL", (1250, 280), (1292, 280), (1334, 280)),
    *right(760, "SOLDIER", 0, 44), *right(780, "SHIELD", 88), *right(800, "COURIER", 30, up=190), *right(820, "GUNQUAD", 160, up=130),
    *gate(900),
    *at(1080, "BARREL", (1640, 300)), *at(1080, "CRATE", (1690, 300)), *at(1140, "SOLDIER", (1840, 150)), *right(1130, "SOLDIER", 0, 50), *right(1160, "TROOPER", 20),
    *say(1180, "THAT FURNACE IS FOR RETURNS."),
    *gate(1240),
    *at(1300, "BARREL", (1840, 300), (1885, 300), (1930, 300), (1975, 300)), *at(1320, "SELFIE", (2090, 300)), *at(1500, "INTERN", (2000, 120)),
    *right(1400, "SOLDIER", 0, 40, 80, 120), *right(1430, "SHIELD", 170), *right(1440, "TROOPER", 60), *right(1460, "QUAD", 60, 130, 220, up=140),
    *gate(1520),
    *at(1640, "BARREL", (2200, 300), (2245, 300)), *right(1700, "DOG", 0, 90), *right(1740, "GUNQUAD", 0, 110, up=150),
    *at(1720, "SOLDIER", (2300, 130)), *at(1800, "VACUUM", (2330, 300)),
    *gate(1900),
    *at(2020, "BARREL", (2560, 300), (2602, 300)), *at(2020, "INTERN", (2480, 300)), *right(2060, "SOLDIER", 0, 40, 80, 120, 160),
    *right(2100, "COURIER", 40, up=200), *right(2120, "TROOPER", 100),
    *gate(2200),
    *at(2300, "DECKCHAIR", (2790, 300)), *at(2320, "BARREL", (2850, 300), (2892, 300), (2934, 300)), *right(2360, "SOLDIER", 0, 45),
    *right(2380, "TROOPER", 90), *right(2390, "DOG", 150, 220), *right(2400, "GUNQUAD", 60, 200, up=150),
    *gate(2560),
    *at(2700, "CRATE", (3080, 300), (3130, 300)), *say(2800, "HAVE YOU READ THE TERMS, DEAR?"),
    *boss(2985),
]

# The roof of a freight train. Everything that can fall off, does.
TRAIN = [
    *at(0, "SOLDIER", (330, 270)), *right(0, "SOLDIER", 0),
    *say(40, "TRAINS ARE FOR PARCELS."),
    *at(150, "BARREL", (605, 310)), *right(180, "SOLDIER", 0, 60), *at(300, "TROOPER", (782, 270)),
    *right(330, "QUAD", 20, 90, up=170),
    *gate(470),
    *at(600, "CRATE", (1027, 360)), *at(640, "TROOPER", (1195, 255)), *at(660, "SELFIE", (1248, 360)), *at(680, "SOLDIER", (1150, 360)), *at(700, "BARREL", (1262, 360)),
    *right(720, "GUNQUAD", 0, up=180),
    *gate(860),
    *at(980, "CRATE", (1450, 340)), *at(1060, "INTERN", (1540, 280)), *at(1100, "SOLDIER", (1651, 230), (1738, 340)), *at(1140, "CRATE", (1757, 170)),
    *right(1150, "DOG", 0), *right(1180, "COURIER", 40, up=230), *right(1200, "SOLDIER", 0, 50),
    *gate(1390),
    *at(1500, "COW", (2060, 280)), *at(1500, "BARREL", (1968, 280)), *say(1520, "PLEASE DON'T FEED THE COW."), *at(1540, "SOLDIER", (2155, 280)),
    *right(1600, "SOLDIER", 0, 40), *right(1640, "GUNQUAD", 0, 100, up=190),
    *gate(1800),
    *at(1850, "BARREL", (2316, 350)), *at(1880, "DECKCHAIR", (2400, 350)), *at(1940, "CABIN", (2560, 350)), *at(2000, "SOLDIER", (2621, 350)), *at(2010, "GOOSE", (2640, 350)),
    *right(2060, "SHIELD", 0), *right(2080, "QUAD", 0, 80, 160, up=190),
    *gate(2230),
    *at(2380, "SOLDIER", (2890, 270)), *at(2400, "VACUUM", (3019, 270)), *right(2440, "SOLDIER", 0, 40, 90), *right(2500, "DOG", 30, 110),
    *say(2520, "THIS IS THE QUIET COACH."),
    *gate(2640),
    *at(2720, "CRATE", (3182, 265)), *at(2740, "INTERN", (3260, 265)), *at(2760, "BARREL", (3341, 370)), *at(2780, "DOG", (3259, 370)), *at(2800, "TROOPER", (3427, 265)),
    *right(2840, "SOLDIER", 0, 50), *right(2880, "COURIER", 40, up=230), *right(2900, "GUNQUAD", 0, 90, up=190),
    *gate(3050),
    *at(3120, "CRATE", (3590, 340), (3640, 340)), *say(3300, "NEXT DAY AIR IS EARLY."),
    *boss(3610),
]

# Two storeys of jungle ruin with a server room in the cellar.
TEMPLE = [
    *at(0, "MONKEY", (376, 330)), *right(0, "SOLDIER", 0, 60), *at(20, "CRATE", (270, 280)),
    *say(60, "YOU HAVE LEFT THE ROAD MAP."),
    *at(200, "SOLDIER", (620, 450), (760, 450)), *right(240, "DOG", 0), *at(300, "BARREL", (840, 655), (890, 655)), *at(320, "SHIELD", (900, 655)),
    *at(330, "SOLDIER", (740, 215)), *right(360, "QUAD", 20, 100, up=200),
    *gate(480),
    *at(560, "INTERN", (1010, 525)), *at(600, "TROOPER", (1100, 655)), *at(620, "SOLDIER", (1090, 375), (1240, 450)), *at(640, "MONKEY", (1215, 300)),
    *right(700, "GUNQUAD", 0, 80, up=200),
    *gate(800),
    *at(980, "SOLDIER", (1480, 455)), *at(1000, "CRATE", (1480, 250)), *right(1060, "COURIER", 40, up=220), *at(1100, "BARREL", (1545, 455)),
    *say(1120, "MIND THE GARBAGE COLLECTION."),
    *at(1200, "SOLDIER", (1690, 290)), *right(1260, "QUAD", 0, 70, 140, up=220),
    *gate(1420),
    *at(1560, "MONKEY", (1940, 290)), *at(1660, "DOG", (2120, 455)), *at(1700, "BARREL", (2140, 285)), *at(1760, "COW", (2560, 655)),
    *at(1800, "SOLDIER", (2330, 455), (2400, 455)), *right(1840, "SOLDIER", 0, 50), *at(1860, "INTERN", (2325, 365)),
    *right(1900, "SHIELD", 0), *right(1920, "TROOPER", 40), *right(1960, "GUNQUAD", 0, 90, up=220),
    *gate(2060),
    *at(2160, "CRATE", (2530, 515), (2660, 580)), *right(2200, "DOG", 0, 70, 140), *right(2230, "SOLDIER", 20, 60), *at(2260, "VACUUM", (2720, 655)),
    *say(2400, "HE'S MORE SCARED OF YOU. NO?"),
    *gate(2560),
    *boss(2745),
]

# Straight up. The numbers here are how far the camera has climbed.
TOWER = [
    *at(0, "SOLDIER", (330, 2560), (440, 2560)), *at(0, "BARREL", (610, 2560)), *at(0, "CRATE", (90, 2360)),
    *say(30, "THE STAIRS ARE FOR STAFF."),
    *at(20, "SOLDIER", (560, 2495)), *at(60, "SOLDIER", (610, 2235)), *at(80, "GUNQUAD", (120, 2260)),
    *at(200, "SOLDIER", (290, 2095)), *at(220, "CRATE", (70, 2025)), *at(230, "DECKCHAIR", (140, 2025)), *at(300, "BARREL", (620, 1955)), *at(300, "SOLDIER", (580, 1955)),
    *at(380, "QUAD", (60, 1880), (600, 1860)),
    *at(420, "SOLDIER", (280, 1815)), *at(560, "SOLDIER", (300, 1675)),
    *say(620, "FLOOR 13 DOES NOT EXIST."),
    *at(640, "SELFIE", (80, 1600)), *at(680, "TROOPER", (300, 1530)), *at(720, "BARREL", (440, 1460)), *at(740, "SOLDIER", (560, 1460)), *at(780, "GUNQUAD", (120, 1360)),
    *at(840, "CRATE", (440, 1315)), *at(850, "SOLDIER", (560, 1315)), *at(900, "SHIELD", (300, 1240)), *at(900, "BARREL", (365, 1240)), *at(920, "INTERN", (60, 1240)),
    *at(1080, "SOLDIER", (360, 1060)), *at(1120, "CRATE", (580, 990)), *at(1130, "TOILET", (510, 990)), *at(1150, "SOLDIER", (50, 970)), *at(1220, "QUAD", (560, 860), (600, 800)),
    *at(1260, "SOLDIER", (360, 880)), *say(1380, "MY DOOR IS ALWAYS CLOSED."),
    *at(1420, "TROOPER", (380, 700)), *at(1480, "SOLDIER", (560, 630)), *at(1540, "VACUUM", (360, 560)), *at(1600, "INTERN", (140, 495)), *at(1600, "GUNQUAD", (520, 440)),
    *at(1700, "CRATE", (90, 340), (560, 340)),
    *say(1950, "YOU'RE LEAVING FINGERPRINTS."),
    *boss(2140),
]

LEAD = 14
FLIGHT = LEAD * 168

# A flight to the data centre, and then on foot.
CLOUD = [
    *say(60, "THAT DRONE IS A LEASE."),
    *right(120, "QUAD", 0, 60, up=120), *right(260, "GUNQUAD", 0, up=190), *right(340, "COURIER", 0, up=230), *right(420, "QUAD", 0, 50, 100, up=60),
    *right(560, "SEAGULL", 0, up=200), *right(620, "GUNQUAD", 0, 90, up=100), *right(720, "QUAD", 0, 40, 80, 120, up=220),
    *right(880, "COURIER", 0, up=140), *right(960, "GUNQUAD", 0, 60, up=220), *right(1040, "QUAD", 0, 45, 90, up=100), *say(1100, "WE ARE EXPERIENCING HEROES."),
    *right(1200, "SEAGULL", 0, 70, 130, up=170), *right(1300, "GUNQUAD", 0, 70, 140, up=150), *right(1420, "QUAD", 0, 40, 80, 120, 160, up=200),
    *right(1560, "COURIER", 0, up=200), *right(1640, "GUNQUAD", 0, 80, up=110), *right(1760, "QUAD", 0, 60, 120, 180, up=140),
    (FLIGHT + 10, "LAND", 0, 0, 0),
    *at(FLIGHT + 20, "BARREL", (FLIGHT + 461, 285)), *at(FLIGHT + 40, "SOLDIER", (FLIGHT + 506, 215)), *at(FLIGHT + 60, "GOOSE", (FLIGHT + 600, 315)),
    *at(FLIGHT + 280, "CRATE", (FLIGHT + 782, 330), (FLIGHT + 917, 265)), *right(FLIGHT + 300, "SOLDIER", 0, 40), *at(FLIGHT + 360, "DECKCHAIR", (FLIGHT + 922, 330)),
    *right(FLIGHT + 380, "SHIELD", 20), *at(FLIGHT + 420, "BARREL", (FLIGHT + 1027, 330)),
    *gate(FLIGHT + 520),
    *at(FLIGHT + 620, "SOLDIER", (FLIGHT + 1171, 195)), *at(FLIGHT + 640, "TROOPER", (FLIGHT + 1152, 330)), *right(FLIGHT + 660, "DOG", 0, 90),
    *gate(FLIGHT + 760),
    *at(FLIGHT + 860, "BARREL", (FLIGHT + 1344, 290)), *say(FLIGHT + 880, "THE FUN IS MANDATORY."), *at(FLIGHT + 900, "SELFIE", (FLIGHT + 1421, 195)), *at(FLIGHT + 960, "INTERN", (FLIGHT + 1603, 290)),
    *at(FLIGHT + 1000, "SOLDIER", (FLIGHT + 1658, 220)), *right(FLIGHT + 1020, "SOLDIER", 0, 50, 100), *right(FLIGHT + 1060, "COURIER", 30, up=230), *at(FLIGHT + 1080, "CRATE", (FLIGHT + 1728, 290)),
    *gate(FLIGHT + 1220),
    *at(FLIGHT + 1440, "SHIELD", (FLIGHT + 1949, 330)), *at(FLIGHT + 1480, "BARREL", (FLIGHT + 2016, 330)), *at(FLIGHT + 1520, "SOLDIER", (FLIGHT + 2102, 200)),
    *right(FLIGHT + 1540, "TROOPER", 0), *right(FLIGHT + 1560, "GUNQUAD", 0, 90, up=200), *at(FLIGHT + 1600, "VACUUM", (FLIGHT + 2261, 260)),
    *right(FLIGHT + 1640, "DOG", 0, 70), *right(FLIGHT + 1660, "QUAD", 0, 60, 120, up=210),
    *gate(FLIGHT + 1800),
    *at(FLIGHT + 1860, "CRATE", (FLIGHT + 2371, 330), (FLIGHT + 2550, 250)), *at(FLIGHT + 2100, "BARREL", (FLIGHT + 2707, 330)),
    *boss(FLIGHT + 2430),
]

MISSIONS = {
    "pier": dict(
        title=["PIER", "PRESSURE"], tip="SIGNING IS OPTIONAL", boss="TERMS & CONDITIONS", split=9,
        far=dict(rows=205, bottom=312, parallax=96, speed=0, loop=0), void=0x101828, crew=["SOLDIER", "QUAD"], script=PIER),
    "train": dict(
        title=["TRACK &", "TRACE"], tip="DO NOT LEAN OUT. JUMP.", boss="NEXT DAY AIR", start=[60, 343],
        far=dict(bottom=466, parallax=40, speed=90, loop=1600, exposure=2.0, haze=(0.42, 0.24, 0.34)), void=0x1A1024, crew=["QUAD"], script=TRAIN),
    "temple": dict(
        title=["TEMPLE", "RUNTIME"], tip="NO EXCEPTIONS", boss="PYTHON", start=[90, 470],
        far=dict(bottom=466, parallax=80, speed=0, loop=0, exposure=2.0, haze=(0.12, 0.28, 0.22)), void=0x0C1C18, crew=[], script=TEMPLE),
    "tower": dict(
        title=["ELEVATOR", "PITCH"], tip="GOING UP. UNINVITED.", boss="STREAK FREE", start=[60, 2582],
        far=dict(bottom=466, parallax=36, speed=0, loop=0, exposure=1.9, haze=(0.24, 0.12, 0.36)), void=0x141028, crew=["QUAD"], script=TOWER,
        route=[[430, 2510], [330, 2440], [175, 2372], [245, 2306], [400, 2250], [335, 1690], [160, 1618], [235, 1546], [430, 1474], [360, 1402], [435, 1330], [365, 1258],
               [305, 717], [485, 648], [410, 579], [240, 510], [310, 441], [360, 356]]),
    "cloud": dict(
        title=["HEAD IN", "THE CLOUD"], tip="ALL DATA IS CARRY-ON", boss="M.U.M.", start=[110, 300], lead=LEAD,
        far=dict(bottom=466, parallax=60, speed=40, loop=1600, exposure=2.0, haze=(0.42, 0.26, 0.38)), void=0x1A1430, crew=["QUAD", "GUNQUAD"], script=CLOUD),
}


def events(mission):
    lines = []
    out = []
    order = sorted(range(len(mission["script"])), key=lambda i: mission["script"][i][0])
    for i in order:
        when, kind, mode, x, y = mission["script"][i]
        if kind == "SAY":
            lines.append(x)
            x = len(lines) - 1
        out.append([when, KINDS.index(kind), mode, x, y])
    crew = {k for _, k, *_ in mission["script"] if KINDS.index(k) < KINDS.index("GATE")} | set(mission["crew"])
    if "CABIN" in crew:
        crew.add("TOILET")
    return {"list": out, "say": lines, "cast": sorted(map(KINDS.index, crew))}
