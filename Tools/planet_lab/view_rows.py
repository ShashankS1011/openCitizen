"""The fixed cameras of SpacePlanetViews.h as plain rows for more/match_views (stage name world lat lon heading eye pitch)."""
import re,sys
t=open(sys.argv[1]).read(); t=re.sub(r"\bNoon\b","56.",t); t=re.sub(r"\bLow\b","8.",t)
out=[]; views=t[t.index("Views[] = {"):t.index("A camera on the move")]; pat=r'\{(\d+), TEXT\("([^"]+)"\), FSpaceSystem::(\w+), ([^{}]*)\}'
rows=re.findall(pat,views); trs=re.findall(pat,t[t.index("Tracks[] = {"):]); skipped=[]
def num(s):
    s=s.strip(); s=re.sub(r"^bWide \? \S+ : (\S+)$",r"\1",s)
    return float(s.rstrip("f")) if s not in("true","false") else 0.
for k,(st,n,w,rest) in enumerate(rows+trs):
    if w not in("Home","Kharis"): skipped.append(n); continue
    if "bWide" in rest: skipped.append(n+"(has both)"); continue
    v=[num(x) for x in rest.split(",") if x.strip()]
    out.append("%s %s%s %s %s %s %s %s %s"%(st,n,"" if k<len(rows) else "@track","arden" if w=="Home" else "kharis",v[0],v[1],v[2],v[3],v[4] if k<len(rows) else v[6]))
open(sys.argv[2],"w").write("\n".join(out)+"\n"); print(len(rows),len(trs),len(out),skipped)
