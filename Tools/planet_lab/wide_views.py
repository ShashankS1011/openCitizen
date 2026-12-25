"""Writes Source/SpaceGame/Private/SpacePlanetViewsWide.h: where the fixed cameras of SpacePlanetViews.h stand on the worlds of full size.
wide_views.py <rows of more/match_views find>...  Cameras that shared one place and one way of looking share one again, so that every height shows the
same country: that of the best likeness among those below 1,500 m. Rows that name both places themselves (bWide) are left alone."""
import re, sys
P = "Source/SpaceGame/Private/"
text = open(P + "SpacePlanetViews.h").read()
split = text.index("Tracks[] = {")
found = {}
for path in sys.argv[1:]:
    for line in open(path):
        q = line.split()
        if len(q) > 7: found[(q[0], q[1])] = (float(q[3]), float(q[4]), float(q[5]), float(q[6]), q[7])
pattern = re.compile(r'\{(\d+), TEXT\("([^"]+)"\), FSpaceSystem::(Home|Kharis), ([^{}]*)\}')
groups, kept, lost = {}, 0, []
for m in pattern.finditer(text):
    stage, name, world, rest = m.groups()
    track = m.start() > split
    if "bWide" in rest: continue
    v = [float(x.strip().rstrip("f")) for x in rest.split(",")[:4]]
    groups.setdefault((world, v[0], v[1], v[2]), []).append((stage, name, v[3], track))
# The film places (-PlanetFilmAt) that no camera above has: stage 1 in views_rows.txt.
for line in open("Tools/planet_lab/views_rows.txt"):
    q = line.split()
    if q and q[0] == "1" and not any(k[0] == {"arden": "Home", "kharis": "Kharis"}[q[2]] and k[1] == float(q[3]) and k[2] == float(q[4]) for k in groups):
        groups[({"arden": "Home", "kharis": "Kharis"}[q[2]], float(q[3]), float(q[4]), float(q[5]))] = [(q[0], q[1], float(q[6]), False)]
rows = []
for (world, lat, lon, heading), cameras in groups.items():
    have = [(found[(s, n + ("@track" if t else ""))], eye) for s, n, eye, t in cameras if (s, n + ("@track" if t else "")) in found]
    if not have: lost += [n for _, n, _, _ in cameras]; continue
    low = [f for f, eye in have if eye <= 1500. and f[4] != "kept"]
    if not low: kept += len(cameras); continue
    best = min(low, key=lambda f: f[3])
    if abs(best[0] - lat) + abs(best[1] - lon) < 1e-4: kept += len(cameras); continue
    rows.append((world, lat, lon, heading, best, [n for _, n, _, _ in cameras]))
out = ["#pragma once\n", "#include \"SpacePlanetViews.h\"\n", "/**", " * Where the fixed cameras of SpacePlanetViews.h stand once Arden and Kharis have their full size: places whose picture is most like the old one.",
       " * Written by Tools/planet_lab/wide_views.py; whoever adds a camera without a place of its own here looks at the same degrees as before.", " */",
       "namespace SpacePlanetViews", "{", "\tstruct FWidePlace { int32 World; double Lat, Lon, Heading, ToLat, ToLon, ToHeading; };",
       "\tinline const FWidePlace WidePlaces[] = {"]
for world, lat, lon, heading, b, names in rows:
    out.append("\t\t{FSpaceSystem::%s, %s, %s, %s, %.5f, %.5f, %.1f}, // %s%s" % (world, repr(lat), repr(lon), repr(heading), b[0], b[1], b[2], ", ".join(dict.fromkeys(names)), "" if b[3] < .4 else " (not very like)"))
out += ["\t};", "", "\ttemplate <class T> void StandWide(T& One)", "\t{", "\t\tif (!bWide) { return; }", "\t\tfor (const FWidePlace& P : WidePlaces)", "\t\t{",
        "\t\t\tif (P.World == One.World && P.Lat == One.Lat && P.Lon == One.Lon && P.Heading == One.Heading) { One.Lat = P.ToLat; One.Lon = P.ToLon; One.Heading = P.ToHeading; return; }", "\t\t}", "\t}",
        "\t/** The same for a place given on the command line, whichever way it looks: it turns as the camera did that stands there. */",
        "\tinline void StandWideFilm(const int32 World, double& Lat, double& Lon, double& Heading)", "\t{", "\t\tif (!bWide) { return; }", "\t\tfor (const FWidePlace& P : WidePlaces)", "\t\t{",
        "\t\t\tif (P.World == World && FMath::Abs(P.Lat - Lat) < 1e-5 && FMath::Abs(P.Lon - Lon) < 1e-5) { Heading += P.ToHeading - P.Heading; Lat = P.ToLat; Lon = P.ToLon; return; }", "\t\t}", "\t}", "}"]
open(P + "SpacePlanetViewsWide.h", "w").write("\n".join(out) + "\n")
print(len(rows), "places moved,", kept, "cameras keep their degrees; no place known for:", lost, "; not very like:", [r[5][0] for r in rows if r[4][3] >= .4])
