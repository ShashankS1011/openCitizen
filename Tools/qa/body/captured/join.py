from acts import *
def over(A,B,u):
    """From A to B by u, frame by frame, always the same way round: half way between two hands that face apart it would flip."""
    R=np.swapaxes(A,-1,-2)@B;d=m2q(R);d[0]*=np.where(d[0,...,3:]<0,-1,1)
    for t in range(1,len(d)):d[t]*=np.where((d[t]*d[t-1]).sum(-1,keepdims=True)<0,-1,1)
    v=np.linalg.norm(d[...,:3],axis=-1);an=np.arctan2(v,d[...,3])*np.broadcast_to(u,v.shape);return A@q2m(np.concatenate([d[...,:3]/np.maximum(v,1e-9)[...,None]*np.sin(an)[...,None],np.cos(an)[...,None]],-1))
HANDS=('thumb','index','middle','ring','pinky')
def ease5(t):t=np.clip(t,0,1);return t*t*t*(t*(6*t-15)+10)
def settle(g,L,p):
    """Hips no higher than both legs reach, softly."""
    return p
def bridge(g,La,pa,Lb,pb,lift=1.):
    """n frames of what they were doing and n frames of what comes, made one: the body goes over in a shift of weight, and feet that must
    be elsewhere step there one after the other, the light one first. Nobody's two standing feet slide."""
    n=len(La);TA,WA=g.pose(La,pa);TB,WB=g.pose(Lb,pb);u=ease5(np.arange(n)/(n-1.));f=[IX['foot_l'],IX['foot_r']];b=[IX['ball_l'],IX['ball_r']]
    far=[np.linalg.norm(TA[-1,k,:2]-TB[-1,k,:2])+8*np.linalg.norm((WA[-1,k]-WB[-1,k])) for k in f];mid=[TA[:4,k,:2].mean(0) for k in f];hip=TA[:4,0,:2].mean(0);first=0 if np.linalg.norm(hip-mid[0])>np.linalg.norm(hip-mid[1]) else 1
    m=max(9,int(n*.36));at={first:int(n*.14),1-first:int(n*.14)+m+max(2,int(n*.06))};w=np.zeros((2,n));h=np.zeros((2,n));shift=np.zeros((n,2));step=[]
    for k in(0,1):
        if far[k]>2.5:t=(np.arange(n)-at[k])/m;w[k]=ease5(t);tt=np.clip(t,0,1);h[k]=lift*min(6.,1.8+.16*far[k])*(16*tt*tt*(1-tt)**2);step.append(at[k]+m//2)
        else:w[k]=u
    # over the foot that stays, before the other comes off the ground
    both=[TA[:,f[k],:2]*(1-w[k])[:,None]+TB[:,f[k],:2]*w[k][:,None] for k in(0,1)]
    for k in(0,1):
        if far[k]>2.5:
            t=(np.arange(n)-at[k]+4)/(m+4.);s=np.sin(np.pi*np.clip(t,0,1))**2;shift+=.16*(both[1-k]-both[k])*s[:,None]
    L=over(La,Lb,u[:,None]);p=pa*(1-u)[:,None]+pb*u[:,None];p[:,:2]+=shift
    T,W=g.pose(L,p);tar=[]
    for k in(0,1):
        t=TA[:,f[k]]*(1-w[k])[:,None]+TB[:,f[k]]*w[k][:,None];t[:,2]+=h[k];R=slerp(WA[:,f[k]],WB[:,f[k]],w[k][:,None]);tar.append((t,R))
    from scipy.ndimage import maximum_filter1d
    short=np.zeros(n)
    for k,s in enumerate(('_l','_r')):d=T[:,IX['thigh'+s]]-tar[k][0];r=np.hypot(d[:,0],d[:,1]);short=np.maximum(short,d[:,2]-np.sqrt(np.maximum((.9985*g.leg)**2-r**2,1)))
    short=np.maximum(short,0);e=np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/4.);p[:,2]-=np.maximum(gf(maximum_filter1d(short,7),2.5)*e,short)
    for k,s in enumerate(('_l','_r')):T,W=g.pose(L,p);L=ik2(g,T,W,L,s,*tar[k])
    return L,p,step
def loop_over(g,L,p,i,j,n=30):
    """Frames i..j as a loop that runs over into what came before i."""
    n=min(n,i);M,q,st=bridge(g,L[j-n:j],p[j-n:j],L[i-n:i],p[i-n:i]);return np.concatenate([L[i:j-n],M]),np.concatenate([p[i:j-n],q]),[j-i-n+x for x in st]
def chain(g,parts,n=30,ring=True):
    """Pieces (L,p) one after another, each with its first and last n frames given to the crossing; ring: the last runs over into the first."""
    Lo,po=[],[];K=len(parts);marks=[]
    for k,(L,p) in enumerate(parts):
        a=n if(k or ring) else 0;Lo.append(L[a:len(L)-n] if(k<K-1 or ring) else L[a:]);po.append(p[a:len(p)-n] if(k<K-1 or ring) else p[a:]);marks.append(sum(map(len,Lo)))
        if k<K-1 or ring:
            A,q=parts[(k+1)%K];M,m,st=bridge(g,L[-n:],p[-n:],A[:n],q[:n]);Lo.append(M);po.append(m)
    return np.concatenate(Lo),np.concatenate(po),marks
def mirror(g,L,p):
    S=np.diag([-1.,1,1]);T,W=g.pose(L,p);B=g.k.bind[:,:3,:3];M=np.zeros_like(W)
    for i,b in enumerate(BONES):
        o=IX[b[:-2]+('_r' if b.endswith('_l') else '_l')] if b[-2:] in('_l','_r') else i;M[:,i]=S@W[:,o]@S@((S@B[o]@S).T@B[i])
    return np.stack([np.swapaxes(M[:,PAR[i]],1,2)@M[:,i] if PAR[i]>=0 else M[:,i] for i in range(55)],1),p*[-1,1,1]
def standing(g,L,p):
    """Which foot stands, by how it moves (for the measures, once a clip is made)"""
    T,_=g.pose(L,p);o=[]
    for s in('_l','_r'):b=T[:,IX['ball'+s]];v=np.linalg.norm(np.gradient(b,axis=0),axis=1)*30;o.append((v<12)&(b[:,2]<b[:,2].min()+1.8))
    return o
def measure(g,L,p,dist=None):
    T,W=g.pose(L,p);sl=[]
    for q,s in enumerate(('_l','_r')):
        b=T[:,IX['ball'+s]];low=b[:,2]<np.percentile(b[:,2],20)+1.;v=np.linalg.norm(np.diff(np.r_[b,b[:1]][:,:2],axis=0),axis=1)*30;sl.append(v[low&(v<40)].mean() if low.any() else 0)
    k=[i for i in range(55) if i<9 or BONES[i][:-2] in('clavicle','upperarm','lowerarm','hand','thigh','calf','foot')];w=np.degrees(2*np.arccos(np.clip(np.abs((m2q(L)*m2q(np.roll(L,-1,0))).sum(-1)),0,1)))*30;w=w[:,k];kn=[np.degrees(np.arccos(np.clip((W[:,IX['thigh'+s]][:,:,0]*W[:,IX['calf'+s]][:,:,0]).sum(1),-1,1))) for s in('_l','_r')]
    return dict(sec=len(L)/30,slide=max(sl),fast=w.max(),jerk=np.abs(np.diff(np.r_[w,w[:1]],axis=0)).max(),wander=np.ptp(p[:,:2],0).max(),knees=[float(np.median(x)) for x in kn])
