"""grey.py out.jpg clips.pkl key ... : the clips on a clothed grey body, ten pictures a row"""
import sys;args=sys.argv[1:]
from acts import *
import pickle
from PIL import Image,ImageDraw
ARMB=[i for i,b in enumerate(BONES) if any(k in b for k in('arm','hand','thumb','index','middle','ring','pinky'))]
_f={}
def _head():
    """An egg with a nose, a jaw and dark eyes, in the head bone's own frame"""
    B=Skin('drifter_averagemale').bind[IX['head']][:3,:3];V=[];F=[];C=[];nu,nv=18,12
    for j in range(nv+1):
        for i in range(nu):
            a=2*math.pi*i/nu;b=math.pi*j/nv;x=7.6*math.sin(b)*math.sin(a);y=9.6*math.sin(b)*math.cos(a);z=11.8*math.cos(b)
            if z<0:x*=1+z*.022;y*=1+z*.006
            V.append([x,y+2.2,z+9.])
    for j in range(nv):
        for i in range(nu):
            p,q,r,t=j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i;m=np.mean([V[k] for k in(p,q,r,t)],0);hair=m[2]>14.5 or(m[1]<1.5 and m[2]>4);c=(92,74,62) if hair else (214,176,150)
            F+=[[p,t,q],[q,t,r]];C+=[c,c]
    def blob(o,r,c):
        k=len(V);V.extend([[o[0]-r[0],o[1],o[2]],[o[0]+r[0],o[1],o[2]],[o[0],o[1]+r[1],o[2]-r[2]*.4],[o[0],o[1],o[2]+r[2]],[o[0],o[1],o[2]-r[2]*.6]]);F.extend([[k,k+3,k+2],[k+3,k+1,k+2],[k,k+2,k+4],[k+2,k+1,k+4]]);C.extend([c]*4)
    blob((0,11.2,8.),(1.7,2.8,4.),(196,150,124))
    for x in(-3.1,3.1):blob((x,10.6,10.6),(1.5,.7,.9),(40,36,40))
    # neck
    k=len(V)
    for z,r in((-9.,6.2),(2.,5.6)):
        for i in range(12):a=2*math.pi*i/12;V.append([r*math.sin(a),r*math.cos(a)-(.5 if z>0 else 2.),z])
    for i in range(12):j=(i+1)%12;F+=[[k+i,k+j,k+12+i],[k+j,k+12+j,k+12+i]];C+=[(204,166,140)]*2
    return np.array(V)@B,np.array(F),C
HEAD0,HF,HC=_head()
def view(skin,T,W,az,w=190,h=340,s=1.78,zc=90,held=(),at=(0,0)):
    """held: (corners, triangles, colour) of things, in the body's own space"""
    k=id(skin)
    if k not in _f:arm=np.isin(skin.o[skin.f[:,0],0],ARMB);_f[k]=np.where(arm[:,None],(214,176,150),(150,164,186))
    Vs=[skin.pose(T,W),HEAD0@W[IX['head']].T+T[IX['head']]];Fs=[skin.f,HF+len(Vs[0])];Cs=[_f[k],np.array(HC)];n0=len(Vs[0])+len(HEAD0)
    for v,f,c in held:Vs.append(v);Fs.append(np.asarray(f)+n0);Cs.append(np.repeat([c],len(f),0));n0+=len(v)
    return raster(np.concatenate(Vs)-[at[0],at[1],0],np.concatenate(Fs),np.concatenate(Cs),az,w,h,s,zc)
def raster(v,F,C,az,w,h,s,zc):
    c,sn=math.cos(az),math.sin(az);X=-(v[:,0]*c+v[:,1]*sn);D=-v[:,0]*sn+v[:,1]*c
    P=np.stack([w/2-X*s,h/2-(v[:,2]-zc)*s],1);A=v[F];n=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
    nd=np.abs(-n[:,0]*sn+n[:,1]*c);side=-(n[:,0]*c+n[:,1]*sn);l=np.clip(.42+.38*nd+.2*np.abs(n[:,2])+.1*np.abs(side)*0,.12,1);o=np.argsort(D[F].mean(1))
    im=Image.new('RGB',(w,h),(222,225,229));d=ImageDraw.Draw(im);d.rectangle([0,h/2+zc*s,w,h],fill=(200,202,205));Q=P[F].reshape(-1,6);K=np.minimum(C*l[:,None],255).astype(int)
    m=(Q[:,0::2].max(1)>0)&(Q[:,0::2].min(1)<w)
    for t in o:
        if m[t]:d.polygon(Q[t].tolist(),fill=tuple(K[t].tolist()))
    return im
view.sg=1
if __name__=='__main__':
    import film;out,pk,*keys=args;R=pickle.load(open(pk,'rb'));g=ClipRig();sk=Skin('drifter_averagemale');f=Fit(sk);k=f.k.bind[0][2,3]/93.6;rows=[]
    for q in keys:
        q,*ab=q.split(':');c=R[q];a,b=(int(float(x)*30) for x in ab) if ab else (0,len(c['L']));T,W=film.onto('drifter_averagemale',c);r=Image.new('RGB',(190*10,340))
        for i in range(10):
            t=min(len(T)-1,a+int((i+.5)*(b-a)/10));im=view(sk,T[t],W[t],math.radians(28));ImageDraw.Draw(im).text((4,326),f'{t/30:.1f}',fill=(90,0,0));r.paste(im,(190*i,0))
        ImageDraw.Draw(r).text((4,4),f"{q} {(b-a)/30:.0f}s",fill=(160,0,0));rows.append(r)
    im=Image.new('RGB',(1900,340*len(rows)))
    for i,r in enumerate(rows):im.paste(r,(0,340*i))
    im.save(out,quality=85)
