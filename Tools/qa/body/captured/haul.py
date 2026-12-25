"""Hauling somebody who cannot walk: CMU trial 81_08 ("drag heavy object"). Taking hold and coming up with the weight, and the way backwards as a loop.
-> SourceAssets/captured/cmu/haul.json (import_acts.py, job "haul"). Same folder to work in as for the others (README.md)."""
from join import *
from six import fingers,ease,FING
FING['grip']=(34,58,30)
import json,pickle
g=ClipRig();OUT=ROOT/'SourceAssets/captured/cmu/haul.json'
def back(name,i,j,data,n,B=8):
    """acts.py's walk(), for somebody who goes backwards: they face +Y and travel towards -Y."""
    J,T,G,par=data;B=min(B,i);x=np.arange(i-B,j+1);s=(x-i)/(j-i);H=gf(cmu.heading(J,G),12,mode='nearest');R=rz(-H[x]);v=np.gradient(gf(T[:,0,:2],.5,axis=0),axis=0)[x];v=np.einsum('nij,nj->ni',R[:,:2,:2],v);p=np.cumsum(v,0);p-=p[B];go=-p[-1];side=math.atan2(-go[0],go[1]);p=p@rz(np.array(-side))[:2,:2].T;dist=p[-1,1]
    R=rz(np.full(len(x),-side*.5))@R;away=p-np.outer(s,p[-1]);Gx=R[:,None]@G[x];leg=np.linalg.norm(T[0,J.index('LeftUpLeg')]-T[0,J.index('LeftLeg')])+np.linalg.norm(T[0,J.index('LeftLeg')]-T[0,J.index('LeftFoot')]);k=g.leg/leg
    ank=min(np.percentile(T[i:j,J.index(q),2],5) for q in('LeftFoot','RightFoot'));L=turns(g,J,Gx);mid=(T[x][:,J.index('LeftUpLeg'),2]+T[x][:,J.index('RightUpLeg'),2])/2;p3=np.c_[away*k,(mid-ank)*k+g.ank];_,W0=g.pose(L,p3);p3=p3-np.einsum('nij,j->ni',W0[:,0],(g.t[IX['thigh_l']]+g.t[IX['thigh_r']])/2)
    m=j-i;Lo=L[B:B+m].copy();po=p3[B:B+m].copy()
    for t in range(m-B,m):u=(t-(m-B)+1)/(B+1);u=u*u*(3-2*u);Lo[t]=slerp(L[B+t],L[t-(m-B)],np.full((55,1),u));po[t]=p3[B+t]*(1-u)+p3[t-(m-B)]*u
    po[:,:2]-=po[:,:2].mean(0);dist*=k
    Lo=above(g,plant(g,Lo,po,dist),po);T1,_=g.pose(Lo,po);po[:,2]-=np.mean([T1[:,IX['ball'+q],2].min() for q in('_l','_r')])-np.mean(g.low)
    return dict(name=name,L=Lo,p=po,dist=dist,sec=m/30,on=None,cut=(i/30,j/30),seam=seam(Lo,po),slid=slide(g,Lo,po,dist,m/30)[:2])
def tell_(c):
    T,W=g.pose(c['L'],c['p']);q=[IX['hand_l'],IX['hand_r']];h=T[:,q];f=(T[:,IX['foot_l']]+T[:,IX['foot_r']])/2;f=f if c.get('dist') is None else f*0
    print(f"  hands high {h[...,2].mean():.0f} ({h[...,2].min():.0f}-{h[...,2].max():.0f}), ahead of the feet {(h[...,1]-f[:,None,1]).mean():.0f}, apart {np.abs(h[:,0,0]-h[:,1,0]).mean():.0f}; hips {c['p'][:,2].min():.0f}-{c['p'][:,2].max():.0f}")
def astride(c,by):
    """The boots by so many cm further out each: dragging, he set them nearly in one line, and our trousers went through each other."""
    P,W=g.pose(c['L'],c['p']);L=c['L']
    for q,d in(('_l',by),('_r',-by)):L=ik2(g,P,W,L,q,P[:,IX['foot'+q]]+[d,0,0],W[:,IX['foot'+q]].copy());P,W=g.pose(L,c['p'])
    c['L']=L;return c
def hold(name,a,b,grip):
    """From standing over it down to it, hands round it and up with the weight; the feet stay where they are. Turned so that the load lies straight ahead."""
    t=Take(g,name,a,b,knee=5);L,p=t.L.copy(),t.p.copy();T,_=g.pose(L,p);k=int((grip-a)*30);f=(T[k,IX['foot_l']]+T[k,IX['foot_r']])/2;v=(T[k,IX['hand_l']]+T[k,IX['hand_r']])/2-f;M=rz(np.array(math.atan2(v[0],v[1])))
    p[:,:2]-=f[:2];p=p@M.T;L[:,0]=M@L[:,0];return dict(name=name,L=L,p=p,on=None,Grip=grip-a,Ahead=float(np.hypot(*v[:2])),low=float(v[2]))
def write(R):
    out={}
    for name,c in R.items():
        L,p=c['L'],c['p']
        if c.get('dist') is not None:L,p=np.concatenate([L,L[:1]]),np.concatenate([p,p[:1]])
        q=m2q(L)
        for t in range(1,len(q)):q[t]*=np.where((q[t]*q[t-1]).sum(-1,keepdims=True)<0,-1,1)
        out[name]=dict(fps=30,travel=round(float(c.get('dist') or 0.),2),pelvis=[[round(float(x),3) for x in y] for y in p],turns={b:[[round(float(x),5) for x in y] for y in (q[:1,i] if np.abs(q[:,i]-q[0,i]).max()<4e-4 else q[:,i])] for i,b in enumerate(BONES)})
    json.dump(out,open(OUT,'w'),separators=(',',':'));print('written',OUT.name,OUT.stat().st_size>>10,'KB')
if __name__=='__main__':
    o,d=gaits('81_08',1,3.8,11.);w=astride(back('81_08',o[0][1],o[0][2],d,1),4.5);h=hold('81_08',.7,3.5,1.95)
    # the way starts where the lift ends: the same foot in front, the hands as near as may be
    A,_=g.pose(h['L'][-1:],h['p'][-1:]);T,_=g.pose(w['L'],w['p']);q=[IX[b] for b in('foot_l','foot_r','hand_l','hand_r','head')];off=np.linalg.norm((T[:,q]-w['p'][:,None])-(A[:,q]-h['p'][-1]),axis=2).mean(1);k=int(off.argmin());w['L'],w['p']=np.roll(w['L'],-k,0),np.roll(w['p'],-k,0)
    go=h['p'][-1,:2]-w['p'][0,:2];h['p'][:,:2]-=go;print('joined at',k,'off by',round(float(off[k]),1),'cm; load from the root as they take it',np.round(h['Ahead']-go[1],1),'high',round(h['low'],1))
    for c in(h,w):
        for q in('_l','_r'):fingers(c['L'],q,'grip',ease(len(c['L']),(c['Grip']-.35)*30,c['Grip']*30) if c is h else 1.)
        tell_(c)
    print('dist',w['dist'],'sec',w['sec'],'slide',slide(g,w['L'],w['p'],w['dist'],w['sec'])[:2],'lift',len(h['L'])/30,'grip',h['Grip'])
    R={'MH_Haul_Lift':h,'MH_Haul_Walk':w};pickle.dump(R,open('haul.pkl','wb'));write(R)
