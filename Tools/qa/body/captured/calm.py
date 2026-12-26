"""The man who was recorded waiting rolled his neck on his shoulders now and then. In a loop many people share that comes round far too often: over such a passage
the head goes on from how it was tilted before it to how it is after it, and only its turning stays as captured."""
from join import *
from scipy.spatial.transform import Rotation as Rt
from scipy.ndimage import gaussian_filter1d
NECK=('neck_01','neck_02','head')
def relative(L):return Rt.from_matrix(L[:,IX[NECK[0]]]@L[:,IX[NECK[1]]]@L[:,IX[NECK[2]]])
def split(r):
    """A turn about the bone's own length (X), and the tilt that is left."""
    q=r.as_quat();t=q*[1,0,0,1];t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-9);t=Rt.from_quat(t);return r*t.inv(),t
def rolls(L,ref,side=15.,up=26.,grow=16):
    v=(ref.inv()*relative(L)).as_rotvec(degrees=True);bad=(abs(v[:,1])>side)|(v[:,2]<-up)
    for _ in range(grow):bad=bad|np.r_[bad[1:],False]|np.r_[False,bad[:-1]]
    e=np.flatnonzero(np.diff(np.r_[0,bad.astype(int),0]));return list(zip(e[::2],e[1::2]))
def calm(L,ref):
    runs=rolls(L,ref);n=len(L);L=L.copy()
    if not runs:return L,runs
    for b in NECK:
        q=Rt.from_matrix(L[:,IX[b]]);m=ref_of[b];tilt,turn=split(m.inv()*q);v=tilt.as_rotvec();ok=np.ones(n,bool)
        for a,z in runs:ok[a:z]=False
        t=np.arange(n);w=np.stack([np.interp(t,t[ok],v[ok,i]) for i in range(3)],1);w=gaussian_filter1d(w,6,axis=0,mode='nearest')
        s=gaussian_filter1d((~ok).astype(float),5,mode='nearest')[:,None];s=np.clip(s*1.0,0,1)
        L[:,IX[b]]=(m*Rt.from_rotvec(v*(1-s)+w*s)*turn).as_matrix()
    return L,runs
ref_of={}
def calm_all(R):
    K=[k for k in R if k.startswith('Wait_')];ref=Rt.concatenate([relative(R[k]['L'])[::10] for k in K]).mean()
    for b in NECK:ref_of[b]=Rt.concatenate([Rt.from_matrix(R[k]['L'][::10,IX[b]]) for k in K]).mean()
    for k in sorted(K):
        was=(ref.inv()*relative(R[k]['L'])).as_rotvec(degrees=True);R[k]=dict(R[k]);R[k]['L'],r=calm(R[k]['L'],ref);now=(ref.inv()*relative(R[k]['L'])).as_rotvec(degrees=True)
        fast=lambda v:np.degrees(np.abs(np.diff(np.radians(v),axis=0)).max()*30)
        if r:print(k,'head calmed',[(round(a/30,1),round(z/30,1)) for a,z in r],'side %.0f -> %.0f, up %.0f -> %.0f, fastest %.0f -> %.0f deg/s'%(abs(was[:,1]).max(),abs(now[:,1]).max(),-was[:,2].min(),-now[:,2].min(),fast(was),fast(now)))
