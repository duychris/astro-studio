"""Bước 1: căn sáu tấm d600alc theo sao -> al.npy
Mã thử nghiệm, không nằm trong app: đường dẫn ghi cứng, chạy với <thư mục tạm>. Xem tach-cay.md."""
import sys,glob,time,numpy as np,cv2; sys.path.insert(0,'.'); S=sys.argv[1]
from astrostudio import raw,lens
from astrostudio.stages_milkyway import load_fits_rgb
from concurrent.futures import ThreadPoolExecutor
R='C:/Users/admin/Pictures/AstroStudio/d600alc/cache/'
ref=load_fits_rgb(R+'01_combine/combined.fits').astype(np.float32); H,W=ref.shape[:2]; print(ref.shape)
g=lambda a:cv2.GaussianBlur(a[...,1],(0,0),1.2)
def pts(a,n=2500):
    x=g(a); b=x-cv2.blur(x,(41,41)); pk=(b==cv2.dilate(b,np.ones((9,9))))&(b>0); pk[:30]=pk[-30:]=0; pk[:,:30]=pk[:,-30:]=0; pk[int(.62*H):]=0
    y,x_=np.nonzero(pk); o=np.argsort(b[y,x_])[::-1][:n]; y,x_=y[o],x_[o]; P=[]
    for i,j in zip(y,x_):
        w=np.clip(b[i-3:i+4,j-3:j+4],0,None); s=w.sum(); yy,xx=np.mgrid[-3:4,-3:4]; P.append((j+(w*xx).sum()/s,i+(w*yy).sum()/s))
    return np.array(P,np.float32)
pr=pts(ref); from scipy.spatial import cKDTree; T=cKDTree(pr)
def one(f):
    r=raw.read(f); a=r[0].astype(np.float32); pat=np.array(r[1])
    if a.ndim==2:
        code={(0,1,1,2):cv2.COLOR_BayerRGGB2RGB_EA,(2,1,1,0):cv2.COLOR_BayerBGGR2RGB_EA,(1,0,2,1):cv2.COLOR_BayerGRBG2RGB_EA,(1,2,0,1):cv2.COLOR_BayerGBRG2RGB_EA}[tuple(int(min(v,2) if v!=3 else 1) for v in pat[:2,:2].ravel())]
        a=cv2.cvtColor(r[0],code).astype(np.float32)/15237
    best=None
    for k in(1,3):
        b=np.ascontiguousarray(np.rot90(a,k)); p=pts(b)
        d=(pr[:400,None]-p[None,:400]).reshape(-1,2); d=d[(abs(d)<90).all(1)]; h,xe,ye=np.histogram2d(d[:,0],d[:,1],bins=60,range=[[-90,90]]*2); i,j=np.unravel_index(h.argmax(),h.shape)
        if best is None or h.max()>best[0]: best=(h.max(),k,b,p,np.array([xe[i]+1.5,ye[j]+1.5]))
    _,k,b,p,sh=best; M=np.array([[1,0,sh[0]],[0,1,sh[1]],[0,0,1]],float)
    for rad in(8,5,3,2):
        q=cv2.perspectiveTransform(p[None],M)[0]; d,i=T.query(q); ok=d<rad; M,_=cv2.findHomography(p[ok],pr[i[ok]],cv2.RANSAC,1.5)
    q=cv2.perspectiveTransform(p[None],M)[0]; d,_=T.query(q); return b,M,k,best[0],sh,(d<2).sum(),np.median(d[d<2])
t=time.time(); F=sorted(glob.glob('C:/Users/admin/Downloads/d600a lc-*/d600a lc/*.NEF'))
with ThreadPoolExecutor(3) as e: Z=list(e.map(one,F))
out=np.lib.format.open_memmap(S+'/al.npy','w+',np.float32,(6,H,W,3))
for n,(f,z) in enumerate(zip(F,Z)):
    b,M,*i=z; out[n]=cv2.warpPerspective(b,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); on=out[n][500:2500:8,::8]
    print(f[-8:-4],b.shape,*i,'ti le voi stack',np.median(on/np.maximum(ref[500:2500:8,::8],1e-6),(0,1)).round(3),flush=True)
print(round(time.time()-t),'s')
