"""changes.py out.bin skin: people who stand by today's idle and go over into a captured wait and out of it again, as the game mixes them (.7 s), as a tape"""
import sys;MINE=sys.argv[1:];sys.argv=['x']
from film import *
from join import over,ease5
R=pickle.load(open('takes.pkl','rb'));import json;META=json.load(open('meta.json'));skin=MINE[1]
idle=dict(L=local(C['MH_M_Relaxed_Stand_Idle_Loop'][2]),p=C['MH_M_Relaxed_Stand_Idle_Loop'][1][:,0])
def mixed(names,hold=4.,fade=.7,sec=None):
    """idle, then each of names for hold seconds from its first entry, then idle again; faded into one another"""
    seq=[('idle',0.)]+[(n,META[m]['enter'][0]) for n,m in names]+[('idle',3.)];dt=1/30;tot=int((2.5+hold*len(names)+2.5)/dt);sw=[2.5+hold*i for i in range(len(names)+1)];Ts=[]
    def at(n,t):
        c=idle if n=='idle' else R[n];N=len(c['L']);x=(t*30)%(N-1);i=int(x);return c['L'][i],c['p'][i]
    Lo,po,k=None,None,0;OL,OP=[],[]
    for f in range(tot):
        t=f*dt;L=p=None
        for j,(n,e) in enumerate(seq):
            t0=sw[j-1] if j else -9.
            if t<t0:break
            l,q=at(n,e+t-(t0 if j else 0));w=1. if not j else float(np.clip((t-t0)/fade,0,1));w=w*w*(3-2*w)
            if L is None:L,p=l,q
            else:L=slerp(L[None],l[None],np.full((1,55,1),w)[:,:,0][...,None])[0];p=p*(1-w)+q*w
        OL.append(L);OP.append(p)
    return dict(L=np.array(OL),p=np.array(OP),name='+'.join(n for n,_ in names))
import totape
S={};K=[(f'Ring_{i}',f'Wait_{i:02d}') for i in range(1,9)]
for i in range(0,8,2):S[f'change {i}']=mixed(K[i:i+2])
S['cup']=mixed([('Cup','Cup')]);S['tell']=mixed([('Tell_2','Tell_2')]);S['sweep']=mixed([('Sweep_2','Sweep_2')])
totape.write(S,MINE[0],[skin])
