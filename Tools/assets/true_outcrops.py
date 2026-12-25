"""What the built outcrops really measure (the log of crops_all.sh) into the land's table: PlanetOutcropOutlines.inl and the ten bodies in PlanetCrags.cpp.
true_outcrops.py <log> <tree>"""
import re, sys
log = open(sys.argv[1]).read(); root = sys.argv[2] + "/Source/PlanetCore/Private/Core/"
names = ["crag_" + c for c in "abcdefghij"]; rows = []; sizes = []
for n in names:
    o = re.findall(rf"^{n}: outline (\{{.*\}}), (\{{.*\}})$", log, re.M); b = re.findall(rf"^{n} \d+ points \d+ triangles \[([^\]]*)\] \[([^\]]*)\]", log, re.M)
    if not o or not b: sys.exit(f"{n} is not in the log yet: nothing written")
    low, high = ([float(v) for v in t.split()] for t in b[-1])
    rows.append(f"    {{{{{o[-1][0]}, {o[-1][1]}}}}}, // {n}")
    deep = max(-low[1], high[1]); sizes.append(f"{{{high[0]-low[0]:.1f}, {high[2]:.1f}, {deep:.1f}, {-deep:.1f}, FieldRock::Body}}")
p = root + "PlanetCrags.cpp"; t = open(p).read(); found = re.findall(r"\{[^{}]*FieldRock::Body\}", t)
if len(found) != 10: sys.exit(f"{len(found)} bodies in PlanetCrags.cpp, not 10: nothing written")
for old, new in zip(found, sizes):
    assert t.count(old) == 1, old
    t = t.replace(old, new); print(old[:28], "->", new[:28])
open(p, "w").write(t); open(root + "PlanetOutcropOutlines.inl", "w").write("\n".join(rows) + "\n")
