"""Up and down a flight of stairs, one tread to a step: CMU trial 114_09 (up and down twice), made into a loop of two steps each way -> stairs.pkl.
Work in a folder with bvh/114_09.bvh and bodyclips.bin (README.md). The feet are put on even treads; how the body goes over them is the captured way.
stairs.py [run rise]"""
from acts import *
import pickle
KNEE=14.;RUN,RISE=(float(x) for x in (sys.argv[1:3] if len(sys.argv)>2 else (34.,16.)))
def held(T,J,x):
    """Where the ball of a foot stands: (first, last frame), short gaps closed."""
    b=gf(T[:,J.index(x+'ToeBase')],1.,axis=0);v=np.linalg.norm(np.gradient(b,axis=0),axis=1)*30;return [(a,e) for a,e in runs(v<20,6)]
def flight(g,name,first,second,B=9):
    """first, second: about when the same foot comes down two treads apart."""
    J,T,G,par=cmu.load(name);leg=np.linalg.norm(T[0,J.index('LeftUpLeg')]-T[0,J.index('LeftLeg')])+np.linalg.norm(T[0,J.index('LeftLeg')]-T[0,J.index('LeftFoot')]);k=g.leg/leg
    S={x:held(T,J,x) for x in('Left','Right')};near=lambda x,t:min(S[x],key=lambda r:abs(r[0]-t))
    lead='Left' if abs(near('Left',first)[0]-first)<abs(near('Right',first)[0]-first) else 'Right';other='Right' if lead=='Left' else 'Left'
    a0,a1=near(lead,first),near(lead,second);b1=next(r for r in S[other] if a0[0]<r[0]<a1[0]);b0=S[other][S[other].index(b1)-1];i,j=a0[0],a1[0]
    way=np.median(T[a1[0]:a1[1]+1,J.index(lead+'ToeBase')],0)-np.median(T[a0[0]:a0[1]+1,J.index(lead+'ToeBase')],0);up=1. if way[2]>0 else -1.
    x0,x1=i-B-6,min(len(T),j+16);R=rz(np.array(-math.atan2(-way[0],way[1])));o=np.median(T[a0[0]:a0[1]+1,J.index(lead+'ToeBase')],0)*[1,1,0];T,G=(T[x0:x1]-o)@R.T,R@G[x0:x1];n=len(T)
    g.up,g.lo=np.linalg.norm(g.t[IX['calf_l']]),np.linalg.norm(g.t[IX['foot_l']])
    L=turns(g,J,G);mid=(T[:,J.index('LeftUpLeg')]+T[:,J.index('RightUpLeg')])/2
    # our hips over our treads: the lead foot's ball stands on tread nought at y 0, the other one before and behind it
    t=np.arange(n)+x0;low=np.mean(g.low);F=[];z0=np.median(T[(t>=a0[0]+3)&(t<=a0[1]-6)][:,J.index(lead+'Foot'),2]);p=mid*k;p[:,2]=(mid[:,2]-z0)*k+g.ank;_,W=g.pose(L,p);p=p-np.einsum('nij,j->ni',W[:,0],(g.t[IX['thigh_l']]+g.t[IX['thigh_r']])/2)
    P,W=g.pose(L,p);tar={};off={}
    for x,s,st in((lead,'_'+lead[0].lower(),[(a0,0),(a1,2)]),(other,'_'+other[0].lower(),[(b0,-1),(b1,1)])):
        f,b=IX['foot'+s],IX['ball'+s];q=np.full((n,3),np.nan);Fw=W[:,f].copy();F0=g.k.bind[f][:3,:3];d0=g.k.bind[b][:3,3]-g.k.bind[f][:3,3];an=T[:,J.index(x+'Foot'),2];w=np.zeros(n);flat=np.repeat(F0[None],n,0)
        for (a,e),m in st:
            on=(t>=a)&(t<=e)
            if not on.any():continue
            at=np.median(P[on][:,b],0);q[on]=[at[0],m*RUN,low+m*up*RISE]-P[on][:,b]
            sole=on&(an-np.percentile(an[on],10)<2.6)
            if sole.sum()<3:continue
            d=np.median(P[sole][:,b]-P[sole][:,f],0);flat[on]=rz(np.array(math.atan2(d0[0],d0[1])-math.atan2(d[0],d[1])))@F0;w[sole]=1
        ok=np.flatnonzero(~np.isnan(q[:,0]));q=np.stack([np.interp(np.arange(n),ok,q[ok,c]) for c in range(3)],1);w=gf(w,1.6);Fw=np.stack([q2m(sl(m2q(Fw[None,c])[0],m2q(flat[None,c])[0],w[c])[None])[0] for c in range(n)])
        off[s]=q;tar[s]=(P[:,b]+q,Fw)
    c=gf((off['_l']+off['_r'])/2,4,axis=0,mode='nearest');p=p+c
    # as seen from somebody who climbs evenly
    s=(t-i)/(j-i);move=np.stack([0*s,s*2*RUN,s*2*up*RISE],1);cx=np.mean([np.median(tar[s_][0][:,0]) for s_ in tar]);move[:,0]=cx;p=p-move;ball={s_:(tar[s_][0]-move,tar[s_][1]) for s_ in tar}
    A=B+6;m=j-i;Lo,po=L[A:A+m].copy(),p[A:A+m].copy();lo={s_:(v[0][A:A+m].copy(),v[1][A:A+m].copy()) for s_,v in ball.items()}
    for h in range(m-B,m):
        u=(h-(m-B)+1)/(B+1);u=u*u*(3-2*u);r=A+h-m;Lo[h]=slerp(L[A+h],L[r],np.full((55,1),u));po[h]=p[A+h]*(1-u)+p[r]*u
        for s_,v in ball.items():lo[s_][0][h]=v[0][A+h]*(1-u)+v[0][r]*u;lo[s_][1][h]=q2m(sl(m2q(v[1][A+h][None])[0],m2q(v[1][r][None])[0],u)[None])[0]
    P,W=g.pose(Lo,po);want={}
    for s_,(bl,Fw) in lo.items():
        f,b=IX['foot'+s_],IX['ball'+s_];want[s_]=(bl-np.einsum('nij,j->ni',Fw,g.t[b]),Fw)
    # (the marker skeleton bends a leg that stands by 10 to 20 degrees more than the person did: the hips rise until the straightest moment is a person's)
    for _ in range(12):
        kn=[min(180-np.degrees(np.arccos(np.clip((g.up**2+g.lo**2-((P[:,IX['thigh'+s_]]-want[s_][0])**2).sum(1))/(2*g.up*g.lo),-1,1)))) for s_ in want]
        if np.mean(kn)<=KNEE:break
        po[:,2]+=.3;P,W=g.pose(Lo,po)
    short=np.zeros(m)
    for s_ in want:
        d=P[:,IX['thigh'+s_]]-want[s_][0];r=np.hypot(d[:,0],d[:,1]);short=np.maximum(short,d[:,2]-np.sqrt(np.maximum((.992*g.leg)**2-r**2,1)))
    sink=np.maximum(gf(np.maximum(short,0),2.5,mode='wrap'),0);po[:,2]-=sink;P,W=g.pose(Lo,po)
    for s_ in want:W[:,IX['foot'+s_]]=want[s_][1];Lo=ik2(g,P,W,Lo,s_,*want[s_]);P,W=g.pose(Lo,po)
    # (over their own place, as every clip of ours. Nought is the mean line of the treads, which crosses each at its middle; the ball stands 6 cm ahead of that)
    back=po[:,1].mean();po[:,1]-=back;po[:,2]-=up*RISE/RUN*(back+6.)-1.3  # (and as high as a boot stands in our walk)
    return dict(name=name,L=Lo,p=po,dist=2*RUN,sec=m/30,up=up,run=RUN,rise=RISE,cut=(i/30,j/30),sink=float(sink.max()),lead=lead,ball=-float(back))
def sl(a,b,u):
    d=float((a*b).sum());b=b if d>=0 else -b;d=min(abs(d),1.);th=math.acos(d)
    if th<1e-5:return b
    return (math.sin((1-u)*th)*a+math.sin(u*th)*b)/math.sin(th)
def told(g,c):
    """How even the loop is, how far the knees bend, and the plane its soles stand on (for SpaceGround::FGrade)."""
    L,p=c['L'],c['p'];T,W=g.pose(L,p);n=len(L);S=c['up']*c['rise']/c['run'];o=[]
    for s in('_l','_r'):
        kn=np.degrees(np.arccos(np.clip((W[:,IX['thigh'+s]][:,:,0]*W[:,IX['calf'+s]][:,:,0]).sum(1),-1,1)));f,b=T[:,IX['foot'+s]],T[:,IX['ball'+s]];v=np.gradient(b[:,1])*n/(c['dist'])  # -1 while it stands
        on=(np.abs(v+1)<.25);o.append((kn.min(),kn.max(),np.median((f[:,2]-g.ank-S*f[:,1])[on]),np.median((b[:,2]-np.mean(g.low)-S*b[:,1])[on]),on.mean(),b[:,1].argmax()/n));at=b[:,1].argmax()/n;d=(np.arange(n)/n-at)%1;o[-1]+=(np.median((b[:,1]+c['dist']*d)[on&(d<.6)]),)
    w=np.degrees(2*np.arccos(np.clip(np.abs((m2q(L)*m2q(np.roll(L,-1,0))).sum(-1)),0,1)))*30
    lean=np.degrees(np.arctan2(T[:,IX['neck_01'],1]-p[:,1],T[:,IX['neck_01'],2]-p[:,2]))
    return f"{c['name']} {'up' if c['up']>0 else 'down'} {c['sec']:.2f}s hips {p[:,2].min():.1f}..{p[:,2].max():.1f} sunk {c['sink']:.1f} lean {lean.min():.0f}..{lean.max():.0f} fastest joint {w[:,:].max():.0f} seam {w[-1].max():.0f}\n"+'\n'.join(f"   {s} knee {a:.0f}..{b:.0f}  sole over the plane: heel {h:.1f} ball {q:.1f}  stands {x:.0%}  furthest ahead at {y:.3f}  stands from there on at {z:.1f} - {c['dist']:.0f} of a cycle" for s,(a,b,h,q,x,y,z) in zip('LR',o))
def look(R,out,w=240,h=430):
    import film,grey
    from PIL import Image,ImageDraw
    sk=Skin('drifter_averagemale');rows=[]
    for name,c in R.items():
        T,W=film.onto('drifter_averagemale',c);n=len(T);row=Image.new('RGB',(w*8,h));q=Fit(sk).k.bind[0][2,3]/93.6
        for i in range(8):
            t=int(i*n/8);held=[]
            for m in range(-3,5):
                y=(c['ball']+m*c['run']-2*c['run']*t/n)*q;z=(c['up']*c['rise']/c['run']*y/q-c['up']*6.*c['rise']/c['run'])*q;a,b,x=y-23*q,y+11*q,34.;v=[[-x,a,z],[x,a,z],[x,b,z],[-x,b,z],[-x,a,z-c['rise']*q],[x,a,z-c['rise']*q],[-x,b,z-c['rise']*q],[x,b,z-c['rise']*q]]
                held.append((np.array(v,float),[[0,1,2],[0,2,3],[0,1,5],[0,5,4],[3,2,7],[3,7,6]],(150,140,120)))
            im=grey.view(sk,T[t],W[t],math.radians(78),w=w,h=h,s=2.,zc=78,held=held);ImageDraw.Draw(im).text((4,h-14),f'{name} {t/30:.2f}',fill=(90,0,0));row.paste(im,(w*i,0))
        rows.append(row)
    im=Image.new('RGB',(w*8,h*len(rows)))
    for i,x in enumerate(rows):im.paste(x,(0,h*i))
    im.save(out,quality=88)
if __name__=='__main__':
    g=ClipRig();R={}
    for name,(a,b) in {'Up_1':(133,182),'Up_2':(330,384),'Down_1':(213,262),'Down_2':(421,464)}.items():
        R[name]=c=flight(g,'114_09',a,b);print(name,told(g,c))
    pickle.dump(R,open('stairs.pkl','wb'));look(R,'stairs.jpg')
    import json;out={}
    for name,k in {'MH_Stairs_Up':'Up_2','MH_Stairs_Down':'Down_2'}.items():
        c=R[k];L=np.concatenate([c['L'],c['L'][:1]]);p=np.concatenate([c['p'],c['p'][:1]]);q=m2q(L)
        for t in range(1,len(q)):q[t]*=np.where((q[t]*q[t-1]).sum(-1,keepdims=True)<0,-1,1)
        out[name]=dict(fps=30,travel=round(c['dist'],2),pelvis=[[round(float(x),3) for x in y] for y in p],turns={b:[[round(float(x),5) for x in y] for y in (q[:1,i] if np.abs(q[:,i]-q[0,i]).max()<4e-4 else q[:,i])] for i,b in enumerate(BONES)})
    F=ROOT/'SourceAssets/captured/cmu/stairs.json';json.dump(out,open(F,'w'),separators=(',',':'));print('written',F.name,F.stat().st_size>>10,'KB')
