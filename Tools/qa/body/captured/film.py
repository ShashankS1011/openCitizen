"""film.py <act> <folder>: today's act left, the captured one right, the same person, things in their hands"""
import sys;args=sys.argv[1:];sys.argv=['x']
from grey import *
from scan import rows
import multiprocessing as mp
SRC=ROOT/'Saved/AgentWork/desk'
def tape(path,who,a,b,late=True):
    """That person's drawn bodies between two frames, 30 a second, upright on their own place."""
    t,Ts,Ws,labs=[],[],[],[]
    for f,tm,w,g,lab,B,p,ins in rows(SRC/path):
        if w!=who or f<a or f>b:continue
        x=np.frombuffer(B[p+ins+(1100 if late else 0):p+ins+(2200 if late else 1100)],np.dtype([('t','<f4',3),('q','<i2',4)]));t.append(tm);Ts.append(x['t'].astype(float));z=x['q']/32767.;Ws.append(q2m(z/np.linalg.norm(z,axis=1,keepdims=True)));labs.append(lab.split('|')[0])
    t=np.array(t)-t[0];Ts,Ws=np.array(Ts),np.array(Ws);n=int(t[-1]*30);i=np.clip(np.searchsorted(t,np.arange(n)/30.),1,len(t)-1);u=np.clip((np.arange(n)/30.-t[i-1])/np.maximum(t[i]-t[i-1],1e-3),0,1);T=Ts[i-1]*(1-u)[:,None,None]+Ts[i]*u[:,None,None];return T,slerp(Ws[i-1],Ws[i],np.repeat(u[:,None,None],55,1)),[labs[k] for k in i]
def box3(c,ax,half,col):
    V=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)])*half@ax.T+c;F=[(0,1,3),(0,3,2),(4,7,5),(4,6,7),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)];return V,F,col
def rod(a,b,r,col,r2=None,n=8):
    a,b=np.asarray(a,float),np.asarray(b,float);u=(b-a)/np.linalg.norm(b-a);x=np.cross(u,[0,0,1.] if abs(u[2])<.9 else [1.,0,0]);x/=np.linalg.norm(x);y=np.cross(u,x);r2=r if r2 is None else r2
    V=[o+k*(math.cos(q)*x+math.sin(q)*y) for o,k in((a,r),(b,r2)) for q in np.arange(n)*2*math.pi/n];F=[t for i in range(n) for t in((i,(i+1)%n,n+i),((i+1)%n,n+(i+1)%n,n+i))]+[(0,i,i+1) for i in range(1,n-1)]+[(n,n+i,n+i+1) for i in range(1,n-1)];return np.array(V),F,col
def palm(T,W,s):
    k,m,i,p=(T[IX[b+s]] for b in('hand','middle_01','index_01','pinky_01'));a=(m-k);a/=np.linalg.norm(a);side=i-p;side/=np.linalg.norm(side);n=np.cross(a,side)*(1 if s=='_l' else -1);return (k+m)/2+a*2,a,side,n
def cup(T,W,s,size=1.):
    c,a,side,n=palm(T,W,s);n=n if n@(T[IX['spine_05']]-c)>-1e9 else -n;m=(T[IX['middle_02'+s]]+T[IX['thumb_03'+s]])/2;up=side*(1 if side[2]>0 else 1);return [rod(m-up*4.5*size,m+up*5.5*size,3.2*size,(196,92,60),3.9*size)]
def frame(j):
    sk,T,W,held,L,out,cap,az,at=j;im=Image.new('RGB',(840,600),(222,225,229))
    for k in(0,1):
        v=view(sk,T[k],W[k],az,420,600,2.9,92,held[k],at[k]);ImageDraw.Draw(v).text((10,8),cap[k],fill=(90,20,10));im.paste(v,(420*k,0))
    ImageDraw.Draw(im).line([(420,0),(420,600)],fill=(120,120,120));im.save(out,quality=88)
def film(folder,skin,left,right,cap,holds=(lambda T,W,t:[],)*2,az=28,sec=20,fps=15,only=None,follow=True):
    import os;os.makedirs(folder,exist_ok=True);sk=Skin(skin);J=[]
    at=[]
    for T,_ in(left,right):
        c=gf(T[:,0,:2],25,axis=0,mode='nearest') if follow else np.repeat(np.median(T[:,0,:2],0)[None],len(T),0);at.append(c)
    n=int(min(sec*30,len(left[0]),len(right[0])))if only is None else None
    for i,t in enumerate(range(0,n,30//fps)) if only is None else enumerate(only):
        tt=[min(t,len(left[0])-1),min(t,len(right[0])-1)];J.append((sk,[left[0][tt[0]],right[0][tt[1]]],[left[1][tt[0]],right[1][tt[1]]],[holds[0](left[0][tt[0]],left[1][tt[0]],tt[0]),holds[1](right[0][tt[1]],right[1][tt[1]],tt[1])],None,f'{folder}/{i:04d}.jpg',cap,math.radians(az),[at[0][tt[0]],at[1][tt[1]]]))
    with mp.get_context('fork').Pool(6) as p:p.map(frame,J,chunksize=4)
    return len(J)
def onto(skin,c,times=1):
    """A clip on that person: their own bone lengths, hips by their legs."""
    sk=Skin(skin);f=Fit(sk);g=ClipRig();f.leg=np.linalg.norm(f.t[IX['calf_l']])+np.linalg.norm(f.t[IX['foot_l']]);L=np.concatenate([c['L']]*times);p=np.concatenate([c['p']]*times)*f.leg/g.leg;T,W=f.pose(L,p)
    z=[min(T[t,IX['foot'+s],2]+(W[t,IX['foot'+s]]@(f.k.bind[IX['foot'+s]][:3,:3].T@np.array([0,-6.,-f.k.bind[IX['foot'+s]][2,3]])))[2] for s in('_l','_r')) for t in range(0,len(T),4)];T[...,2]-=np.median(z) if c.get("dist") is None else np.percentile(z,20);return T,W
def sheet(folder,out,n=10,w=300):
    from pathlib import Path as Q;F=sorted(Q(folder).glob('*.jpg'));F=[F[int(i*len(F)/n)] for i in range(n)];I=[Image.open(f).resize((w,w*600//840)) for f in F];r=(n+4)//5;im=Image.new('RGB',(w*5,I[0].height*r))
    for i,x in enumerate(I):im.paste(x,(w*(i%5),x.height*(i//5)))
    im.save(out,quality=85)
