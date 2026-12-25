"""faces.py faces.csv ...: how much people smile, squint and scowl, how their eyes rest and how often they blink (a run with -FaceTrace, ten lines a second and person)."""
import csv,sys,collections
MOOD=('plain','cheerful','guarded','angry')
def spells(T,on):
    best=run=total=0.;n=0;was=False
    for i in range(1,len(T)):
        dt=T[i]-T[i-1]
        if dt>1.:run=0.;was=False;continue
        if on[i]:run+=dt;total+=dt;n+=not was
        else:run=0.
        was=on[i];best=max(best,run)
    return total,best,n
for path in sys.argv[1:]:
    P=collections.defaultdict(list)
    for r in csv.reader(open(path)):
        if len(r) in(15,18,20):P[r[1]].append([float(x) for x in r])
    G=collections.defaultdict(lambda:[0.]*9);print(path,len(P),'people')
    for who,R in P.items():
        T=[r[0] for r in R];all_=sum(min(b-a,1.) if b-a<=1. else 0. for a,b in zip(T,T[1:]))
        if all_<5:continue
        smile=[max(r[6],r[7])>.2 for r in R];shut=[1-(1-r[8])*(1-.45*r[9])*(1-.45*r[10])>.25 and r[8]<.2 for r in R];scowl=[r[11]>.2 for r in R];lid=[r[8]>.5 for r in R]
        jump=[i for i in range(1,len(R)) if abs(R[i][12]-R[i-1][12])+abs(R[i][13]-R[i-1][13])>.06]
        for key in(('all',MOOD[int(R[0][2])]) ):
            g=G[key];a=spells(T,smile);b=spells(T,shut);c=spells(T,scowl);d=spells(T,lid)
            for i,v in enumerate((all_,a[0],b[0],c[0],d[2],len(jump))):g[i]+=v
            g[6]=max(g[6],a[1]);g[7]=max(g[7],b[1]);g[8]+=1
    print('kind      people  seconds  smiling  longest s  eyes narrowed  longest s  scowling  blinks/min  eye jumps/min')
    for k,g in sorted(G.items()):print(f'{k:9s}{g[8]:7.0f}{g[0]:9.0f}{100*g[1]/g[0]:8.1f}%{g[6]:11.1f}{100*g[2]/g[0]:14.1f}%{g[7]:11.1f}{100*g[3]/g[0]:9.1f}%{60*g[4]/g[0]:12.1f}{60*g[5]/g[0]:15.1f}')
