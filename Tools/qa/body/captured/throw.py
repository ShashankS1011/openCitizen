"""Throwing something overarm with the whole body: CMU trial 111_33 ("Throwing"), the other way about, because the right hand keeps the weapon.
-> SourceAssets/captured/cmu/throw.json (import_acts.py, job "throw"). Same folder to work in as for the others (README.md)."""
from join import *
from six import fingers,ease,FING
FING['grip']=(34,58,30)
import json,pickle
g=ClipRig();OUT=ROOT/'SourceAssets/captured/cmu/throw.json'
def make(name,a,b,toward):
    """Straight ahead is where it goes. The root goes with the hips, so that the game can take the step they make."""
    J,T,G,par=cmu.load(name);H=np.degrees(np.unwrap(cmu.heading(J,G)));t=Take(g,name,a,b,knee=5,face=float(np.median(H[int(toward*30)-4:int(toward*30)+5])))
    L,p=mirror(g,t.L.copy(),t.p.copy());p=p.copy();root=gf(p[:,:2],4.,axis=0,mode='nearest');root-=root[0];p[:,:2]-=root;p[:,:2]-=p[:,:2].mean(0)
    return dict(name=name,L=L,p=p,root=root,on=None)
if __name__=='__main__':
    c=make('111_33',4.9,7.7,7.15);T,W=g.pose(c['L'],c['p']+np.c_[c['root'],np.zeros(len(c['root']))]);h=T[:,IX['hand_l']];v=np.linalg.norm(np.diff(h-T[:,0]*0,axis=0),axis=1)*30;k=int(v.argmax())
    print('frames',len(T),'fastest',round(float(v.max())),'cm/s at',round(k/30,2),'s, hand high',round(float(h[k,2])),'ahead',round(float(h[k,1]-T[k,0,1])),'; root goes',np.round(c['root'][-1],1),'most',np.round(np.abs(c['root']).max(0),1),'hips',np.round(T[:,0,2].min(),1),np.round(T[:,0,2].max(),1))
    # the right hand stays closed round the weapon, the left one round what it throws, until that is on its way
    n=len(c['L']);fingers(c['L'],'_r','grip',1.);fingers(c['L'],'_l','grip',1.-ease(n,(k-1),(k+3)))
    pickle.dump({'MH_Throw_Over':c},open('throw.pkl','wb'));L=c['L'];q=m2q(L)
    for t in range(1,len(q)):q[t]*=np.where((q[t]*q[t-1]).sum(-1,keepdims=True)<0,-1,1)
    out={'MH_Throw_Over':dict(fps=30,travel=0.,root=[[round(float(x),2) for x in y] for y in c['root']],pelvis=[[round(float(x),3) for x in y] for y in c['p']],turns={b:[[round(float(x),5) for x in y] for y in (q[:1,i] if np.abs(q[:,i]-q[0,i]).max()<1e-4 else q[:,i])] for i,b in enumerate(BONES)})}
    json.dump(out,open(OUT,'w'),separators=(',',':'));print('written',OUT.name,OUT.stat().st_size>>10,'KB')
