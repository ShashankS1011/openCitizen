"""Bumps of real ground: spread of height about the plane through 5, 25 and 100 m squares, from open 1 m lidar terrain (USGS 3DEP, public domain)."""
import io, math, sys, urllib.request
import numpy as np
from PIL import Image
P={"meadow Flint Hills":(38.4385,-96.5630),"meadow Dakota moraine":(47.1250,-99.2300),"meadow Vermont pasture":(44.1000,-73.2200),"meadow Nebraska sandhill":(42.2400,-101.2000),
"wood Harvard Forest":(42.5380,-72.1750),"wood Wisconsin":(45.9200,-89.5500),"wood Catskills":(42.0500,-74.3500),"wood Michigan":(46.2300,-86.5000),
"steppe Wyoming sage":(42.6500,-108.2000),"steppe Snake plain":(43.2500,-112.9000),"steppe Nevada":(39.5500,-117.1000),"steppe Utah":(38.6500,-112.9500),
"desert Sonora bajada":(32.2500,-112.8500),"desert Mojave Kelso":(35.1500,-115.5500),"desert Mojave fan":(35.6000,-116.2000)}
def bumps(h,cell,L):
    n=int(round(L/cell))+1
    if n<4: return np.zeros(1)
    y,x=np.mgrid[:n,:n]; A=np.stack([x.ravel(),y.ravel(),np.ones(n*n)],1); Q=np.linalg.pinv(A); out=[]
    st=max(1,n//2)
    for j in range(0,h.shape[0]-n+1,st):
        for i in range(0,h.shape[1]-n+1,st):
            w=h[j:j+n,i:i+n].ravel()
            if not np.isfinite(w).all(): continue
            c=Q@w
            if math.hypot(c[0],c[1])/cell>.21: continue
            out.append((w-A@c).std())
    return np.array(out) if out else np.zeros(1)
if __name__=="__main__":
    for name,(lat,lon) in P.items():
        half=500; dy=half/111320.; dx=dy/math.cos(math.radians(lat))
        u=f"https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?bbox={lon-dx},{lat-dy},{lon+dx},{lat+dy}&bboxSR=4326&imageSR=3857&size=1000,1000&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&f=image"
        try:
            h=np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"terrain-stats"}),timeout=90).read()))).astype(float)
        except Exception as e: print(name,"no data",str(e)[:80]); continue
        h[h<-1000]=np.nan; np.save("/tmp/lidar_"+name.replace(" ","_")+".npy",h.astype(np.float32))
        r=[]
        for L in (5,25,100):
            b=bumps(h,1.,L)*100; r.append("%3.0f m: %5.1f (%4.1f..%5.1f)"%(L,np.median(b),np.percentile(b,10),np.percentile(b,90)))
        fine=np.abs(np.diff(h,2,axis=0)); print("%-26s"%name," cm  ","  ".join(r),"  range %.0f m"%(np.nanmax(h)-np.nanmin(h)),"distinct %.3f"%(len(np.unique(h[:200,:200]))/40000),flush=True)
