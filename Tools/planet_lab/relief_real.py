"""What more/relief_near.cpp tells of Arden, for real country: height range within 50, 200 and 1000 m and how steep it is, open lidar terrain (USGS 3DEP, public domain)."""
import io, math, urllib.request
import numpy as np
from PIL import Image
from lidar import P
rows={}
for name,(lat,lon) in P.items():
    half=2000; dy=half/111320.; dx=dy/math.cos(math.radians(lat))
    u=f"https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?bbox={lon-dx},{lat-dy},{lon+dx},{lat+dy}&bboxSR=4326&imageSR=4326&size=2000,2000&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&f=image"
    try: h=np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"terrain-stats"}),timeout=120).read()))).astype(float)
    except Exception as e: print(name,"no data",str(e)[:80]); continue
    h[h<-1000]=np.nan; np.save("/tmp/real_"+name.replace(" ","_")+".npy",h.astype(np.float32))
    line=[]; rng=np.random.default_rng(1); cell=2.
    for r in (50,200,1000):
        n=int(r/cell); y,x=np.mgrid[-n:n+1,-n:n+1]; ring=x*x+y*y<=n*n; got=[]; st=[]
        for _ in range(60 if r<1000 else 12):
            cx,cy=rng.integers(n,h.shape[0]-n,2); w=h[cy-n:cy+n+1,cx-n:cx+n+1]
            if not np.isfinite(w).all(): continue
            got.append(np.ptp(w[ring])); s=max(1,int(r/60/cell)); st.append(np.abs(w[:,s:]-w[:,:-s])/(s*cell))
        if not got: line.append("-"); continue
        s=np.concatenate([q.ravel() for q in st]); line.append(f"{np.median(got):5.1f} m ({100*np.median(s):.0f}%/{100*np.percentile(s,90):.0f}%)")
    print(f"{name:28s}"," ".join(line),flush=True)
