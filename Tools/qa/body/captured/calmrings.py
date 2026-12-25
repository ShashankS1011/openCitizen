"""Waits as people wait: on one leg for a good while, one shift of weight, then on the other. Out of 100STYLE's standing takes and CMU's calm ones."""
from stand import *
import six,pickle,sys
from six import fingers
from restless import act,g
def piece(src,a,b,look=0.):
    """A stretch of one take, as it is: soles held, hands at rest, facing ahead."""
    t=Take(g,src,a,b,knee=5,**(dict(data=load(src)) if src[0].isalpha() else {}));L,p=t.L.copy(),t.p.copy()
    if src[0].isalpha():L=upright(L)   # (their cap sat tilted: 20 degrees down in every take of theirs)
    T,_=g.pose(L,p);c=(T[:,IX['foot_l'],:2]+T[:,IX['foot_r'],:2]).mean(0)/2;p=p-[c[0],c[1],0]
    for s in('_l','_r'):fingers(L,s,'rest')
    return L,p
def tell(L,p):
    T,_=g.pose(L,p);l,r,P=T[:,IX['foot_l'],:2],T[:,IX['foot_r'],:2],T[:,0,:2];d=r-l;on=((P-l)*d).sum(1)/np.maximum((d*d).sum(1),1);a=act(L,p);up=a['foot']>14;st=~(up|(a['hand']>25)|(a['hip']>14));e=np.flatnonzero(np.diff(np.r_[0,st.astype(int),0]))
    return f"{len(L)/30:5.1f} s, on {on.min():.2f}..{on.mean():.2f}..{on.max():.2f}, steps/min {np.sum(np.diff(up.astype(int))==1)*1800/len(L):4.1f}, foot {100*up.mean():3.0f}%, still {100*st.mean():3.0f}%, longest {max((z-y for y,z in zip(e[::2],e[1::2])),default=0)/30:4.1f} s, yaw {np.ptp(a['yaw']):3.0f}, lean {a['lean'].max():3.0f}"
P={ # name: take, from, to
 'neutral':('Neutral',6,24),'side':('ArmsBySide',5,22),'limpr':('LimpRight',5,21),'limpl':('LimpLeft',7,23),'drag':('DragLeftLeg',8,24),'together':('TogetherStep',6,22),'cross':('CrossOver',7,22),'big':('BigSteps',7,22),'march':('March',7,22),
 'slide':('SlideFeet',8,24),'skip':('Skip',5,20),'high':('HighKnees',5,20),'rushed':('Rushed',9,24),'tiptoe':('Tiptoe',6,22),'ground':('StartStop',9,23),'chin':('Strutting',12,27),'kick':('Kick',7,23),'flick':('FlickLegs',7,23),
 'dragr':('DragRightLeg',9,26),'lhop':('LeftHop',5,20),'rhop':('RightHop',6,21),'angry':('Angry',7,23),'depr':('Depressed',12,28),'pigeon':('PigeonToed',9,25),'cmu113':('113_21',.2,11.2),'cmu139':('139_02',0,8),'cmu82':('82_08',1,9),'cmu18':('18_08',1.2,9.4),'cmu111':('111_28',6,13)}
# (No beat: rests from 7 to 29 s, no two rings alike. One of the long ones is what others would have shifted twice in.)
RINGS=((('dragr',9.5,26),('limpr',6,14)),(('rushed',8,18.5),('neutral',5,28),('-dragr',10,20)),(('slide',5.6,29),('side',7,16)),(('limpl',7.8,23.6),('cross',10,17)),
 (('drag',9,19),('-flick',5.6,27.6)),(('-kick',8,19),('together',7,26.6),('cmu82',1,9)),(('march',8,17),('-pigeon',8,37),('dragr',9.5,21)),(('big',8,17),('cmu18',1.2,9.4),('kick',5.6,29)))
if __name__=='__main__':
    O=pickle.load(open('takes.pkl','rb'));Q={}
    def part(k):
        L,p=piece(P[k[0].lstrip('-')][0],k[1],k[2])
        return mirror(g,L,p) if k[0][0]=='-' else (L,p)
    for i,r in enumerate(RINGS,1):
        L,p,m=chain(g,[part(k) for k in r],54);c=dict(name='+'.join(P[k[0].lstrip('-')][0] for k in r),L=L,p=p,cut=(0,0),marks=m);c['m']=measure(g,L,p);O[f'Ring_{i}']=c
        print(i,'shifts at',[round(x/30) for x in m],'+'.join(k[0] for k in r),tell(L,p),{a:np.round(b,0).tolist() if np.ndim(b) else round(float(b)) for a,b in c['m'].items()},flush=True)
    pickle.dump(O,open('takes.pkl','wb'))
