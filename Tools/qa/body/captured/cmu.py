"""CMU trials (BVH by B. Hahne): turns of each joint against the T-pose of frame 0, places in cm; ours: x left, y ahead, z up. 30 a second."""
import numpy as np,math,sys,re
from pathlib import Path
from scipy.ndimage import gaussian_filter1d as gf, median_filter
HERE=Path.cwd(); P3=np.array([[1.,0,0],[0,0,1],[0,1,0]]); CM=2.54/.45
def rot(a,ax):
    c,s=np.cos(a),np.sin(a);M=np.zeros(a.shape+(3,3));i,j=[(1,2),(2,0),(0,1)][ax];M[...,ax,ax]=1;M[...,i,i]=c;M[...,j,j]=c;M[...,i,j]=-s;M[...,j,i]=s;return M
def mat(q):
    x,y,z,w=np.moveaxis(q,-1,0);return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
def quat(a):
    from scipy.spatial.transform import Rotation
    return Rotation.from_matrix(a.reshape(-1,3,3)).as_quat().reshape(a.shape[:-2]+(4,))
def load(name,raw=False):
    J=[];par=[];offs=[];st=[];n=0;ch=[]
    with open(HERE/'bvh'/f'{name}.bvh') as f:
        for l in f:
            w=l.split()
            if not w:continue
            if w[0] in('ROOT','JOINT'):J.append(w[1]);par.append(st[-1] if st else -1);st.append(len(J)-1);offs.append(None)
            elif w[0]=='End':st.append(-2)
            elif w[0]=='OFFSET' and st[-1]>=0:offs[st[-1]]=[float(x) for x in w[1:4]]
            elif w[0]=='}':st.pop()
            elif w[0]=='Frame':break
        D=np.array([l.split() for l in f if l.strip()],float)
    offs=np.array(offs)*CM;T0=D[:1];D=D[1:]
    X=median_filter(D[:,:3]*CM,size=(5,1),mode='nearest');X=gf(X,2.2,axis=0)[::4]
    r=np.radians(D[:,3:]).reshape(len(D),-1,3);R=rot(r[...,0],2)@rot(r[...,1],1)@rot(r[...,2],0);q=quat(R)
    for t in range(1,len(q)):q[t]*=np.where((q[t]*q[t-1]).sum(-1,keepdims=True)<0,-1,1)
    # a marker that jumps for a few frames is no movement: whatever turns faster than a person can (1000 degrees a second) is bridged
    for k in range(q.shape[1]):
        v=np.degrees(2*np.arccos(np.clip(np.abs((q[1:,k]*q[:-1,k]).sum(-1)),0,1)))*120;bad=np.zeros(len(q),bool)
        for t in np.flatnonzero(v>1000):bad[max(0,t-3):t+5]=True
        ok=np.flatnonzero(~bad)
        if bad.any() and len(ok)>9:
            z=q[ok,k].copy()
            for t in range(1,len(z)):z[t]*=1 if (z[t]*z[t-1]).sum()>=0 else -1
            q[:,k]=np.stack([np.interp(np.arange(len(q)),ok,z[:,c]) for c in range(4)],1)
    q=median_filter(q,size=(9,1,1),mode='nearest');hand=[k for k,n in enumerate(J) if any(x in n for x in('Hand','Finger','Thumb'))];q[:,hand]=gf(q[:,hand],3.,axis=0);q=gf(q,2.2,axis=0)[::4];q/=np.linalg.norm(q,axis=-1,keepdims=True)
    def glob(R):
        G=np.zeros_like(R)
        for k,p in enumerate(par):G[:,k]=R[:,k] if p<0 else G[:,p]@R[:,k]
        return G
    r0=np.radians(T0[:,3:]).reshape(1,-1,3);G=glob(mat(q));G0=glob(rot(r0[...,0],2)@rot(r0[...,1],1)@rot(r0[...,2],0));T=np.zeros(G.shape[:3])
    for k,p in enumerate(par):T[:,k]=X if p<0 else T[:,p]+np.einsum('nij,j->ni',G[:,p],offs[k])
    return J,T@P3.T,P3@(G@np.swapaxes(G0,-1,-2))@P3.T,par
def heading(J,G):
    v=G[:,0][:,:2,1]+G[:,J.index('Spine1')][:,:2,1];return np.unwrap(np.arctan2(-v[:,0],v[:,1]))
def rz(a):
    c,s=np.cos(a),np.sin(a);M=np.zeros(np.shape(a)+(3,3));M[...,0,0]=c;M[...,1,1]=c;M[...,0,1]=-s;M[...,1,0]=s;M[...,2,2]=1;return M
