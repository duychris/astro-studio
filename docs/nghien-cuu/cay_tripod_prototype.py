"""Tripod: bóng cây thật cắm vào các tấm D4, có đáp án để đo (cần M.npy của bước 2)
Mã thử nghiệm, không nằm trong app: đường dẫn ghi cứng, chạy với <thư mục tạm>. Xem tach-cay.md."""
import sys,glob,time,numpy as np,cv2; sys.path.insert(0,'.'); S=sys.argv[1]; t0=time.time()
from astrostudio import raw,camera; from concurrent.futures import ThreadPoolExecutor; from scipy.spatial import cKDTree
F=sorted(glob.glob('C:/Users/admin/Pictures/AstroStudio/portal-0.3.8/anh/Ngan_Ha_D4/lights/*.NEF'))[::2]
sm=lambda x,s:cv2.GaussianBlur(x,(0,0),s); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def rd(f):
    a,c=raw.read(f); a=a.astype(np.float32); bk=camera.raw_black(f) or 0; bk=float(np.mean(bk)); p={(int(c[y,x]),y,x):a[y::2,x::2] for y in(0,1) for x in(0,1)}
    g=[v for k,v in p.items() if k[0]==1]; r=[v for k,v in p.items() if k[0]==0][0]; b=[v for k,v in p.items() if k[0]==2][0]; return (np.stack([r,(g[0]+g[1])/2,b],2)-bk)/15000
with ThreadPoolExecutor(5) as e: I=list(e.map(rd,F))
H,W=I[0].shape[:2]; print(I[0].shape,len(I),camera.read_exif(F[0]).get('exposure'),camera.read_exif(F[0])['date'],camera.read_exif(F[-1])['date'],round(time.time()-t0),'s')
# bong cay that (tach tu tam 7032) dung yen giua troi
M=np.load(S+'/M.npy',mmap_mode='r'); hh,ww=M.shape; tr=np.array(M[int(.44*hh):int(.685*hh),int(.03*ww):int(.40*ww)]); h=int(.62*H); tr=cv2.resize(tr,(int(h*tr.shape[1]/tr.shape[0]),h),interpolation=cv2.INTER_AREA); 
Tt=np.ones((H,W),np.float32); x=int(.42*W); y=int(.02*H); Tt[y:y+h,x:x+tr.shape[1]]=np.clip(tr,0,1); e_=np.zeros_like(Tt); e_[y+12:y+h,x+12:x+tr.shape[1]-12]=1; e_=sm(e_,5); Tt=1-(1-Tt)*e_
bark=np.array([.0009,.0008,.0004],np.float32); J=[i*Tt[...,None]+bark*(1-Tt[...,None]) for i in I]
def pts(a,n=1200):
    g=sm(a[...,1],1.); b=g-cv2.blur(g,(31,31)); pk=(b==cv2.dilate(b,np.ones((7,7))))&(b>0); pk[:20]=pk[-20:]=0; pk[:,:20]=pk[:,-20:]=0; pk[int(.5*H):]=0; yy,xx=np.nonzero(pk); o=np.argsort(b[yy,xx])[::-1][:n]; P=[]
    for i,j in zip(yy[o],xx[o]): w=np.clip(b[i-2:i+3,j-2:j+3],0,None); q=w.sum(); v,u=np.mgrid[-2:3,-2:3]; P.append((j+(w*u).sum()/q,i+(w*v).sum()/q))
    return np.array(P,np.float32)
ref=len(I)//2; L=[pts(i) for i in I]; Ms={ref:np.eye(3)}
for rng in(range(ref+1,len(I)),range(ref-1,-1,-1)):
    G=np.eye(3)
    for i in rng:
        for rad in(8,4,2):
            q=cv2.perspectiveTransform(L[i][None],G)[0]; d,j=cKDTree(L[ref]).query(q); ok=d<rad; G,_=cv2.findHomography(L[i][ok],L[ref][j[ok]],cv2.RANSAC,1.5)
        Ms[i]=G.copy()
c=np.array([[[W/2,H/3]]],np.float32); d=[cv2.perspectiveTransform(c,Ms[i])[0,0] for i in(0,len(I)-1)]; print('sao troi',np.linalg.norm(d[0]-d[1]).round(1),'px (nua co)')
wp=lambda a,i:cv2.warpPerspective(a,Ms[i],(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def stack(A,w=None):
    B=np.stack([wp(a,i) for i,a in enumerate(A)]); 
    if w is None: md=np.median(B,0); s=1.48*np.median(np.abs(B-md),0)+1e-6; k=(np.abs(B-md)<3.6*s).all(-1,keepdims=True).astype(np.float32); return (B*k).sum(0)/np.maximum(k.sum(0),1)
    V=np.stack([wp(v,i) for i,v in enumerate(w)])[...,None]; return (B*V).sum(0)/np.maximum(V.sum(0),1e-3)
truth_sky=stack(I); truth=truth_sky*Tt[...,None]+bark*(1-Tt[...,None])
land=np.mean(J,0); sky=stack(J)
# app: ca vung to lay tu ban khong can sao
paint=cv2.dilate((Tt<.6).astype(np.uint8),cv2.getStructuringElement(2,(31,31))); paint=1-sm(cv2.morphologyEx(paint,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(41,41))).astype(np.float32),4)[...,None]
app=sky*paint+land*(1-paint)
# moi: bong cay tu ban dung yen, troi sach tu cac tam can sao, moi tam chi tinh cho khong bi che
l=land.mean(2); bare=cv2.morphologyEx(cv2.medianBlur(l,5),cv2.MORPH_OPEN,cv2.getStructuringElement(2,(5,5))) ; lv=sm(cv2.morphologyEx(sm(bare,1.5),cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(61,61))),8)
near=sm(cv2.dilate((paint[...,0]<.5).astype(np.uint8),np.ones((15,15))).astype(np.float32),5)
soft=np.minimum(sm(l,.6),sm(cv2.medianBlur(l,5),.6)*1.03); T=np.clip(soft/lv/.985,0,1); T=T*near+1-near
Q=np.maximum(T,.35)[...,None]; clean=stack([j/Q for j in J],[(T*ss(T,.35,.6))**2+1e-4]*len(J)); k_=ss(T,.12,.3)[...,None]; new=clean*T[...,None]*k_+land*(1-k_)
z=(near>.5); lum=lambda a:a.mean(2); base=np.median(lum(truth_sky)[z])
for n,a in(('stack theo sao',sky),('app hien nay',app),('cach moi',new)):
    e=lum(a)-lum(truth); print(n,'| sai so TB trong vung cay %.1f %% muc troi'%(100*np.abs(sm(e,1))[z].mean()/base),'| mau R/G lech %.3f'%abs(np.median((a[...,0]/a[...,1])[z&(Tt>.97)])/np.median((truth[...,0]/truth[...,1])[z&(Tt>.97)])-1))
print('T lech',(T-Tt)[z].mean().round(3)); print('T sai so',np.abs(T-Tt)[z].mean().round(3),round(time.time()-t0),'s')
s=np.s_[y:y+h+20,x-20:x+tr.shape[1]+20]
def show(a,n): v=np.arcsinh(np.clip(a[s],0,None)/(.3*base))/np.arcsinh(12); v=cv2.resize((np.clip(v,0,1)[...,::-1]*255).astype(np.uint8),(760,int(760*v.shape[0]/v.shape[1])),interpolation=cv2.INTER_CUBIC); cv2.putText(v,n,(10,35),0,1,(0,255,255),2); return v
cv2.imwrite(S+'/w.jpg',np.vstack([np.hstack([show(truth,'dap an'),show(app,'app hien nay')]),np.hstack([show(new,'cach moi'),show(sky,'stack theo sao')])]))
