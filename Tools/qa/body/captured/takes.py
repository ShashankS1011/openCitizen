"""Every clip we take from the CMU trials: the table, and what our own hands add to them. -> takes.pkl"""
from wide import *
from six import lift,ease
from calm import calm_all
def hands_to(g,L,p,s,w,way,thumb,at=None):
    """A hand laid the way what it holds asks for: the fingers along way, the thumb's side towards thumb (both in the pelvis' own level frame); its middle to at."""
    T,W=g.pose(L,p);n=len(L);h=IX['hand'+s];m=IX['middle_01'+s];w=np.broadcast_to(np.reshape(w,-1),n)
    # the hand's own axes, as it lies in the resting pose
    T0,W0=g.pose(IDLE_L(L),np.zeros((1,3))+[0,0,95]);a=T0[0,m]-T0[0,h];a/=np.linalg.norm(a);i=T0[0,IX['index_01'+s]]-T0[0,IX['pinky_01'+s]];i-=(i@a)*a;i/=np.linalg.norm(i);F=np.stack([a,i,np.cross(a,i)],1);loc=W0[0,h].T@F
    f=W[:,0]@g.k.bind[0][:3,:3].T@np.array([0,1.,0]);yaw=np.arctan2(-f[:,0],f[:,1]);Y=np.stack([rz(x) for x in yaw]) if np.ndim(rz(yaw[0]))==2 else rz(yaw)
    a=np.asarray(way,float);a=a/np.linalg.norm(a);i=np.asarray(thumb,float);i=i-(i@a)*a;i/=np.linalg.norm(i);D=np.einsum('nij,jk->nik',Y,np.stack([a,i,np.cross(a,i)],1)@loc.T)
    Hw=slerp(W[:,h],D,w[:,None]);mid=(g.t[m])/2
    if at is not None:
        want=np.einsum('nij,nj->ni',Y,np.broadcast_to(at,(n,3)))+T[:,0]*[1,1,0]+[0,0,0];cur=T[:,h]+np.einsum('nij,j->ni',W[:,h],mid);want=cur+(want-cur)*w[:,None];L=armto(L,p,s,want-np.einsum('nij,j->ni',Hw,mid));T,W=g.pose(L,p)
    L=L.copy();L[:,h]=np.swapaxes(W[:,PAR[h]],1,2)@Hw;return L
def IDLE_L(L):return np.stack([IDLE])
WIDE,AHEAD,HIGH=44.,31.,101.
def held(L,p,w):
    """A load close to the belly, hands at the grips in its sides, upper arms hanging."""
    for s,x in(('_l',1),('_r',-1)):
        L=hands_to(g,L,p,s,w,(-.12*x,.62,-.78),(.0,.78,.62),(x*WIDE/2,AHEAD,HIGH));fingers(L,s,'grip',w if np.ndim(w) else float(w))
    return L
import six;six.FING['grip']=(34,58,30)
if __name__=='__main__':
    R=pickle.load(open('wide.pkl','rb'));R={k:v for k,v in R.items() if k[:6] not in('Pair_4','Pair_5')};O={}
    calm_all(R)
    # -- waits, one running into the next by a step or a shift of weight, never by a fade between two stands
    W=lambda k,m=0:(mirror(g,R[k]['L'],R[k]['p']) if m else (R[k]['L'],R[k]['p']))
    RINGS=(('Wait_05','Wait_09','Wait_12'),('Wait_10','Wait_06','-Wait_09'),('Wait_01','-Wait_05'),('Wait_03','Wait_11'),('Wait_08','-Wait_12','Wait_09'),('Wait_02','-Wait_10'),('Wait_04','Wait_05'),('Wait_07','-Wait_11','Wait_10'))
    for i,r in enumerate(RINGS,1):
        q=[W(k.lstrip('-'),k[0]=='-') for k in r];L,p,m=chain(g,q,30);c=dict(name='+'.join(r),L=L,p=p,cut=(0,0),marks=m);c['m']=measure(g,L,p);O[f'Ring_{i}']=c
    # -- a load
    a=lift('115_08',.1,1.75,WIDE);n=len(a['L']);G,U=int(a['Grip']*30),int(a['Up']*30);w=ease(n,G+8,U);a['L']=held(a['L'],a['p'],w);O['Box_Lift']=a
    b=lift('115_09',.05,1.62,WIDE,.6);n=len(b['L']);G2,U2=int(b['Grip']*30),int(b['Up']*30);b['L']=held(b['L'],b['p'],ease(n,G2+8,U2))[::-1].copy();b['p']=b['p'][::-1].copy();b['Down']=n/30-b['Grip'];O['Box_Set']=b
    o,d=gaits('113_26',2);c=walk(g,'113_26',190,267,d,2);c['L']=held(c['L'],c['p'],np.ones(len(c['L'])));O['Box_Walk']=c
    st=R['Wait_05'];h=dict(st);h['L']=held(st['L'].copy(),st['p'],np.ones(len(st['L'])));O['Box_Hold']=h
    # -- a cup: the real sip over calm stands
    c=Take(g,'23_13',3.4,7.7,knee=5);L,p,_=chain(g,[W('Wait_05'),W('Wait_09'),W('Wait_05',1)][:2],30);n=len(L);home_=int((7.0-3.4)*30);cu=mix(L,np.repeat(c.L[home_:home_+1],n,0),np.ones(n),ARM['_r']);sips=[]
    for at in(2.0,9.6):
        i0,i1=int((4.35-3.4)*30),int((6.75-3.4)*30);m=i1-i0;t0=int(at*30);q=ease(m,0,9)*(1-ease(m,m-10,m-1));seg=c.L[i0:i1];cu[t0:t0+m]=mix(cu[t0:t0+m],seg,q,ARM['_r']);cu[t0:t0+m]=mix(cu[t0:t0+m],seg,q*.85,HEADS);sips.append(at)
    fingers(cu,'_r','cup');O['Cup']=dict(name='23_13 over 113_21',L=cu,p=p,sips=sips)
    # -- a broom whose stick stays below the face
    for k in('Sweep_1','Sweep_2','Sweep_4','Mop_1'):
        c=dict(R[k]);T,_=g.pose(c['L'],c['p']);hd=T[:,IX['head'],2]
        for s in('_l','_r'):
            z=T[:,IX['hand'+s],2];over=np.maximum(z-(hd-30),0);over=gf(over,3,mode='wrap')
            if over.max()>1:c['L']=armto(c['L'],c['p'],s,T[:,IX['hand'+s]]-over[:,None]*[0,0,1.]);print(k,s,'hand lowered by up to',round(over.max()))
            fingers(c['L'],s,'fist')
        O[k]=c
    for k,c in R.items():
        if k not in O and k not in('Tell_7','Rope','Laugh','Sweep_3'):O[k]=c
    for k,c in O.items():
        c['m']=measure(g,c['L'],c['p']) if c.get('dist') is None and k not in('Box_Lift','Box_Set') else None
        if k[:4] in('Ring','Box_','Cup'):print(k,c['name'],round(len(c['L'])/30,1),{q:round(float(c[q]),2) for q in('Grip','Up','Down','Ahead','low','dist') if c.get(q) is not None},{a:np.round(b,0) for a,b in (c['m'] or {}).items()},[round(x/30,1) for x in c.get('marks',[])])
    pickle.dump(O,open('takes.pkl','wb'))
