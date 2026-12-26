import sys,numpy as np
from PIL import Image
out=[]
for f in sys.argv[2:]:
    h=np.fromfile(f,'<f4').reshape(800,800); s=1.; gy,gx=np.gradient(h,s); v=np.dstack([-gx,-gy,np.ones_like(h)]); v/=np.linalg.norm(v,axis=2,keepdims=True); l=np.array([-.6,.5,.62]); l/=np.linalg.norm(l)
    c=(np.clip(v@l,0,1)*235+15)[::-1]; out.append(Image.fromarray(c.astype('u1')))
    # steps: second difference far above the neighbours'
    for name,d in (("east",np.diff(h,axis=1)),("north",np.diff(h,axis=0))):
        a=np.abs(d); m=np.sort(a.ravel())[::-1]; print(f, name, 'largest steps over 1 m', np.round(m[[0,20,100,400,2000]],2))
W=Image.new('L',(800*len(out),800))
for i,o in enumerate(out): W.paste(o,(800*i,0))
W.save(sys.argv[1],quality=90)
