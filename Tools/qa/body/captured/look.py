"""look.py out.jpg pk az skin key[:from:to] ... : ten pictures a row, with what they hold"""
import sys;MINE=sys.argv[1:];sys.argv=['x']
from film import *
import multiprocessing as mp
def fist(T,W,s):
    c,a,side,n=palm(T,W,s);return (T[IX['middle_02'+s]]+T[IX['thumb_03'+s]]+c)/3
def broom(T,W,t):
    a,b=fist(T,W,'_l'),fist(T,W,'_r');hi,lo=(a,b) if a[2]>b[2] else (b,a);u=(lo-hi)/np.linalg.norm(lo-hi);k=min((lo[2]-4)/max(-u[2],.25),120);e=lo+u*k;z=np.array([0,0,1.]);x=np.cross(u,z);x/=max(np.linalg.norm(x),1e-6);y=np.cross(z,x)
    return [rod(hi-u*7,e,1.3,(176,140,92)),box3(e,np.stack([x,y,z],1),(16,5,3),(196,92,60))]
def mug(T,W,t):return cup(T,W,'_r')
def load(half,a,b):
    def f(T,W,t):
        if not a<=t<b:return []
        l,r=[(T[IX['hand'+s]]+T[IX['middle_01'+s]])/2 for s in('_l','_r')];x=(l-r)/np.linalg.norm(l-r);c=(l+r)/2;y=np.cross([0,0,1.],x);y/=np.linalg.norm(y);z=np.cross(x,y);return [box3(c+z*-6,np.stack([x,y,z],1),(np.linalg.norm(l-r)/2-1.5,half[1],half[2]),(150,120,86))]
    return f
def hold(k,c):
    if k[:5] in('Sweep','Mop_1','Mop_2'):return broom
    if k=='Cup':return mug
    if k[:4]=='Box_':
        n=len(c['L']);return load((22,17,15),int(c['Grip']*30) if k=='Box_Lift' else 0,int(c['Down']*30) if k=='Box_Set' else n)
    return lambda T,W,t:[]
def one(j):
    skin,k,c,az,i,w,h,s=j;T,W=onto(skin,c);T,W=T[:],W[:];t=min(i,len(T)-1);return np.asarray(view(Skin(skin),T[t],W[t],az,w,h,s,88,hold(k,c)(T[t],W[t],t),T[t,0,:2] if c.get('dist') else (0,0)))
def row(j):
    skin,key,c,az,w,h,s,m,ts=j;sk=Skin(skin);T,W=onto(skin,c);im=Image.new('RGB',(w*m,h));f=hold(key,c)
    for x,t in enumerate(ts):im.paste(view(sk,T[t],W[t],az,w,h,s,88,f(T[t],W[t],t),T[t,0,:2]*.7),(w*x,0));ImageDraw.Draw(im).text((w*x+4,h-24),f'{t/30:.1f}',fill=(130,30,20))
    ImageDraw.Draw(im).text((4,4),f"{key} {c['name']}",fill=(160,0,0));return np.asarray(im)
if __name__=='__main__':
    out,pk,az,skin,*keys=MINE;R=pickle.load(open(pk,'rb'));J=[]
    for k in keys:
        q=k.split(':');c=R[q[0]];a,b=(int(float(q[1])*30),int(float(q[2])*30)) if len(q)>2 else (0,len(c['L']));m=10;J.append((skin,q[0],c,math.radians(float(az)),190,330,1.72,m,[min(len(c['L'])-1,int(a+(i+.5)*(b-a)/m)) for i in range(m)]))
    with mp.get_context('fork').Pool(6) as p:r=p.map(row,J,chunksize=1)
    Image.fromarray(np.concatenate(r)).save(out,quality=85)
