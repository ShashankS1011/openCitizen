"""Captured walks for our residents: "The 100STYLE Dataset - Ian Mason" (Ian Mason, Sebastian Starke, Taku Komura, CC BY 4.0) fitted to our skeleton.

    python3 Tools/qa/body/walks.py <folder with the BVH files and Frame_Cuts.csv> <bodyclips.bin of a -ClipTape run> <out.json>

For each manner it looks for the straightest two strides, carries every joint's turn over from their T-pose to ours, closes the loop, widens the step to
what the pace of our streets asks for, plants the soles, and writes the local turns for Tools/unreal/import_walks.py. It prints the lines for
Source/SpaceGame/Private/SpaceStrideLibrary.inl. The dressed bodies (garments.py) have to be in ~/.cache/spacegame_body/skin. Needs numpy and scipy.
"""
import json, math, re, struct, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d as gf
from scipy.interpolate import PchipInterpolator as PI
BVH,CLIPS,OUT=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import fit_stride_library as FS
ROOT=Path(__file__).resolve().parents[3]; SKIN=Path.home()/'.cache/spacegame_body/skin'
t=(ROOT/'Source/SpaceGame/Public/SpaceBodyRig.h').read_text(); BONES=re.findall(r'"([a-z0-9_]+)"',t[t.index('Names[Count] = {'):t.index('return Names[I]')]); IX={b:i for i,b in enumerate(BONES)}
def par(b):
    n=b[:-2] if b[-2:] in('_l','_r') else b; s=b[-2:]
    if b=='pelvis':return None
    if b.startswith('spine') or b.startswith('neck') or b=='head':return BONES[IX[b]-1]
    if n=='clavicle':return 'spine_05'
    if n=='thigh':return 'pelvis'
    m={'upperarm':'clavicle','lowerarm':'upperarm','hand':'lowerarm','calf':'thigh','foot':'calf','ball':'foot'}
    if n in m:return m[n]+s
    k=int(n[-1]); return n[:-1]+str(k-1)+s if k>1 else 'hand'+s
PAR=[IX[par(b)] if par(b) else -1 for b in BONES]
def q2m(q):
    q=q/np.linalg.norm(q,axis=-1,keepdims=True); x,y,z,w=np.moveaxis(q,-1,0)
    return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
def m2q(m):
    m=np.asarray(m); w=np.sqrt(np.maximum(0,1+m[...,0,0]+m[...,1,1]+m[...,2,2]))/2; x=np.sqrt(np.maximum(0,1+m[...,0,0]-m[...,1,1]-m[...,2,2]))/2
    y=np.sqrt(np.maximum(0,1-m[...,0,0]+m[...,1,1]-m[...,2,2]))/2; z=np.sqrt(np.maximum(0,1-m[...,0,0]-m[...,1,1]+m[...,2,2]))/2
    k=np.argmax(np.stack([w,x,y,z],-1),-1); q=np.zeros(m.shape[:-2]+(4,))
    a=m
    c0=np.stack([a[...,2,1]-a[...,1,2],a[...,0,2]-a[...,2,0],a[...,1,0]-a[...,0,1],4*w*w],-1)
    c1=np.stack([4*x*x,a[...,0,1]+a[...,1,0],a[...,0,2]+a[...,2,0],a[...,2,1]-a[...,1,2]],-1)
    c2=np.stack([a[...,0,1]+a[...,1,0],4*y*y,a[...,1,2]+a[...,2,1],a[...,0,2]-a[...,2,0]],-1)
    c3=np.stack([a[...,0,2]+a[...,2,0],a[...,1,2]+a[...,2,1],4*z*z,a[...,1,0]-a[...,0,1]],-1)
    q=np.choose(k[...,None],[c0,c1,c2,c3]); return q/np.linalg.norm(q,axis=-1,keepdims=True)
def clips(path,want):
    """name -> (time, T[n,55,3], M[n,55,3,3])"""
    b=Path(path).read_bytes(); n,ins=struct.unpack_from('<II',b,4); row=4+4+4+2+2+ins+2*n*20; p=16; words={}; out={}
    dt=np.dtype([('t','<f4',3),('q','<i2',4)])
    while p<len(b):
        if b[p]==87:
            i,=struct.unpack_from('<H',b,p+1); l=b[p+3]; words[i]=b[p+4:p+4+l].decode(); p+=4+l
        else:
            f,tm,who,g,lab=struct.unpack_from('<IfIHH',b,p+1); name=words[lab].split('|')[2]
            if want(name):
                a=np.frombuffer(b,dt,n,p+1+16+ins); out.setdefault(name,[]).append((tm,a['t'].astype(float),q2m(a['q']/32767.)))
            p+=1+row
    return {k:(np.array([x[0] for x in v]),np.stack([x[1] for x in v]),np.stack([x[2] for x in v])) for k,v in out.items()}
class Skin:
    def __init__(s,name):
        b=(SKIN/f'SKM_Orbital_{name}.skin').read_bytes(); _,nb,nv,nt=struct.unpack_from('<4sIII',b); p=16
        inv=np.frombuffer(b,'<f4',nb*12,p).reshape(nb,3,4); p+=nb*48; s.inv=np.concatenate([inv,np.tile([[[0,0,0,1.]]],(nb,1,1))],1)
        s.p=np.frombuffer(b,'<f4',nv*3,p).reshape(-1,3); p+=nv*12; s.o=np.frombuffer(b,'u1',nv*4,p).reshape(-1,4); p+=nv*4; s.w=np.frombuffer(b,'<f4',nv*4,p).reshape(-1,4); p+=nv*16; s.f=np.frombuffer(b,'<u4',nt*3,p).reshape(-1,3)
        s.bind=np.linalg.inv(s.inv)
    def pose(s,T,M):
        G=np.tile(np.eye(4),(55,1,1)); G[:,:3,:3]=M; G[:,:3,3]=T; A=(G@s.inv)[:,:3]; h=np.c_[s.p,np.ones(len(s.p))]
        return np.einsum('vk,vkij,vj->vi',s.w,A[s.o],h)
import csv
P3=np.array([[1.,0,0],[0,0,1],[0,1,0]])          # theirs: x left, y up, z ahead; ours: x left, y ahead, z up
def bvh(path):
    J=[];stack=[];off=None;L=open(path);par=[];offs=[]
    for l in L:
        w=l.split()
        if not w:continue
        if w[0] in('ROOT','JOINT'):J.append(w[1]);par.append(stack[-1] if stack else -1);stack.append(len(J)-1);offs.append(None);end=False
        elif w[0]=='End':stack.append(-2)
        elif w[0]=='OFFSET' and stack[-1]>=0:offs[stack[-1]]=[float(x) for x in w[1:4]]
        elif w[0]=='CHANNELS':pass
        elif w[0]=='}':stack.pop()
        elif w[0]=='Frame':break
    D=np.array([l.split() for l in L if l.strip()],float)
    r=np.radians(D[:,3:].reshape(len(D),-1,3)); c,s=np.cos(r),np.sin(r); I=np.zeros(r.shape[:2]); 
    def m(a,ax):
        c,s=np.cos(a),np.sin(a);M=np.zeros(a.shape+(3,3));i,j=[(1,2),(2,0),(0,1)][ax];M[...,ax,ax]=1;M[...,i,i]=c;M[...,j,j]=c;M[...,i,j]=-s;M[...,j,i]=s;return M
    R=m(r[...,0],1)@m(r[...,1],0)@m(r[...,2],2)
    G=np.zeros_like(R);T=np.zeros(R.shape[:3]);offs=np.array(offs)
    for k,p in enumerate(par):
        if p<0:G[:,k]=R[:,k];T[:,k]=D[:,:3]
        else:G[:,k]=G[:,p]@R[:,k];T[:,k]=T[:,p]+np.einsum('nij,j->ni',G[:,p],offs[k])
    rest=np.zeros((len(J),3))
    for k,p in enumerate(par):rest[k]=(rest[p] if p>=0 else 0)+offs[k]
    return J,T@P3.T,P3@G@P3.T,rest@P3.T
def slerp(A,B,t):
    q=m2q(A);p=m2q(B);d=(q*p).sum(-1,keepdims=True);p=np.where(d<0,-p,p);d=np.clip(np.abs(d),0,1);a=np.arccos(d);s=np.sin(a);t=np.asarray(t)
    r=np.where(s<1e-5,q*(1-t)+p*t,(np.sin((1-t)*a)*q+np.sin(t*a)*p)/np.where(s<1e-5,1,s));return q2m(r)
def arc(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
FROM={'pelvis':('Hips',),'spine_01':('Hips','Chest',.5),'spine_02':('Chest',),'spine_03':('Chest2',),'spine_04':('Chest3',),'spine_05':('Chest4',),'neck_01':('Neck',),'neck_02':('Neck','Head',.5),'head':('Head',)}
for s,S in(('_l','Left'),('_r','Right')):
    for a,b in(('clavicle','Collar'),('upperarm','Shoulder'),('lowerarm','Elbow'),('hand','Wrist'),('thigh','Hip'),('calf','Knee'),('foot','Ankle'),('ball','Toe')):FROM[a+s]=(S+b,)
def tpose(skin):
    """Our rest pose, arms out to the side and legs straight down, as theirs stands: the turn of each bone there."""
    B=skin.bind;p=lambda b:B[IX[b]][:3,3];M={b:B[IX[b]][:3,:3].copy() for b in BONES}
    for s,x in(('_l',1.),('_r',-1.)):
        side=np.array([x,0,0]);A=arc(p('lowerarm'+s)-p('upperarm'+s),side)
        M['upperarm'+s]=A@M['upperarm'+s]
        F=arc(A@(p('hand'+s)-p('lowerarm'+s)),side)@A;M['lowerarm'+s]=F@M['lowerarm'+s]
        H=arc(F@(p('middle_01'+s)-p('hand'+s)),side)@F
        n=H@np.cross(p('index_01'+s)-p('hand'+s),p('pinky_01'+s)-p('hand'+s))*x   # palm: which way does it look with the arms out?
        a=math.atan2(n[1],-n[2])*1.; 
        HOW.setdefault('palm'+s,round(math.degrees(a),1)); r=lambda t:np.array([[1,0,0],[0,math.cos(t),-math.sin(t)],[0,math.sin(t),math.cos(t)]])
        best=min((np.linalg.norm(r(t)@n/np.linalg.norm(n)-[0,0,-1]),t) for t in np.radians(np.arange(-180,180,1.)))[1]
        HOW['roll'+s]=round(math.degrees(best),1)
        M['hand'+s]=r(best)@H@M['hand'+s];M['lowerarm'+s]=r(best*FORE)@M['lowerarm'+s]
        down=np.array([0,0,-1.]);T=arc(p('calf'+s)-p('thigh'+s),down);M['thigh'+s]=T@M['thigh'+s];M['calf'+s]=arc(p('foot'+s)-p('calf'+s),down)@M['calf'+s]
        d=p('ball'+s)-p('foot'+s);y=math.atan2(d[0],d[1]);Y=np.array([[math.cos(y),-math.sin(y),0],[math.sin(y),math.cos(y),0],[0,0,1.]]);M['foot'+s]=Y@M['foot'+s];M['ball'+s]=Y@M['ball'+s]
    return M
HOW={};FORE=.5
LEGSRC=43.744+43.214
class Fit:
    def __init__(s,skin):
        s.k=skin;s.M=tpose(skin);B=skin.bind;s.t=np.zeros((55,3))
        for i,p in enumerate(PAR):
            if p>=0:s.t[i]=B[p][:3,:3].T@(B[i][:3,3]-B[p][:3,3])
        g=lambda b:B[IX[b]][:3,3];s.leg=np.linalg.norm(g('thigh_l')-g('calf_l'))+np.linalg.norm(g('calf_l')-g('foot_l'));s.ank=g('foot_l')[2];s.L0=np.stack([B[PAR[i]][:3,:3].T@B[i][:3,:3] if PAR[i]>=0 else B[i][:3,:3] for i in range(55)])
    def turns(s,J,G):
        W=np.zeros((len(G),55,3,3));have=np.zeros(55,bool)
        for b,f in FROM.items():
            g=G[:,J.index(f[0])]
            if len(f)>1:g=slerp(g,G[:,J.index(f[1])],f[2])
            W[:,IX[b]]=g@s.M[b];have[IX[b]]=True
        L=np.zeros_like(W)
        for i in range(55):
            L[:,i]=(np.swapaxes(W[:,PAR[i]],1,2)@W[:,i] if PAR[i]>=0 else W[:,i]) if have[i] else FINGERS[i]
            if not have[i]:W[:,i]=W[:,PAR[i]]@L[:,i]
        return L
    def pose(s,L,pel):
        W=np.zeros_like(L);T=np.zeros(L.shape[:3])
        for i,p in enumerate(PAR):
            if p<0:W[:,i]=L[:,i];T[:,i]=pel
            else:W[:,i]=W[:,p]@L[:,i];T[:,i]=T[:,p]+np.einsum('nij,j->ni',W[:,p],s.t[i])
        return T,W
C=clips(CLIPS,lambda n:n in('MH_M_Relaxed_Walk_Loop_F','MH_M_Neutral_Walk_Loop_F','MH_M_Relaxed_Stand_Idle_Loop'))
def local(M):return np.stack([np.swapaxes(M[:,PAR[i]],1,2)@M[:,i] if PAR[i]>=0 else M[:,i] for i in range(55)],1)
def mean(M):
    u,_,v=np.linalg.svd(M.mean(0));d=np.linalg.det(u@v);u[...,-1]*=d[...,None];return u@v
FINGERS=mean(local(C['MH_M_Relaxed_Walk_Loop_F'][2]))
CUTS={r['STYLE_NAME']:r for r in csv.DictReader(open(BVH/'Frame_Cuts.csv'))} if (BVH/'Frame_Cuts.csv').exists() else {}  # (captured/ only borrows the skeleton)
def heading(G):
    # which way the hips and the chest look, together
    v=G[:,0][:,:2,1]+G[:,4][:,:2,1];return np.unwrap(np.arctan2(-v[:,0],v[:,1]))
def steps(J,T):
    """Moments the left foot comes down (heel), by the foot's furthest reach ahead of the hips along the way."""
    v=gf(np.gradient(T[:,0,:2],axis=0),12,axis=0);u=v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-6)
    o={}
    for s in('Left','Right'):
        r=((T[:,J.index(s+'Ankle'),:2]-T[:,0,:2])*u).sum(1);r=gf(r,2);o[s]=[i for i in range(8,len(r)-8) if r[i]==r[i-8:i+9].max() and r[i]>8]
    return o
def find(st,strides=(2,),kind='FW',top=1):
    J,T,G,_=bvh(BVH/f'{st}_{kind}.bvh');c=CUTS[st];a,b=int(c[kind+'_START']),int(c[kind+'_STOP']);T,G=T[a:b],G[a:b]
    H=heading(G);L=steps(J,T)['Left'];out=[]
    Lo=np.stack([np.swapaxes(G[:,0],1,2)@G[:,k] for k in range(1,len(J))],1)
    for n in strides:
        for k in range(len(L)-n):
            i,j=L[k],L[k+n];d=T[j,0,:2]-T[i,0,:2];dist=np.linalg.norm(d);path=np.linalg.norm(np.diff(T[i:j+1,0,:2],axis=0),axis=1).sum();tm=(j-i)/60
            if tm<.6*n or tm>2.2*n:continue
            turn=np.degrees(H[j]-H[i]);w=np.degrees(np.ptp(gf(H,20)[i:j]));e=np.degrees(np.sqrt(np.mean((m2q(np.swapaxes(Lo[i],1,2)@Lo[j])[:,:3]*2)**2)*3))
            out.append(dict(i=i+a,j=j+a,n=n,speed=dist/tm,stride=dist/n,tm=tm/n,turn=turn,bend=w,seam=e,score=abs(turn)*.5+w*.3+e*1.0-min(dist/tm,130)*.12))
    out.sort(key=lambda o:o['score']);return out,(J,T,G,a)
ELBOW=math.radians(10)
def rz(a):
    c,s=np.cos(a),np.sin(a);M=np.zeros(np.shape(a)+(3,3));M[...,0,0]=c;M[...,1,1]=c;M[...,0,1]=-s;M[...,1,0]=s;M[...,2,2]=1;return M
def loop(f,st,o,data,kind='FW',B=16):
    """One loop of our rig: (local turns n×55, pelvis against a root that goes ahead evenly, cm travelled, seconds)."""
    J,T,G,a=data;i,j=o['i']-a,o['j']-a;B=min(B,i)
    x=np.arange(i-B,j+1);s=(x-i)/(j-i);H=gf(heading(G),20)
    # straighten: the way bends a little, the body does not
    q=np.polyfit(s,H[x],2);yaw=np.polyval(q,s);R=rz(-yaw)
    v=np.gradient(T[:,0,:2],axis=0)[x];v=np.einsum('nij,nj->ni',R[:,:2,:2],v);p=np.cumsum(v,0);p-=p[B]
    go=p[-1].copy();side=math.atan2(-go[0],go[1]);R=rz(np.full(len(x),-side))@R;p=p@rz(np.array(-side))[:2,:2].T;dist=p[-1,1]
    away=p-np.outer(s,p[-1]);Gx=R[:,None]@G[x]
    ank=min(np.percentile(T[i:j,J.index(k+'Ankle'),2],5) for k in('Left','Right'));k=f.leg/LEGSRC
    L=f.turns(J,Gx);pel=np.c_[away*k,(T[x,0,2]-ank)*k+f.ank+(f.k.bind[0][2,3]-f.k.bind[IX['thigh_l']][2,3])*1.0]
    # the end runs over into what came before the start
    w=np.clip((s-(1-B/(j-i)))/(B/(j-i)),0,1);w=w*w*(3-2*w);n=j-i;Lo=L[B:B+n].copy();po=pel[B:B+n].copy()
    for t in range(n-B,n):
        u=w[B+t];Lo[t]=slerp(L[B+t],L[t-(n-B)],u);po[t]=pel[B+t]*(1-u)+pel[t-(n-B)]*u
    po[:,0]-=po[:,0].mean();po[:,1]-=po[:,1].mean()
    # nobody walks with straight elbows: the performer's T-pose was called zero there
    for b in('lowerarm_l','lowerarm_r'):Lo[:,IX[b]]=Lo[:,IX[b]]@rz(np.array(-ELBOW if False else ELBOW*BEND))
    m=int(round(n/2));tt=np.arange(m)*n/m;a0=np.floor(tt).astype(int);fr=tt-a0
    Lr=slerp(Lo[a0],Lo[(a0+1)%n],fr[:,None,None]);pr=po[a0]*(1-fr[:,None])+po[(a0+1)%n]*fr[:,None]
    return Lr,pr,dist*k,n/60.
BEND=1
def slide(f,L,p,dist,sec,fps=30):
    """How far a planted sole creeps over the ground, cm a step; and the lowest and highest a planted ball stands."""
    T,W=f.pose(L,p);n=len(L);out=[];hs=[]
    y=np.arange(n)*dist/n
    for s in('_l','_r'):
        b=T[:,IX['ball'+s]].copy();b[:,1]+=y;h=b[:,2];b2=np.r_[b,b+[0,dist,0]];low=np.r_[h,h]<h.min()+1.6
        v=np.linalg.norm(np.diff(b2[:,:2],axis=0),axis=1)*fps
        k=0
        while k<len(low)-1:
            if low[k]:
                e=k
                while e+1<len(low) and low[e+1]:e+=1
                if k>0 and e<len(low)-1 and e-k>4:out.append(np.linalg.norm(np.ptp(b2[k+1:e,:2],axis=0)))
                k=e
            k+=1
        hs.append(h.min())
    return np.mean(out) if out else -1,np.max(out) if out else -1,hs
def seam(L,p):
    d=np.degrees(2*np.arccos(np.clip(np.abs((m2q(L)*m2q(np.roll(L,-1,0))).sum(-1)),0,1)))*30   # deg/s per joint
    a=np.abs(np.diff(np.r_[d,d[:1]],axis=0));k=[i for i in range(55) if i<13 or BONES[i][:-2] in('upperarm','lowerarm','hand','thigh','calf','foot')]
    m=a[:,k].max(1);return m[-2:].max(),np.percentile(m,90)
def ik(f,T,W,L,s,want):
    """Leg s to put its ankle at want[n,3] keeping the foot as it was, the knee in its own plane."""
    h,k,a=IX['thigh'+s],IX['calf'+s],IX['foot'+s];l1=np.linalg.norm(f.t[k]);l2=np.linalg.norm(f.t[a]);W=W.copy()
    for t in range(len(T)):
        H,K,A=T[t,h],T[t,k],T[t,a];d=want[t]-H;r=min(np.linalg.norm(d),(l1+l2)*.9985);u=d/np.linalg.norm(d)
        pole=K-H;pole=pole-u*(pole@u);pole/=max(np.linalg.norm(pole),1e-6)
        c=(l1*l1+r*r-l2*l2)/(2*l1*r);c=min(1,max(-1,c));k2=H+u*l1*c+pole*l1*math.sqrt(1-c*c);a2=H+u*r
        W[t,h]=arc(K-H,k2-H)@W[t,h];W[t,k]=arc(A-K,a2-k2)@W[t,k]
    L=L.copy();L[:,h]=np.swapaxes(W[:,PAR[h]],1,2)@W[:,h];L[:,k]=np.swapaxes(W[:,h],1,2)@W[:,k];L[:,a]=np.swapaxes(W[:,k],1,2)@W[:,a];return L
def plant(f,L,p,dist):
    T,W=f.pose(L,p);n=len(L);y=np.arange(n)*dist/n
    for s in('_l','_r'):
        b=T[:,IX['ball'+s]].copy();h=b[:,2]-b[:,2].min();b[:,1]+=y;v=np.r_[np.linalg.norm(np.diff(np.r_[b,[b[0]+[0,dist,0]]][:,:2],axis=0),axis=1)]*30
        on=(h<1.5)&(gf(v,1,mode='wrap')<45);on3=np.r_[on,on,on];b3=np.r_[b-[0,dist,0],b,b+[0,dist,0]];off=np.full((3*n,3),np.nan);k=0
        while k<3*n:
            if on3[k]:
                e=k
                while e+1<3*n and on3[e+1]:e+=1
                if e-k>=4:
                    m=np.median(b3[k:e+1],0);off[k:e+1,:2]=(m-b3[k:e+1])[:,:2];off[k:e+1,2]=0
                k=e
            k+=1
        ok=np.flatnonzero(~np.isnan(off[:,0]));
        o=np.stack([PI(ok,off[ok,c],extrapolate=True)(np.arange(3*n)) for c in range(3)],1)[n:2*n];o=gf(o,.7,axis=0,mode='wrap')
        L=ik(f,T,W,L,s,T[:,IX['foot'+s]]+o);T,W=f.pose(L,p)
    return L
NAMES={'Neutral':'Plain','Proud':'Proud','Depressed':'Tired','HandsInPockets':'Pockets','ArmsFolded':'Folded','ArmsBehindBack':'BehindBack','OnPhoneLeft':'CallLeft','OnPhoneRight':'CallRight'}
PICK=list(NAMES)
class ClipRig(Fit):
    """The skeleton the clips are kept on: its own bone lengths, the same turns."""
    def __init__(s):
        super().__init__(Skin('drifter_averagemale'));tm,T,M=C['MH_M_Relaxed_Walk_Loop_F']
        for i,p in enumerate(PAR):
            if p>=0:s.t[i]=M[0,p].T@(T[0,i]-T[0,p])
        s.leg=np.linalg.norm(s.t[IX['calf_l']])+np.linalg.norm(s.t[IX['foot_l']]);s.low=[T[:,IX['ball'+x],2].min() for x in('_l','_r')]
def cycle(g,L,p,dist,sec):
    T,_=g.pose(L,p);n=len(L);rows=[[*T[t,IX['ball_l']],*T[t,IX['ball_r']]] for t in range(n)];rows.append(rows[0])
    return FS.measure(dict(track=rows,duration=sec,bones=['ball_l','ball_r']))
def widen(g,L,p,k):
    """Steps k times as long, the hips as much lower as the legs then need."""
    p=p.copy()
    for _ in range(3):
        T,W=g.pose(L,p);want={};short=0.
        for s in('_l','_r'):
            a=T[:,IX['foot'+s]].copy();h=T[:,IX['thigh'+s]];a[:,1]=T[:,0,1]+(a[:,1]-T[:,0,1])*k;want[s]=a
            reach=np.linalg.norm(a-h,axis=1);old=np.linalg.norm(T[:,IX['foot'+s]]-h,axis=1);most=np.maximum(old,g.leg*.985);over=np.maximum(0,reach-most)*reach/np.maximum(h[:,2]-a[:,2],1);short=max(short,over.max())
        if short<.15:break
        p[:,2]-=short
    T,W=g.pose(L,p)
    for s in('_l','_r'):L=ik(g,T,W,L,s,want[s]);T,W=g.pose(L,p)
    return L,p
def clasp(L):
    """Hands that lie in each other behind the back: loose fists, and no wrist bent up (the performer's gloves knew no fingers)."""
    for s in('_l','_r'):
        h=IX['hand'+s];n=len(L);L[:,h]=slerp(L[:,h],np.repeat(FINGERS_AT[h][None],n,0),np.full((n,1),.75))
        for b,a in(('index',28),('middle',32),('ring',36),('pinky',38)):
            for k in(1,2,3):i=IX[f'{b}_0{k}{s}'];L[:,i]=FINGERS[i]@rz(np.array(math.radians(-a)))
        for k in(1,2,3):i=IX[f'thumb_0{k}{s}'];L[:,i]=FINGERS[i]@rz(np.array(math.radians(-12)))
FINGERS_AT=FINGERS
def stand(f,st,seconds=8.,B=40):
    """The same person standing: the calmest eight seconds that end as they began, the hips swaying over soles that stay where they are."""
    J,T,G,_=bvh(BVH/f'{st}_ID.bvh');c=CUTS[st];a,b=int(c['ID_START']),int(c['ID_STOP']);T,G=T[a:b],G[a:b];n=2*int(min(seconds*30,(len(G)-B-60)/2));q=m2q(G)
    best=min((np.abs(np.degrees(2*np.arccos(np.clip(np.abs((q[i]*q[i+n]).sum(-1)),0,1)))).max()+40*np.abs(np.diff(q[i:i+n],axis=0)).max(),i) for i in range(B,len(q)-n,3))[1]
    x=np.arange(best-B,best+n);h=heading(G)[x].mean();G=rz(np.full(len(x),-h))[:,None]@G[x];L=f.turns(J,G);Lo=L[B:].copy()
    k=f.leg/LEGSRC;pel=(T[x,0]@rz(np.array(-h)).T)*k;pel[:,:2]-=pel[B:,:2].mean(0);po=pel[B:].copy()
    for t in range(n-B,n):u=(t-(n-B))/B;u=u*u*(3-2*u);Lo[t]=slerp(L[B+t],L[t-(n-B)],u);po[t]=pel[B+t]*(1-u)+pel[t-(n-B)]*u
    for k in('lowerarm_l','lowerarm_r'):Lo[:,IX[k]]=Lo[:,IX[k]]@rz(np.array(ELBOW*BEND))
    Lo,po=Lo[::2],po[::2];T,W=f.pose(Lo,po);po[:,2]-=np.mean([np.median(T[:,IX['ball'+q],2]) for q in('_l','_r')])-np.mean(f.low);T,W=f.pose(Lo,po)
    print(st,'before planting the balls wander',[np.ptp(T[:,IX['ball'+q]],0).round(1).tolist() for q in('_l','_r')],'hips sway',np.ptp(po,0).round(1).tolist())
    for q in('_l','_r'):
        a=IX['foot'+q];at=np.median(T[:,a],0);at[2]+=np.mean(f.low)-np.median(T[:,IX['ball'+q],2]);W[:,a]=mean(W[:,a][:,None])[0]
        Lo=ik(f,T,W,Lo,q,np.repeat(at[None],len(Lo),0));T,W=f.pose(Lo,po)
    print(st,'after',[np.ptp(T[:,IX['ball'+q]],0).round(2).tolist() for q in('_l','_r')],'balls',[T[0,IX['ball'+q]].round(1).tolist() for q in('_l','_r')],'pelvis',po[0].round(1).tolist())
    return Lo,po
# how long a step each of them takes on our skeleton, cm a stride, and how fast they go against an ordinary walk
GOES={'Neutral':(126,1.),'HandsInPockets':(128,.95),'ArmsFolded':(120,.9),'ArmsBehindBack':(114,.84),'OnPhoneLeft':(124,.92),'OnPhoneRight':(122,.92),'Depressed':(100,.74),'Heavyset':(124,.92),'Proud':(140,1.06)}
if __name__=='__main__':
    g=ClipRig();tm,T,M=C['MH_M_Relaxed_Walk_Loop_F'];print('relaxed by this measure',cycle(g,local(M)[:-1],T[:-1,0],645.3,4.1),'leg',g.leg)
    R={}
    for st in PICK:
        o,d=find(st);best=None
        for x in o[:5]:
            L,p,dist,sec=loop(g,st,x,d);kk=max(1.,min(1.2,GOES[st][0]*2/dist));L,p=widen(g,L,p,kk);dist*=kk;L=plant(g,L,p,dist);T,W=g.pose(L,p);p[:,2]-=np.mean([T[:,IX['ball_l'],2].min(),T[:,IX['ball_r'],2].min()])-np.mean(g.low);s=seam(L,p);c=x['score']+max(0,s[0]-s[1])*.15+400*max(0,GOES[st][0]*2/dist-1.) if kk>1.19 else x['score']+max(0,s[0]-s[1])*.15
            if best is None or c<best[0]:best=(c,L,p,dist,sec,x,kk)
        c,L,p,dist,sec,x,kk=best;cy=cycle(g,L,p,dist,sec);W=g.pose(L,p)[1];kn=min(np.degrees(np.arccos(np.clip((W[:,IX['thigh'+q]][:,:,0]*W[:,IX['calf'+q]][:,:,0]).sum(1),-1,1))).min() for q in('_l','_r'));a=slide(g,L,p,dist,sec);R[st]=dict(L=L,p=p,dist=dist,sec=sec,cycle=cy,frames=(x['i'],x['j']))
        print(f"{st:15s} {len(L)} frames, {dist:.0f} cm, cycle {cy[0]} {cy[1]:.1f} lead {cy[2]:.3f} heading {cy[3]:.3f}; slide {a[0]:.1f}; pelvis {p[:,2].mean():.1f}; wider {kk:.2f}; at {125*GOES[st][1]:.0f} cm/s {60*2*125*GOES[st][1]/cy[1]:.0f} steps a minute; knee straightest {kn:.0f}")
    clasp(R['ArmsBehindBack']['L'])
    out={}
    for st,r in R.items():
        L=np.concatenate([r['L'],r['L'][:1]]);p=np.concatenate([r['p'],r['p'][:1]]);q=m2q(L)
        for t in range(1,len(q)):q[t]*=np.where((q[t]*q[t-1]).sum(-1,keepdims=True)<0,-1,1)
        name=f'MH_Walk_{NAMES[st]}_Loop_F';cy=r['cycle'];print(f'{{ FName(TEXT("{name}")), {{ {cy[0]}, {cy[1]:.2f}, {cy[2]:.4f}, {cy[3]:.4f} }} }},')
        out[name]=dict(style=st,frames=[int(x) for x in r['frames']],fps=30,travel=round(r['dist'],3),pelvis=p.round(3).tolist(),turns={b:q[:,i].round(5).tolist() for i,b in enumerate(BONES)})
    for st in('Neutral','Proud','Depressed','HandsInPockets','ArmsFolded','ArmsBehindBack'):
        L,p=stand(g,st)
        if st=='ArmsBehindBack':clasp(L)
        w=R[st]['L'];arm=[IX[b+s] for b in('clavicle','upperarm','lowerarm','hand') for s in('_l','_r')];far=np.degrees(2*np.arccos(np.clip(np.abs((m2q(mean(L))*m2q(mean(w))).sum(-1)),0,1)))
        L=np.concatenate([L,L[:1]]);p=np.concatenate([p,p[:1]]);q=m2q(L)
        for t in range(1,len(q)):q[t]*=np.where((q[t]*q[t-1]).sum(-1,keepdims=True)<0,-1,1)
        name=f'MH_Stand_{NAMES[st]}_Loop';print(name,len(L),'keys; arms against the walk, degrees',{BONES[i]:round(far[i]) for i in arm})
        out[name]=dict(style=st,frames=[0,0],fps=30,travel=0.,pelvis=p.round(3).tolist(),turns={b:q[:,i].round(5).tolist() for i,b in enumerate(BONES)})
    OUT.write_text(json.dumps(out,separators=(',',':')))
