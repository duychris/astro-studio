"""Bước 2: trời sạch, bóng cây của tấm nét nhất, phần trời ở mỗi điểm -> P.npy, M.npy
cay_2 <tạm> <dự án> <mask> <al.npy> <thư mục ra> [nới px] [tấm]
Mã thử nghiệm, không nằm trong app. Xem tach-cay.md."""
import sys,time,numpy as np,cv2; sys.path.insert(0,'.')
from astrostudio.stages_milkyway import load_fits_rgb,painted_sky
from concurrent.futures import ThreadPoolExecutor
R,mask,al,OUT=sys.argv[2:6]; REACH=int(sys.argv[6]) if len(sys.argv)>6 else 70; K=int(sys.argv[7]) if len(sys.argv)>7 else None; t0=time.time()
ref=load_fits_rgb(R+'/cache/01_combine/combined.fits').astype(np.float32); A=np.load(al,mmap_mode='r'); N,H,W=A.shape[:3]
m=painted_sky(R+'/'+mask,W,H,[W,H,0,0])
sm=lambda x,s:cv2.GaussianBlur(x,(0,0),s); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); el=lambda r:cv2.getStructuringElement(2,(2*r+1,)*2)
q=4
def grow(b,r): return cv2.resize(cv2.dilate(cv2.resize(b.astype(np.uint8),(W//q,b.shape[0]//q),interpolation=cv2.INTER_AREA),el(max(1,r//q))),(W,b.shape[0]),interpolation=cv2.INTER_NEAREST)
top=int(np.nonzero((m<.5).any(1))[0][0]); y0=max(0,top-REACH-150); h=H-y0; sl=np.s_[y0:]; mm=m[sl]; r=ref[sl]
near=sm(grow(mm<.5,REACH).astype(np.float32),25)
far=(m>.995)&(np.arange(H)[:,None]<max(.3*H,y0*.9)); fs=far[::8,::8]; rl=ref[::8,::8].mean(2)[fs]
gain=[float(np.median(rl/np.maximum(np.asarray(A[i,::8,::8],np.float32).mean(2)[fs],1e-6))) for i in range(N)]
small=lambda x:cv2.resize(x,(W//q,h//q),interpolation=cv2.INTER_AREA)
clearsky=small(grow(mm<.5,REACH+40).astype(np.float32))<.01
def frame(i): return np.asarray(A[i][sl],np.float32)*np.float32(gain[i])
def share(f):
    """how much of the sky comes through at each point"""
    l0=cv2.medianBlur(f.mean(2),3); Lf=sm(l0,1.2); l=small(sm(cv2.medianBlur(l0,5),2)); l=cv2.medianBlur(cv2.morphologyEx(l,cv2.MORPH_OPEN,el(3)),5)
    o=clearsky.astype(np.float32); wide=lambda s:sm(l*o,s)/np.maximum(sm(o,s),1e-4); w1=sm(o,60); sky=np.where(w1>.02,wide(60),wide(250))
    cl=cv2.morphologyEx(l,cv2.MORPH_CLOSE,el(20)); level=cv2.resize(sm(np.maximum(cl,.65*sky),4),(W,h),interpolation=cv2.INTER_LINEAR)
    calm=np.minimum(Lf,sm(cv2.medianBlur(l0,5),1.2)*1.03); T=np.clip((calm/np.maximum(level,1e-6)-.1)/(.93-.1),0,1)
    s=(T[::q,::q]>.35).astype(np.uint8); n,lab,st,_=cv2.connectedComponentsWithStats(s); on=lab==np.argmax(np.bincount(lab[:max(4,60//q)].ravel()*s[:max(4,60//q)].ravel(),minlength=n)*(np.arange(n)>0)); on=cv2.resize(cv2.dilate(on.astype(np.uint8),el(2)),(W,h),interpolation=cv2.INTER_NEAREST)>0
    T=np.where(on,T,0); T=T*near+(1-near); return np.where(T>.985,1,np.where(T<.004,0,T)).astype(np.float32),l0
with ThreadPoolExecutor(3) as e: Z=list(e.map(lambda i:share(frame(i)),range(N)))
Ts=[z[0] for z in Z]; 
# do net: canh gat cua bong cay so voi nhieu, chi quanh vung nua kin
sharp=[]
for T in Ts:
    t=sm(T,2)[::2,::2]; g=np.hypot(cv2.Sobel(t,5,1,0),cv2.Sobel(t,5,0,1)); z=(near[::2,::2]>.9); g=g[z]; sharp.append((float(np.sort(g)[-len(g)//50:].mean()),float((T[::2,::2][z]<.6).mean())))
print('gain',np.round(gain,2)); print('net, phan che',[(round(a,3),round(b,3)) for a,b in sharp])
if K is None: K=int(np.argmax([a for a,_ in sharp]))
print('lay tam',K)
f=frame(K); T=Ts[K]; clean=np.zeros_like(r)
for y in range(0,h,256):
    c=np.s_[y:y+256]; B=np.stack([np.asarray(A[i][y0+y:y0+min(y+256,h)],np.float32)*gain[i]/np.maximum(Ts[i][c],.35)[...,None] for i in range(N)]); V=np.stack([(Ts[i][c]*ss(Ts[i][c],.35,.75))**2+1e-5 for i in range(N)])[...,None]
    lv=B.mean(-1,keepdims=True); X=np.where(V>.2,lv,np.nan)
    with np.errstate(all='ignore'):
        import warnings; warnings.simplefilter('ignore'); md=np.nanmedian(X,0); sd=np.nanmedian(np.abs(X-md),0)*1.48+.02*md
    ok=np.where(np.isfinite(md)&(np.abs(lv-md)>4*sd),0.,1.); V=V*ok+1e-7; clean[c]=(B*V).sum(0)/V.sum(0)
# anh: troi sach mang sang toi cua tam K; cho kin va dat lay thang tam K
a1=sm(f.mean(2),1.); b1=np.maximum(sm(clean.mean(2),1.),1e-6); a6,b6=(sm(x.mean(2),7) for x in(f,clean)); r6=a6/np.maximum(b6,1e-6); r1=a1/b1; T6=sm(T,7); flat=1-ss(np.abs(sm(T,1.)-T6),.02,.07); ratio=np.clip(r1*(1-flat)+r6*flat,0,1.4)
keep=ss(sm(T,1),.6,.9)[...,None]; pic=clean*ratio[...,None]*keep+f*(1-keep); out=r*(1-near[...,None])+pic*near[...,None]
P=ref.copy(); P[sl]=out; M=np.ones((H,W),np.float32); M[sl]=T; np.save(OUT+'/P.npy',P); np.save(OUT+'/M.npy',M); print(round(time.time()-t0),'s; dat',(M<.5).mean().round(3))
v=np.s_[max(0,top-150)::3,::3]
show=lambda a:(np.clip(np.arcsinh(np.clip(a[v],0,None)/.012)/np.arcsinh(.45/.012),0,1)[...,::-1]*255).astype(np.uint8)
C=ref.copy(); C[sl]=clean*near[...,None]+r*(1-near[...,None]); cv2.imwrite(OUT+'/d.jpg',np.hstack([show(P),(M[v]*255).astype(np.uint8)[...,None].repeat(3,2),show(C)]))
