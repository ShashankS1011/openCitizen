"""100STYLE's standing takes, in the names cmu's take. 30 a second."""
import sys
from join import *
from pathlib import Path
ID=Path('stands')
AS={'Hips':'Hips','LowerBack':'Chest','Spine':'Chest2','Spine1':'Chest4','Neck':'Neck','Neck1':'Neck','Head':'Head'}
for S in('Left','Right'):AS.update({S+a:S+b for a,b in(('Shoulder','Collar'),('Arm','Shoulder'),('ForeArm','Elbow'),('Hand','Wrist'),('FingerBase','Wrist'),('UpLeg','Hip'),('Leg','Knee'),('Foot','Ankle'),('ToeBase','Toe'))})
NAMES=list(AS)
def load(style):
    J,T,G,_=bvh(ID/f'{style}_ID.bvh');k=[J.index(AS[n]) for n in NAMES];T,G=T[::2][:,k],G[::2][:,k];T=gf(T,1.,axis=0,mode='nearest');return NAMES,T,G,None
def life(T,G,J):
    i=J.index;v=lambda x:np.linalg.norm(np.gradient(gf(x,2,axis=0),axis=0),axis=1)*30
    L,R,P=T[:,i('LeftFoot')],T[:,i('RightFoot')],T[:,0];leg=np.linalg.norm(T[0,i('LeftUpLeg')]-T[0,i('LeftLeg')])+np.linalg.norm(T[0,i('LeftLeg')]-T[0,i('LeftFoot')])
    hl,hr=T[:,i('LeftHand')]-T[:,i('Spine1')],T[:,i('RightHand')]-T[:,i('Spine1')];s=100/leg*.87
    H=cmu.heading(J,G);h=G[:,i('Head')];hd=(np.degrees(np.arctan2(-h[:,0,1],h[:,1,1])-H)+180)%360-180;d=R[:,:2]-L[:,:2];w=np.linalg.norm(d,axis=1)
    nk=T[:,i('Neck')]-P;lean=np.degrees(np.arctan2(np.linalg.norm(nk[:,:2],axis=1),nk[:,2]))
    return dict(foot=np.maximum(v(L),v(R))*s,hand=np.maximum(v(hl),v(hr))*s,hip=v(P)*s,up=(P[:,2]-np.minimum(L[:,2],R[:,2]))/leg,hl=hl[:,2]*s,hr=hr[:,2]*s,ap=np.linalg.norm(hl-hr,axis=1)*s,on=((P[:,:2]-L[:,:2])*d).sum(1)/np.maximum(w*w,1),w=w*s,head=hd,turn=np.degrees(H),lean=lean,pitch=np.degrees(np.arcsin(np.clip(h[:,2,1],-1,1))))
def best(a,sec):
    m=int(sec*30);n=len(a['foot']);c=lambda x:np.r_[0,np.cumsum(x)];w_=lambda x:c(x)[m:]-c(x)[:-m]
    if n<m:return None
    cost=w_(a['foot']>12)/m*100+w_(a['hand']>25)/m*60+w_(a['hip']>14)/m*60;t=int(np.argmin(cost));return t,float(cost[t])
if __name__=='__main__':
    import multiprocessing as mp
    R=[]
    for f in sorted(ID.glob('[A-Z]*_ID.bvh')):
        st=f.name[:-7]
        try:
            J,T,G,_=load(st);a=life(T,G,J);n=len(T);sec=min(14,n/30-.1);t,c=best(a,sec);s=slice(t,t+int(sec*30));R.append((c,st,n/30,t/30,np.median(a['hl'][s]),np.median(a['hr'][s]),np.median(a['ap'][s]),np.median(a['w'][s]),np.mean(a['on'][s]),np.ptp(a['on'][s]),np.ptp(a['head'][s]),np.median(a['lean'][s]),np.median(a['pitch'][s]),np.median(a['up'][s])))
        except Exception as e:print(st,repr(e)[:80])
    R.sort();print('restless style             of  from hands l   r apart feet  on shifts headturn lean pitch hips')
    for r in R:print('%7.1f %-20s%5.0f%6.1f%7.0f%5.0f%5.0f%5.0f%5.2f%6.2f%7.0f%6.0f%6.0f%6.2f'%r)
