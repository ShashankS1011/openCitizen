"""One trial of the CMU database made into a clip on our skeleton: whole body, soles held where they stand, on the spot, ends as it begins.
acts.py make <spec.json> <out.pkl>   |   used as a module by film.py"""
import sys
from pathlib import Path
HERE=Path.cwd();ROOT=Path(__file__).resolve().parents[4]
_a=sys.argv;sys.argv=['x',str(HERE/'none'),str(HERE/'bodyclips.bin'),'/dev/null'];sys.path.insert(0,str(ROOT/'Tools/qa/body'))
from walks import *
import cmu
sys.argv=_a
# ours <- theirs. (Their wrist joint only rolls, their finger base is the hand.)
FROM.clear();FROM.update({'pelvis':('Hips',),'spine_01':('Hips','LowerBack',.5),'spine_02':('LowerBack',),'spine_03':('LowerBack','Spine',.7),'spine_04':('Spine','Spine1',.4),'spine_05':('Spine1',),'neck_01':('Neck',),'neck_02':('Neck1',),'head':('Head',)})
for s,S in(('_l','Left'),('_r','Right')):
    FROM.update({'clavicle'+s:(S+'Shoulder',),'upperarm'+s:(S+'Arm',),'lowerarm'+s:(S+'ForeArm',S+'Hand',.5),'hand'+s:(S+'FingerBase',),'thigh'+s:(S+'UpLeg',),'calf'+s:(S+'Leg',),'foot'+s:(S+'Foot',),'ball'+s:(S+'ToeBase',)})
IDLE=mean(local(C['MH_M_Relaxed_Stand_Idle_Loop'][2]))
def runs(on,least=4):
    k=0;o=[]
    while k<len(on):
        if on[k]:
            e=k
            while e+1<len(on) and on[e+1]:e+=1
            if e-k+1>=least:o.append((k,e))
            k=e
        k+=1
    return o
def smooth(on,n=3):return gf(np.asarray(on,float),n,axis=0,mode='nearest')
def stands(T,J):
    """Per foot: the ball stands; the heel too."""
    o=[]
    for x in('Left','Right'):
        toe,an=T[:,J.index(x+'ToeBase')],T[:,J.index(x+'Foot')];v=np.linalg.norm(np.gradient(gf(toe,1.5,axis=0),axis=0)[:,:2],axis=1)*30;low=toe[:,2]-np.percentile(toe[:,2],5);la=an[:,2]-np.percentile(an[:,2],5)
        on=(v<18)&(low<3.8)
        for q,e in runs(~on,1):
            if e-q<2 and q>0 and e<len(on)-1:on[q:e+1]=True
        m=np.zeros(len(on),bool)
        for q,e in runs(on,4):m[q:e+1]=True
        o.append((m,m&(la<3.)))
    return o
def home(T,G,J,keep):
    """Somebody who strolls about while waiting stays about their place: the way their soles go from step to step is kept only in part, and so is the way they turn. What the body does over its soles is untouched."""
    n=len(T);on=stands(T,J);P=np.zeros((n,2));Y=np.zeros(n)
    for q,x in enumerate(('Left','Right')):
        b,a=T[:,J.index(x+'ToeBase')],T[:,J.index(x+'Foot')];d=b-a;y=np.unwrap(np.arctan2(-d[:,0],d[:,1]));mid=(a+b)[:,:2]/2;ok=np.zeros(n,bool);y1=y.copy()
        for i,e in runs(on[q][0],5):mid[i:e+1]=np.median(mid[i:e+1],0);y1[i:e+1]=np.median(y[i:e+1]);ok[i:e+1]=True
        k=np.flatnonzero(ok)
        if len(k)<2:continue
        P+=np.stack([np.interp(np.arange(n),k,mid[k,c]) for c in(0,1)],1)/2;Y+=np.interp(np.arange(n),k,y1[k])/2
    P=gf(P,5,axis=0,mode='nearest');Y=gf(Y,5,mode='nearest');c=np.median(P,0);y0=np.median(Y);R=rz(-(1-keep)*(Y-y0));Q=c+(P-c)*keep;N=T.copy()
    N[...,:2]-=P[:,None];N=np.einsum('nij,nkj->nki',R,N);N[...,:2]+=Q[:,None];return N,np.einsum('nij,nkjl->nkil',R,G)
class Take:
    """A trial on our skeleton: L turns, p hips (cm, over the ground), on = which sole stands."""
    def __init__(s,g,name,a=0,b=None,face=None,keep=1.,knee=None,data=None):
        J,T,G,par=data or cmu.load(name);s.name=name;n=len(T);i,j=int(a*30),min(n,int(b*30) if b else n);s.at=(i,j)
        T,G=T[i:j],G[i:j]
        if keep<1:T,G=home(T,G,J,keep)
        leg=np.linalg.norm(T[0,J.index('LeftUpLeg')]-T[0,J.index('LeftLeg')])+np.linalg.norm(T[0,J.index('LeftLeg')]-T[0,J.index('LeftFoot')]);k=g.leg/leg
        H=cmu.heading(J,G);h=np.median(H) if face is None else math.radians(face);R=rz(np.array(-h));T=T@R.T;G=R@G;s.turned=np.degrees(np.ptp(gf(H,8)))
        L=turns(g,J,G)
        if name[:3]=='113':L=upright(L)
        ank=min(np.percentile(T[:,J.index(x),2],4) for x in('LeftFoot','RightFoot'))
# our hip joints where theirs are (their "Hips" lies a hand higher over them than ours)
        mid=(T[:,J.index('LeftUpLeg')]+T[:,J.index('RightUpLeg')])/2;p=mid*k;p[:,2]=(mid[:,2]-ank)*k+g.ank;_,W0=g.pose(L,p);p=p-np.einsum('nij,j->ni',W0[:,0],(g.t[IX['thigh_l']]+g.t[IX['thigh_r']])/2);s.k=k
        s.on=stands(T,J)
        # how straight each leg is, theirs: the hips ride at the height that gives
        s.ratio=[np.linalg.norm(T[:,J.index(x+'UpLeg')]-T[:,J.index(x+'Foot')],axis=1)/leg for x in('Left','Right')]
        if knee is not None:   # their skeleton bends the knees of people who stand: the straighter leg to what a standing person has
            # (each leg for itself: a marker set a little off bends one knee by 20 degrees and not the other)
            for q in(0,1):
                f=np.degrees(2*np.arccos(np.clip(s.ratio[q],0,1)));on=s.on[q][0];least=np.percentile(f[on] if on.sum()>10 else f,8);s.ratio[q]=np.minimum(np.cos(np.radians(np.maximum(f-np.clip(least-knee,0,26),knee*.6))/2),.9985)
        s.L,s.p=plant2(g,L,p,s.on,s.ratio)
def plant2(g,L,p,on,ratio=None):
    """A sole that stands lies flat and stays there; hips no higher than the legs reach."""
    T,W=g.pose(L,p);n=len(L);low=np.mean(g.low);p=p.copy();tar={};flat0=g.k.bind
    for q,s in enumerate(('_l','_r')):
        f,b=IX['foot'+s],IX['ball'+s];ball=T[:,b].copy();F=W[:,f].copy();off=np.full((n,3),np.nan);m,heel=on[q]
        F0=flat0[f][:3,:3];d0=flat0[b][:3,3]-flat0[f][:3,3];y0=math.atan2(d0[0],d0[1])
        for a,e in runs(m,5):
            at=np.median(ball[a:e+1],0);off[a:e+1]=[at[0],at[1],low]-ball[a:e+1]
            h=heel[a:e+1]
            if h.sum()>3:
                d=T[a:e+1][h][:,b]-T[a:e+1][h][:,f];y=math.atan2(np.median(d[:,0]),np.median(d[:,1]));Fl=rz(np.array(y0-y))@F0
                w=smooth(np.r_[np.zeros(6),h,np.zeros(6)],2.)[:,None] if False else None
                for t in range(a,e+1):
                    if heel[t]:F[t]=Fl
        ok=np.flatnonzero(~np.isnan(off[:,0]))
        if len(ok)>1:o=np.stack([np.interp(np.arange(n),ok,off[ok,c]) for c in range(3)],1)
        elif len(ok):o=np.repeat(off[ok],n,0)
        else:o=np.zeros((n,3))
        o=gf(o,1.2,axis=0,mode='nearest');o=np.where(m[:,None],off,o);o=np.where(np.isnan(o),0,o)
        # between two stands the foot is lifted and carried over; it does not scrape along the floor (nor creep where it goes nowhere)
        st=runs(m,5)
        for (_,e),(a,_) in zip(st,st[1:]):
            k=a-e-1
            if k<1:continue
            A,Z=ball[e]+off[e],ball[a]+off[a];way=np.linalg.norm((Z-A)[:2]);x=np.arange(1,k+1)/(k+1.);raw=ball[e+1:a]+o[e+1:a];goes=np.linalg.norm(np.diff(np.r_[A[None],raw,Z[None]][:,:2],axis=0),axis=1);s1=np.cumsum(goes)[:-1]/max(goes.sum(),1e-6)
            if way<2. and np.linalg.norm(raw[:,:2]-A[:2],axis=1).max()<4.:tgt=A+(Z-A)*(x*x*(3-2*x))[:,None];tgt[:,2]=np.maximum(raw[:,2],low);o[e+1:a]=tgt-ball[e+1:a];continue
            # (it is off the floor only while it really travels)
            i0=max(0,int(np.argmax(s1>.08))-3);i1=min(k-1,int(np.argmax(s1>.92))+3);i1=max(i1,min(k-1,i0+9));y=np.clip((np.arange(k)-i0)/max(i1-i0,1),0,1);x=np.where(k>12,y,x);u=np.clip((s1-.06)/.88,0,1);u=np.where((x>0)&(x<1),.4*u+.6*(x*x*(3-2*x)),x);line=A+(Z-A)*u[:,None];side=raw-(A+(Z-A)*s1[:,None]);tgt=line+side*np.sin(np.pi*x)[:,None]**.5;arc=min(5.,1.4+.12*way)*np.minimum(1,np.minimum(x,1-x)/.22);tgt[:,2]=np.maximum(np.where((x>0)&(x<1),raw[:,2],low),low+arc);o[e+1:a]=tgt-ball[e+1:a]
        # (into the flat sole and out of it within a fifth of a second)
        qF=m2q(F);
        for t in range(1,n):qF[t]*=np.sign((qF[t]*qF[t-1]).sum()) or 1
        qF=gf(qF,1.6,axis=0,mode='nearest');F=q2m(qF)
        bl=ball+o;bl[:,2]=np.maximum(bl[:,2],low);v=(np.einsum('nji,nj->ni',W[:,f],T[:,b]-T[:,f]));tar[s]=(bl-np.einsum('nij,nj->ni',F,v),F)
    if ratio is not None:
        up=np.full((2,n),np.nan)
        for q,s in enumerate(('_l','_r')):
            d=T[:,IX['thigh'+s]]-tar[s][0];r=np.hypot(d[:,0],d[:,1]);want=np.clip(ratio[q],.8,.9985)*g.leg;h=np.sqrt(np.maximum(want**2-r**2,1))-d[:,2];up[q]=np.where(on[q][0],h,np.nan)
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore');u=.7*np.nanmax(up,0)+.3*np.nanmin(up,0)
        ok=np.flatnonzero(~np.isnan(u))
        if len(ok):u=gf(np.interp(np.arange(n),ok,np.clip(u[ok],-8,14)),4,mode='nearest');p[:,2]+=u;T,W=g.pose(L,p)
    if ratio is not None:   # soles nearer under the hips where our leg is asked to be longer than theirs was
        for q,s in enumerate(('_l','_r')):
            w=np.zeros((n,3));known=np.zeros(n,bool)
            for a,e in runs(on[q][0],5):
                d=tar[s][0][a:e+1]-T[a:e+1,IX['thigh'+s]];r=np.linalg.norm(d[:,:2],axis=1);want=np.clip(ratio[q][a:e+1],.8,.997)*g.leg;to=np.sqrt(np.maximum(want**2-d[:,2]**2,0));x=np.clip(r-to,0,9);w[a:e+1,:2]=np.median(-d[:,:2]/np.maximum(r,1)[:,None]*x[:,None],0);known[a:e+1]=True
            ok=np.flatnonzero(known)
            if len(ok):
                i=np.stack([np.interp(np.arange(n),ok,w[ok,c]) for c in range(3)],1);tar[s]=(tar[s][0]+np.where(known[:,None],i,gf(i,1.2,axis=0,mode='nearest')),tar[s][1])
    short=np.zeros(n)
    for s in('_l','_r'):
        d=T[:,IX['thigh'+s]]-tar[s][0];r=np.hypot(d[:,0],d[:,1]);most=np.sqrt(np.maximum((.9985*g.leg)**2-r**2,1));short=np.maximum(short,d[:,2]-most)
    from scipy.ndimage import maximum_filter1d
    p[:,2]-=np.maximum(gf(maximum_filter1d(np.maximum(short,0),7),2.5),np.maximum(short,0));T,W=g.pose(L,p)
    for s in('_l','_r'):
        f=IX['foot'+s];W[:,f]=tar[s][1];L=ik2(g,T,W,L,s,*tar[s]);T,W=g.pose(L,p)
    return above(g,L,p),p
def above(g,L,p):
    """No sole goes into the floor while it swings: the toes give first, then the whole foot rises."""
    B=g.k.bind;low=np.mean(g.low);n=len(L);L=L.copy()
    for s in('_l','_r'):
        f,b=IX['foot'+s],IX['ball'+s];T,W=g.pose(L,p);tip=B[b][:3,:3].T@np.array([0,8.5,-B[b][2,3]]);heel=B[f][:3,:3].T@np.array([0,-6.,-B[f][2,3]]);sole=low-B[b][2,3];ax=B[b][:3,:3].T@np.array([1.,0,0])
        z=(T[:,b]+W[:,b]@tip)[:,2]-sole;a=np.clip(np.arcsin(np.clip(-z/8.5,0,1))+0,0,math.radians(55))
        for t in range(n):
            if a[t]>.01:
                for sg in(1,-1):
                    Q=turn(ax*sg*a[t]);z1=(T[t,b]+W[t,b]@Q@tip)[2]-sole
                    if z1>z[t]:break
                L[t,b]=L[t,b]@Q
        T,W=g.pose(L,p);z=np.minimum((T[:,b]+W[:,b]@tip)[:,2],(T[:,f]+W[:,f]@heel)[:,2]);z=np.minimum(z,T[:,b,2]-B[b][2,3])-sole;up=np.maximum(-z,0)
        if up.max()>.2:
            u=np.maximum(gf(up,1.,mode='nearest'),up);L=ik2(g,T,W,L,s,T[:,f]+np.c_[0*u,0*u,u],W[:,f])
    return L
def turn(r):
    a=np.linalg.norm(r)
    if a<1e-9:return np.eye(3)
    x,y,z=r/a;K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]);return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def upright(L):
    """A cap of markers that sat askew: the head's own middle way is ours again, its movement stays."""
    L=L.copy()
    for b in('neck_01','neck_02','head'):i=IX[b];L[:,i]=(IDLE[i]@mean(L[:,i][:,None])[0].T)@L[:,i]
    return L
def ik2(g,T,W,L,s,want,F):
    """The leg laid to its ankle; the knee looks where the front of the thigh and the foot look (a straight leg has no bend to ask)."""
    h,k,a=IX['thigh'+s],IX['calf'+s],IX['foot'+s];L=L.copy();l1,l2=np.linalg.norm(g.t[k]),np.linalg.norm(g.t[a]);v=want-T[:,h];d=np.linalg.norm(v,axis=1);u=v/d[:,None];d=np.minimum(d,(l1+l2)*.9985)
    B=g.k.bind;fr=W[:,h]@(B[h][:3,:3].T@np.array([0,1.,0]));toe=F@(B[a][:3,:3].T@np.array([0,1.,0]));f=fr+.6*toe;f-=(f*u).sum(1)[:,None]*u;f/=np.linalg.norm(f,axis=1,keepdims=True)
    c=np.clip((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1);kn=T[:,h]+l1*(c[:,None]*u+np.sqrt(1-c*c)[:,None]*f);W=W.copy()
    def lay(R,off,to):
        a0=np.einsum('nij,j->ni',R,off/np.linalg.norm(off));b=to/np.linalg.norm(to,axis=1,keepdims=True);ax=np.cross(a0,b);co=(a0*b).sum(1);K=np.zeros((len(R),3,3));K[:,0,1]=-ax[:,2];K[:,0,2]=ax[:,1];K[:,1,0]=ax[:,2];K[:,1,2]=-ax[:,0];K[:,2,0]=-ax[:,1];K[:,2,1]=ax[:,0]
        return (np.eye(3)+K+K@K/np.maximum(1+co,1e-6)[:,None,None])@R
    end=T[:,h]+d[:,None]*u;W[:,h]=lay(W[:,h],g.t[k],kn-T[:,h]);W[:,k]=lay(W[:,h]@L[:,k],g.t[a],end-kn)
    W[:,a]=F;P=PAR[h];L[:,h]=np.swapaxes(W[:,P],1,2)@W[:,h];L[:,k]=np.swapaxes(W[:,h],1,2)@W[:,k];L[:,a]=np.swapaxes(W[:,k],1,2)@W[:,a];return L
def wrists(L):
    """A hand has two markers, and lying in the other hand it spins: no wrist goes further than it can, nor whirls."""
    from scipy.spatial.transform import Rotation as Q
    for s in('_l','_r'):
        i=IX['hand'+s];q=m2q(IDLE[i].T@L[:,i]);q[0]*=1 if q[0,3]>=0 else -1
        for t in range(1,len(q)):q[t]*=1 if (q[t]*q[t-1]).sum()>=0 else -1
        if np.median(q[:,3])<0:q=-q
        v=np.linalg.norm(q[:,:3],axis=1);a=2*np.arctan2(v,q[:,3]);a=np.where(a>math.pi,a-2*math.pi,a);r=q[:,:3]/np.maximum(v,1e-9)[:,None]*a[:,None];m=np.linalg.norm(r,axis=1);M=math.radians(62);k=np.where(m>.6*M,(.6*M+.4*M*np.tanh((m-.6*M)/(.4*M)))/np.maximum(m,1e-9),1.);r=r*k[:,None]
        w=np.linalg.norm(np.gradient(r,axis=0),axis=1)*30;f=np.clip(gf((w>9).astype(float),3)*3,0,1)[:,None];r=gf(r,.8,axis=0,mode='nearest')*(1-f)+gf(r,5,axis=0,mode='nearest')*f;L[:,i]=IDLE[i]@Q.from_rotvec(r).as_matrix()
    return L
def turns(g,J,G):
    """walks.py's, but a joint between two of theirs goes by the turn that has grown from the first frame, so that half of it never leaps."""
    W=np.zeros((len(G),55,3,3));have=np.zeros(55,bool)
    for b,f in FROM.items():
        A=G[:,J.index(f[0])]
        if len(f)>1:
            q=m2q(np.swapaxes(A,1,2)@G[:,J.index(f[1])]);q[0]*=np.sign(q[0,3]) or 1
            for t in range(1,len(q)):q[t]*=1 if (q[t]*q[t-1]).sum()>=0 else -1
            if np.median(q[:,3])<0:q=-q
            v=np.linalg.norm(q[:,:3],axis=1);an=np.arctan2(v,q[:,3])*f[2];A=A@q2m(np.c_[q[:,:3]/np.maximum(v,1e-9)[:,None]*np.sin(an)[:,None],np.cos(an)])
        W[:,IX[b]]=A@g.M[b];have[IX[b]]=True
    L=np.zeros_like(W)
    for i in range(55):
        L[:,i]=(np.swapaxes(W[:,PAR[i]],1,2)@W[:,i] if PAR[i]>=0 else W[:,i]) if have[i] else FINGERS[i]
        if not have[i]:W[:,i]=W[:,PAR[i]]@L[:,i]
    return wrists(L)
def closed(L,p,i,j,B):
    """Frames i..j as a loop: over the last B it runs over into what came before i."""
    n=j-i;Lo=L[i:j].copy();po=p[i:j].copy();mv=p[i]-p[j];mv[2]=0
    for t in range(n-B,n):
        u=(t-(n-B)+1)/(B+1);u=u*u*u*(u*(6*u-15)+10);q=i+t-n;Lo[t]=slerp(L[i+t],L[q],np.full((55,1),u));po[t]=p[i+t]*(1-u)+(p[q])*u
    return Lo,po
def seam_at(g,L,p,on,lo,hi,B=18,step=2):
    """Where to cut: both soles stand at the same places, the body is held alike and goes the same way."""
    T,W=g.pose(L,p);key=[IX[b+s] for b in('foot','ball','hand','lowerarm','calf') for s in('_l','_r')]+[IX['head'],IX['pelvis'],IX['spine_05']];X=T[:,key];V=gf(np.gradient(X,axis=0),2,axis=0)*30
    wt=np.array([3,3,3,3,1,1,1,1,1.5,1.5,1,2,1.5])[:,None];n=len(L);best=[]
    for i in range(B,n-lo,step):
        J=np.arange(i+lo,min(i+hi,n-1),step)
        if not len(J):continue
        d=np.linalg.norm((X[J]-X[i])*wt,axis=2).mean(1)+.25*np.linalg.norm((V[J]-V[i]),axis=2).mean(1)+.012*(hi-(J-i))/30*4
        k=int(np.argmin(d));best.append((d[k],i,int(J[k])))
    best.sort();return best
def make(g,name,a=0,b=None,lo=8,hi=60,B=18,cut=None,face=None,keep=1.,knee=None):
    t=Take(g,name,a,b,face,keep,knee);n=len(t.L)
    if cut:sc,i,j=0,int(cut[0]*30),int(cut[1]*30)
    else:
        q=seam_at(g,t.L,t.p,t.on,int(lo*30),int(hi*30),B)
        if not q:raise RuntimeError(f'{name}: too short')
        sc,i,j=q[0]
    L,p=closed(t.L,t.p,i,j,B);on=[(np.r_[m[i:j]],np.r_[h[i:j]]) for m,h in t.on]
    # the soles once more, now that the end has been bent back
    for q,(m,h) in enumerate(on):
        for x in range(j-i-B,j-i):m[x]=m[x] and t.on[q][0][i+x-(j-i)];h[x]=h[x] and t.on[q][1][i+x-(j-i)]
    c=p[:,:2].mean(0);p=p-[c[0],c[1],0]
    return dict(name=name,L=L,p=p,on=on,seam=sc,cut=(t.at[0]/30+i/30,t.at[0]/30+j/30),turned=t.turned)
def tell(g,c):
    L,p=c['L'],c['p'];T,W=g.pose(L,p);n=len(L);sl=[]
    for q,s in enumerate(('_l','_r')):
        b=T[:,IX['ball'+s]];v=np.linalg.norm(np.diff(b[:,:2],axis=0),axis=1)*30;m=c['on'][q][0][1:]&c['on'][q][0][:-1];sl.append(v[m].mean() if m.any() else 0)
    w=np.degrees(2*np.arccos(np.clip(np.abs((m2q(L)*m2q(np.roll(L,-1,0))).sum(-1)),0,1)))*30;k=[i for i in range(55) if i<9 or BONES[i][:-2] in('clavicle','upperarm','lowerarm','hand','thigh','calf','foot')]
    acc=np.abs(np.diff(w[:,k],axis=0)).max(1);kn=[np.degrees(np.arccos(np.clip((W[:,IX['thigh'+s]][:,:,0]*W[:,IX['calf'+s]][:,:,0]).sum(1),-1,1))) for s in('_l','_r')]
    return f"{c['name']} {c['cut'][0]:.1f}-{c['cut'][1]:.1f}s = {n/30:.1f}s seam {c['seam']:.1f} slide {max(sl):.1f} cm/s hips wander {np.ptp(p[:,0]):.0f}x{np.ptp(p[:,1]):.0f} up {np.ptp(p[:,2]):.0f} fastest joint {w[:,k].max():.0f} jerk {np.percentile(acc,99.5):.0f}/{acc.max():.0f} knees {np.median(kn[0]):.0f} {np.median(kn[1]):.0f} turns {c['turned']:.0f}"
def footfalls(J,T):
    v=gf(np.gradient(T[:,0,:2],axis=0),8,axis=0,mode='nearest');u=v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-6);r=((T[:,J.index('LeftFoot'),:2]-T[:,0,:2])*u).sum(1);r=gf(r,1.2);return [i for i in range(5,len(r)-5) if r[i]==r[i-5:i+6].max() and r[i]>8]
def gaits(name,n=1,a=0,b=None):
    """Whole strides (left heel to left heel), the evenest first."""
    J,T,G,par=cmu.load(name);H=cmu.heading(J,G);F=[f for f in footfalls(J,T) if f>=a*30 and (b is None or f<=b*30)];out=[];R0=np.stack([np.swapaxes(G[:,0],1,2)@G[:,k] for k in range(len(J))],1)
    for k in range(len(F)-n):
        i,j=F[k],F[k+n];tm=(j-i)/30
        if not .75*n<tm<2.2*n:continue
        path=np.linalg.norm(np.diff(gf(T[i:j+1,0,:2],3,axis=0),axis=0),axis=1).sum();e=np.degrees(np.sqrt(np.mean((m2q(np.swapaxes(R0[i],1,2)@R0[j])[:,:3]*2)**2)*3));turn=abs(np.degrees(H[j]-H[i]))/n
        out.append((e+turn*.25,i,j,round(path/tm),round(path/n),round(tm/n,2),round(turn),round(e,1)))
    return sorted(out),(J,T,G,par)
def walk(g,name,i,j,data,n,B=8,stride=None):
    """walks.py's loop for these trials: straightened, on the spot, over into what came before the start."""
    J,T,G,par=data;B=min(B,i);x=np.arange(i-B,j+1);s=(x-i)/(j-i);H=gf(cmu.heading(J,G),12,mode='nearest');R=rz(-H[x]);v=np.gradient(gf(T[:,0,:2],.5,axis=0),axis=0)[x];v=np.einsum('nij,nj->ni',R[:,:2,:2],v);p=np.cumsum(v,0);p-=p[B];go=p[-1].copy();side=math.atan2(-go[0],go[1]);p=p@rz(np.array(-side))[:2,:2].T;dist=p[-1,1]
    R=rz(np.full(len(x),-side*.5))@R;away=p-np.outer(s,p[-1]);Gx=R[:,None]@G[x];leg=np.linalg.norm(T[0,J.index('LeftUpLeg')]-T[0,J.index('LeftLeg')])+np.linalg.norm(T[0,J.index('LeftLeg')]-T[0,J.index('LeftFoot')]);k=g.leg/leg
    ank=min(np.percentile(T[i:j,J.index(q),2],5) for q in('LeftFoot','RightFoot'));L=turns(g,J,Gx);L=upright(L) if name[:3]=='113' else L;mid=(T[x][:,J.index('LeftUpLeg'),2]+T[x][:,J.index('RightUpLeg'),2])/2;p3=np.c_[away*k,(mid-ank)*k+g.ank];_,W0=g.pose(L,p3);p3=p3-np.einsum('nij,j->ni',W0[:,0],(g.t[IX['thigh_l']]+g.t[IX['thigh_r']])/2)
    m=j-i;Lo=L[B:B+m].copy();po=p3[B:B+m].copy()
    for t in range(m-B,m):u=(t-(m-B)+1)/(B+1);u=u*u*(3-2*u);Lo[t]=slerp(L[B+t],L[t-(m-B)],np.full((55,1),u));po[t]=p3[B+t]*(1-u)+p3[t-(m-B)]*u
    po[:,:2]-=po[:,:2].mean(0);dist*=k
    if stride:
        kk=stride*n/dist
        if kk>1.02:Lo,po=widen(g,Lo,po,min(kk,1.25));dist*=min(kk,1.25)
    Lo=above(g,plant(g,Lo,po,dist),po);T1,_=g.pose(Lo,po);po[:,2]-=np.mean([T1[:,IX['ball'+q],2].min() for q in('_l','_r')])-np.mean(g.low)
    return dict(name=name,L=Lo,p=po,dist=dist,sec=m/30,on=None,cut=(i/30,j/30),seam=seam(Lo,po),slid=slide(g,Lo,po,dist,m/30)[:2])
