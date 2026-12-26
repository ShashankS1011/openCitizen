"""What stands on the skyline of real country: the highest thing seen round about from random places (eye 1.7 m, 60 m to 15 km off), from the 3DEP elevation of the USGS (public domain).
The same measure as more/skyline.cpp. The curve of the globe is taken as that of our worlds (--radius, m), so that the two compare."""
import io, math, sys, urllib.request
import numpy as np
from PIL import Image
P={"Flint Hills":(38.44,-96.56),"Dakota moraine":(47.12,-99.23),"Vermont lowland":(44.10,-73.22),"Driftless Wisconsin":(43.55,-90.85),"Ozarks":(37.20,-91.30),"Piedmont":(35.75,-80.10),
"Iowa till plain":(42.10,-93.60),"Palouse":(46.85,-117.20),"Hill Country Texas":(30.20,-99.30),"Wyoming basin":(42.65,-108.20),"Nevada basin":(39.55,-117.10),"Kansas high plain":(38.60,-101.30),
"Sonora":(32.25,-112.85),"Mojave":(35.15,-115.55),"Utah plateau":(38.55,-111.00)}
R=float(sys.argv[1]) if len(sys.argv)>1 else 640000.
rng=np.random.default_rng(4); rows=[]
for name,(lat,lon) in P.items():
    half=20000; dy=half/111320.; dx=dy/math.cos(math.radians(lat)); n=2000; cell=2*half/n
    u=f"https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?bbox={lon-dx},{lat-dy},{lon+dx},{lat+dy}&bboxSR=4326&imageSR=4326&size={n},{n}&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&f=image"
    try: h=np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"terrain-stats"}),timeout=120).read()))).astype(float)
    except Exception as e: print(name,"no data",str(e)[:80]); continue
    h[h<-1000]=np.nan; gy,gx=np.gradient(h,cell); tops=[]; shares=[]; rough=[]
    x=60*1.09**np.arange(65); x=x[x<15000]
    for _ in range(4000):
        if len(tops)>=300: break
        i,j=rng.integers(800,1200,2)
        if not np.isfinite(h[i,j]) or math.hypot(gx[i,j],gy[i,j])>.16: continue
        line=[]
        for b in np.arange(48)*2*math.pi/48:
            a=np.clip((i+np.sin(b)*x/cell).round().astype(int),0,n-1); c=np.clip((j+np.cos(b)*x/cell).round().astype(int),0,n-1)
            line.append(np.nanmax((h[a,c]-h[i,j]-1.7-x*x/(2*R))/x))
        l=np.degrees(np.arctan(line)); tops.append(max(0,l.max())); shares.append((l>1.5).mean()); rough.append(l.std())
    t=np.array(tops); s=np.array(shares)
    print("%-22s over 1.5 deg somewhere %3.0f %%, over a sixth of the round %3.0f %%; highest %.1f (%.1f..%.1f); spread along the line %.2f"%(name,100*(t>1.5).mean(),100*(s>1/6).mean(),np.median(t),np.percentile(t,10),np.percentile(t,90),np.median(rough)),flush=True)
