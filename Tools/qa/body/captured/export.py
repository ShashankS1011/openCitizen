"""takes.pkl -> SourceAssets/captured/cmu/acts.json, what import_acts.py makes clips of; and for the game's tables: when they may be entered and left."""
from join import *
import pickle,json
from pathlib import Path
g=ClipRig();R=pickle.load(open('takes.pkl','rb'));OUT=ROOT/'SourceAssets/captured/cmu/acts.json';OUT.parent.mkdir(parents=True,exist_ok=True)
SET={}
for i in range(1,9):SET[f'Wait_{i:02d}']=(f'Ring_{i}',0);SET[f'Wait_{i+8:02d}']=(f'Ring_{i}',1)
for n,k in(('Talk_1a','Pair_1a'),('Talk_1b','Pair_1b'),('Talk_2a','Pair_2a'),('Talk_2b','Pair_2b'),('Talk_3a','Pair_3a'),('Talk_3b','Pair_3b'),('TalkCup_a','Pair_6a'),('TalkCup_b','Pair_6b'),('Tell_1','Tell_1'),('Tell_2','Tell_2'),('Tell_3','Tell_3'),('Tell_4','Tell_4'),('Story_1','Tell_5'),('Cup','Cup'),('Sweep_1','Sweep_1'),('Sweep_2','Sweep_2'),('Sweep_3','Sweep_4'),('Mop','Mop_1'),('WipeWall_1','Wipe_1'),('WipeWall_2','Wipe_2'),('Yawn','Yawn')):SET[n]=(k,0);SET[n+'_L']=(k,1)
for k in('Box_Lift','Box_Walk','Box_Set','Box_Hold'):SET[k]=(k,0)
NEUTRAL=mean(local(C['MH_M_Relaxed_Stand_Idle_Loop'][2]));o={};meta={}
def enter(L,p,n):
    """Moments near a plain stand facing ahead: where somebody who has just stopped can come in."""
    T,W=g.pose(L,p);T0,_=g.pose(NEUTRAL[None],p[:1]*[0,0,1]);f=W[:,0]@g.k.bind[0][:3,:3].T@np.array([0,1.,0]);yaw=np.degrees(np.abs(np.arctan2(-f[:,0],f[:,1])));q=[IX[b] for b in('hand_l','hand_r','lowerarm_l','lowerarm_r','head','foot_l','foot_r')]
    d=np.linalg.norm((T[:,q]-T[:,:1])-(T0[:,q]-T0[:,:1]),axis=2).mean(1)+.5*np.maximum(yaw-8,0)+.4*np.hypot(p[:,0],p[:,1]);r=[]
    for t in np.argsort(d):
        if len(r)<3 and all(min(abs(t-x),n-abs(t-x))>75 for x in r) and d[t]<d.min()+7:r.append(int(t))
    return [round(t/30,2) for t in r],round(float(d.min()),1)
for name,(k,m) in SET.items():
    c=R[k];L,p=mirror(g,c['L'],c['p']) if m else (c['L'],c['p']);loop=k not in('Box_Lift','Box_Set');n=len(L)
    if loop:
        d=c.get('dist') or 0.;L=np.concatenate([L,L[:1]]);p=np.concatenate([p,p[:1]])
    else:d=0.
    q=m2q(L)
    for t in range(1,len(q)):q[t]*=np.where((q[t]*q[t-1]).sum(-1,keepdims=True)<0,-1,1)
    turns={}
    for i,b in enumerate(BONES):turns[b]=[[round(float(x),5) for x in q[0,i]]] if np.abs(q[:,i]-q[0,i]).max()<4e-4 else [[round(float(x),5) for x in y] for y in q[:,i]]
    o['MH_'+name]=dict(fps=30,travel=round(float(d),2),pelvis=[[round(float(x),3) for x in y] for y in p],turns=turns);meta[name]=dict(sec=round(n/30,2),trial=c['name']);
    if loop and not d:meta[name]['enter'],meta[name]['off']=enter(L[:-1],p[:-1],n)
    for x in('Grip','Up','Down','Ahead','low','apart','sips'):
        if c.get(x) is not None:meta[name][x]=[round(float(y),2) for y in c[x]] if x=='sips' else round(float(c[x]),2)
json.dump(o,open(OUT,'w'),separators=(',',':'));json.dump(meta,open('meta.json','w'),indent=0)
for k,v in meta.items():print(k,v)
import os;print(len(o),'clips',os.path.getsize(OUT)>>20,'MB')
