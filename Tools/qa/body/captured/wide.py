from join import *
import six,pickle,traceback
from six import fingers,mix,width,armto,palms,ARM,HEADS
g=ClipRig();R={};N=int
def looped(name,a=0,b=None,lo=8,hi=60,n=30,cut=None,kind='rest',**k):
    t=Take(g,name,a,b,**k)
    if cut:i,j=int((cut[0]-a)*30),int((cut[1]-a)*30)
    else:
        q=seam_at(g,t.L,t.p,t.on,int(lo*30),int(hi*30),n)
        if not q:raise RuntimeError('too short')
        sc,i,j=q[0]
    L,p,st=loop_over(g,t.L,t.p,i,j,n);T,_=g.pose(L,p)
    c=(T[:,IX['foot_l'],:2]+T[:,IX['foot_r'],:2]).mean(0)/2;p=p-[c[0],c[1],0]
    for s in('_l','_r'):fingers(L,s,kind)
    return dict(name=name,L=L,p=p,cut=(a+i/30,a+j/30),at=c)
def put(key,f):
    try:
        c=f();c['m']=measure(g,c['L'],c['p']);R[key]=c;m=c['m'];print(f"{key:14s} {c['name']:7s} {c['cut'][0]:5.1f}-{c['cut'][1]:5.1f} {m['sec']:5.1f}s slide {m['slide']:4.1f} fast {m['fast']:4.0f} jerk {m['jerk']:4.0f} wander {m['wander']:3.0f} knees {m['knees'][0]:.0f} {m['knees'][1]:.0f}",flush=True)
    except Exception as e:print(key,'FAILED',repr(e));traceback.print_exc(limit=-2)
def pair(a,b,lo,hi,t0=0,t1=None,n=30):
    """Both sides of one conversation, cut at the same moments. The ground is turned and moved so that the line between the two stays where
    it is: each looks down +Y to where the other stands, and comes nearer or steps back as they really did."""
    A,B=[list(cmu.load(x)) for x in(a,b)];N_=min(len(A[1]),len(B[1]));i,j=int(t0*30),min(N_,int(t1*30) if t1 else N_)
    d=gf(B[1][:N_,0,:2]-A[1][:N_,0,:2],12,axis=0,mode='nearest');w=gf(np.unwrap(np.arctan2(-d[:,0],d[:,1])),12,mode='nearest');mid=gf((A[1][:N_,0,:2]+B[1][:N_,0,:2])/2,15,axis=0,mode='nearest');far=np.linalg.norm(d,axis=1);D=np.median(far[i:j]);t=[]
    for X,nm,side in((A,a,-1),(B,b,1)):
        T,G=X[1][:N_].copy(),X[2][:N_];T[...,:2]-=mid[:,None];R=rz(-w+(0 if side<0 else math.pi));T=np.einsum('nij,nkj->nki',R,T);G=np.einsum('nij,nkjl->nkil',R,G);t.append(Take(g,nm,t0,j/30,face=0.,knee=5,data=(X[0],T,G,X[3])))
    qa,qb=[{(x[1],x[2]):x[0] for x in seam_all(g,q.L,q.p,int(lo*30),int(hi*30),n)} for q in t];best=min((qa[k]+qb[k],k) for k in qa if k in qb);i1,j1=best[1];out=[]
    for q in t:
        L,p,_=loop_over(g,q.L,q.p,i1,j1,n);T,_=g.pose(L,p);p=p+[0,D*q.k/2,0]
        for s in('_l','_r'):fingers(L,s,'rest')
        out.append(dict(name=q.name,L=L,p=p,cut=(t0+i1/30,t0+j1/30),apart=float(D*t[0].k)))
    return out
def seam_all(g,L,p,lo,hi,B,step=3):
    T,W=g.pose(L,p);key=[IX[b+s] for b in('foot','ball','hand','lowerarm') for s in('_l','_r')]+[IX['head'],IX['pelvis'],IX['spine_05']];X=T[:,key];V=gf(np.gradient(X,axis=0),2,axis=0)*30;n=len(L);o=[]
    for i in range(B,n-lo,step):
        J=np.arange(i+lo,min(i+hi,n-1),step)
        J=J[(J-B)%step==0] if len(J) else J
        for j in J:o.append((np.linalg.norm(X[j]-X[i],axis=1).mean()+.15*np.linalg.norm(V[j]-V[i],axis=1).mean()-.02*(j-i),i,int(j)))
    return o
if __name__=='__main__':
    W=dict(knee=5)
    put('Wait_01',lambda:looped('40_10',0,27,lo=14,hi=25,keep=.3,**W));put('Wait_02',lambda:looped('40_10',24,52,lo=14,hi=26,keep=.3,**W))
    put('Wait_03',lambda:looped('40_11',0,26,lo=14,hi=25,keep=.3,**W));put('Wait_04',lambda:looped('40_11',23,50,lo=14,hi=26,keep=.3,**W))
    put('Wait_05',lambda:looped('113_21',lo=7,hi=11,n=20,**W));put('Wait_06',lambda:looped('111_28',lo=9,hi=15,**W))
    put('Wait_07',lambda:looped('137_28',0,16,lo=9,hi=15,keep=.3,**W));put('Wait_08',lambda:looped('137_28',14,31,lo=9,hi=16,keep=.3,**W))
    put('Wait_09',lambda:looped('139_02',lo=5.5,hi=8,n=20,**W));put('Wait_10',lambda:looped('82_08',0,8.6,lo=6,hi=8.5,n=20,**W))
    put('Wait_11',lambda:looped('18_08',0,8.5,lo=5.5,hi=8,n=20,**W));put('Wait_12',lambda:looped('111_28',5,14.6,lo=6,hi=9,n=20,**W))
    def two(k,*a,**kw):
        try:
            A,B=pair(*a,**kw);print(k,'apart',round(A['apart']));put(k+'a',lambda:A);put(k+'b',lambda:B)
        except Exception as e:print(k,'FAILED',repr(e));traceback.print_exc(limit=-2)
    two('Pair_1','18_08','19_08',10,17);two('Pair_2','18_08','19_08',5.5,9,0,9.5,n=20);two('Pair_3','18_08','19_08',5.5,9,7.5,17.4,n=20);two('Pair_4','18_11','19_11',7,12,3.5,16);two('Pair_5','18_10','19_10',6,14);two('Pair_6','22_13','23_13',4,7.5,n=20)
    for i,(t,a,b) in enumerate((('26_07',0,22),('26_07',20,44),('26_08',0,22),('26_08',20,46),('26_05',0,30),('26_06',0,30),('80_14',1,14)),1):put(f'Tell_{i}',lambda:looped(t,a,b,lo=9,hi=22,**W))
    for i,t in enumerate(('13_23','13_24','13_25','14_16'),1):put(f'Sweep_{i}',lambda:looped(t,lo=9,hi=24,keep=.4,kind='fist',**W))
    put('Mop_1',lambda:looped('14_15',4.8,18.5,lo=7,hi=13,keep=.4,kind='fist',**W))
    for i,t in enumerate(('13_20','13_22','14_10','14_11'),1):put(f'Wipe_{i}',lambda:looped(t,lo=8,hi=20,keep=.4,**W))
    for k,t,a,b,lo in(('Bolt','62_24',3.5,21,8),('Wrench','62_01',2,8,3),('Screw','62_05',2.4,7.6,3),('Hammer','62_08',2,None,3),('Saw','62_03',3.5,9.8,3.5),('Rope','62_21',4,28,8),('Sort','62_11',11,26,6)):put(k,lambda:looped(t,a,b,lo=lo,hi=22,n=18,kind='fist',**W))
    for k,t in(('Yawn','113_23'),('Laugh','80_44')):put(k,lambda:looped(t,lo=5,hi=9,n=12,**W))
    pickle.dump(R,open('wide.pkl','wb'))
