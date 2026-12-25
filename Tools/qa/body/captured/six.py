from acts import *
import pickle
g=ClipRig()
ARM={s:[i for i,b in enumerate(BONES) if b.endswith(s) and any(k in b for k in('clavicle','arm','hand','thumb','index','middle','ring','pinky'))] for s in('_l','_r')}
HEADS=[IX['neck_01'],IX['neck_02'],IX['head']]
FING={'fist':(62,78,40),'cup':(38,50,24),'box':(14,20,8),'rest':(16,24,10)}
def fingers(L,s,kind,w=1.):
    """Hands the trials know nothing of: fingers bent round what is held."""
    a=FING[kind]
    for b,m in(('index',.86),('middle',1.),('ring',1.04),('pinky',1.08)):
        for k in(1,2,3):i=IX[f'{b}_0{k}{s}'];L[:,i]=slerp(L[:,i],np.repeat((FINGERS[i]@rz(np.array(math.radians(-a[k-1]*m))))[None],len(L),0),np.full((len(L),1),1.)*np.reshape(w,(-1,1)) if np.ndim(w) else np.full((len(L),1),w))
def palms(T):return [(T[:,IX['hand'+s]]+T[:,IX['middle_01'+s]])/2 for s in('_l','_r')]
def armto(L,p,s,want):
    """The hand's root to want: the elbow keeps its side (shoulder-hand line turned, then the bend)."""
    T,W=g.pose(L,p);h,k,a=IX['upperarm'+s],IX['lowerarm'+s],IX['hand'+s];l1,l2=np.linalg.norm(g.t[k]),np.linalg.norm(g.t[a]);v=want-T[:,h];d=np.linalg.norm(v,axis=1);u=v/d[:,None];d=np.minimum(d,(l1+l2)*.995);pole=T[:,k]-T[:,h];pole-=(pole*u).sum(1)[:,None]*u;pole/=np.maximum(np.linalg.norm(pole,axis=1,keepdims=True),1e-6)
    c=np.clip((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1);kn=T[:,h]+l1*(c[:,None]*u+np.sqrt(1-c*c)[:,None]*pole);end=T[:,h]+d[:,None]*u;H=W[:,a].copy()
    def lay(R,fr,to):
        a0=fr/np.linalg.norm(fr,axis=1,keepdims=True);b=to/np.linalg.norm(to,axis=1,keepdims=True);ax=np.cross(a0,b);co=(a0*b).sum(1);K=np.zeros((len(R),3,3));K[:,0,1]=-ax[:,2];K[:,0,2]=ax[:,1];K[:,1,0]=ax[:,2];K[:,1,2]=-ax[:,0];K[:,2,0]=-ax[:,1];K[:,2,1]=ax[:,0];return (np.eye(3)+K+K@K/np.maximum(1+co,1e-6)[:,None,None])@R
    W=W.copy();W[:,h]=lay(W[:,h],T[:,k]-T[:,h],kn-T[:,h]);W[:,k]=W[:,h]@L[:,k];W[:,k]=lay(W[:,k],np.einsum('nij,j->ni',W[:,k],g.t[a]),end-kn);W[:,a]=H;L=L.copy()
    for i in(h,k,a):L[:,i]=np.swapaxes(W[:,PAR[i]],1,2)@W[:,i]
    return L
def width(L,p,w,wide):
    """Palms so far apart (w: how much of it, by frame)"""
    T,_=g.pose(L,p);l,r=palms(T);d=l-r;n=np.linalg.norm(d,axis=1,keepdims=True);x=(wide-n)/2*np.reshape(w,(-1,1))*d/n;L=armto(L,p,'_l',T[:,IX['hand_l']]+x);return armto(L,p,'_r',T[:,IX['hand_r']]-x)
def ease(n,a,b):
    t=np.clip((np.arange(n)-a)/max(b-a,1),0,1);return t*t*t*(t*(6*t-15)+10)
def mix(A,B,w,bones=None):
    o=A.copy();k=range(55) if bones is None else bones;w=np.reshape(w,(-1,1,1))
    for i in k:o[:,i]=slerp(A[:,i],B[:,i],w[:,0])
    return o
def lift(name,a,up,wide,extra=1.0):
    """From standing to the load before the belly; there it comes to rest."""
    c=Take(g,name,a,up+.25,knee=5);n=len(c.L);u=int((up-a)*30);m=int(extra*30);x=np.arange(u+m).astype(float)
    # (the trial goes on to put the box on a shelf: it runs out here instead)
    s=np.where(x<u-8,x,u-8+10*(1-np.exp(-(x-u+8)/10.)));i=np.clip(np.floor(s).astype(int),0,n-2);f=(s-i);L=slerp(c.L[i],c.L[i+1],np.repeat(f[:,None,None],55,1));p=c.p[i]*(1-f[:,None])+c.p[i+1]*f[:,None]
    T,_=g.pose(L,p);l,r=palms(T);z=((l+r)/2)[:,2];grip=int(np.argmin(z));w=ease(len(L),grip-16,grip-3);L=width(L,p,w,wide)
    for q in('_l','_r'):fingers(L,q,'box')
    T,_=g.pose(L,p);l,r=palms(T);feet=(T[:,IX['ball_l']]+T[:,IX['foot_l']]+T[:,IX['ball_r']]+T[:,IX['foot_r']])/4;ah=((l+r)/2-feet)[grip];p=p-[*feet[grip][:2],0]
    return dict(name=name,L=L,p=p,on=None,Grip=grip/30,Up=u/30,Ahead=ah[1],side=ah[0],low=z[grip])
if __name__=='__main__':
    R={}
    W0=44.
    a=R['Box_Lift']=lift('115_08',.1,1.75,W0)
    b=lift('115_09',0.05,1.62,W0,.6);b['L'],b['p']=b['L'][::-1].copy(),b['p'][::-1].copy();b['Down']=len(b['L'])/30-b['Grip'];R['Box_Set']=b
    o,d=gaits('113_26',2);w=walk(g,'113_26',190,267,d,2);w['L']=width(w['L'],w['p'],np.ones(len(w['L'])),W0)
    for q in('_l','_r'):fingers(w['L'],q,'box')
    R['Box_Walk']=w
    # standing with it: a quiet stand under arms that hold
    st=make(g,'113_21',lo=8,hi=11,knee=5);hold=np.repeat(a['L'][-1:],len(st['L']),0);R['Stand_Calm']=st
    h=dict(st);h['L']=mix(st['L'],hold,np.ones(len(st['L'])),ARM['_l']+ARM['_r']);h['L']=width(h['L'],h['p'],np.ones(len(h['L'])),W0);R['Box_Hold']=h
    for k in('Box_Lift','Box_Set'):c=R[k];print(k,len(c['L'])/30,{q:round(float(c[q]),2) for q in('Grip','Up','Ahead','side','low','Down') if q in c})
    # a wait of half a minute, twice
    R['Wait_A']=make(g,'40_10',lo=20,hi=50,keep=.3,knee=5);R['Wait_B']=make(g,'40_11',lo=20,hi=48,keep=.3,knee=5)
    # two who talk
    R['Listen']=make(g,'18_08',lo=8,hi=17,knee=5);R['Talk_A']=make(g,'19_08',lo=8,hi=17,knee=5);R['Talk_B']=make(g,'26_06',lo=12,hi=30,knee=5);R['Talk_C']=make(g,'26_05',lo=12,hi=30,knee=5)
    # the cup: a real sip, laid over a real wait
    c=Take(g,'23_13',3.4,7.7,knee=5);base=R['Wait_B'];L=base['L'].copy();n=len(L);home_=int((7.0-3.4)*30);arm=np.repeat(c.L[home_:home_+1],n,0);cu=mix(L,arm,np.ones(n),ARM['_r']);sips=[]
    for at in(4.4,13.2,20.5):
        i0,i1=int((4.35-3.4)*30),int((6.75-3.4)*30);m=i1-i0;t0=int(at*30);w=ease(m,0,9)*(1-ease(m,m-10,m-1));seg=c.L[i0:i1];cu[t0:t0+m]=mix(cu[t0:t0+m],seg,w,ARM['_r']);cu[t0:t0+m]=mix(cu[t0:t0+m],seg,w*.85,HEADS);sips.append(at)
    fingers(cu,'_r','cup');R['Cup']=dict(base,L=cu,name='23_13 over 40_11',sips=sips)
    R['Sweep']=make(g,'13_23',lo=12,hi=33,keep=.45,knee=5)
    for q in('_l','_r'):fingers(R['Sweep']['L'],q,'fist')
    R['Lean']=make(g,'40_11',a=18.5,b=27.5,lo=5,hi=9,keep=.35,knee=5)
    for k,c in R.items():
        if c.get('on') is not None:print(k,tell(g,c))
        else:print(k,c['name'],len(c['L'])/30)
    pickle.dump(R,open('six.pkl','wb'))
