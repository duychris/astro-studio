# Prototype, not used by the app: finds the sky / land line in one picture (see milkyway-tien-canh.md)
import sys; sys.path.insert(0,'.')
import numpy as np,cv2
from astrostudio.pano import seam
from astrostudio.widesolve import detect
WW=800
def sm(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def skyline(rgb, xy):
    """rgb linear, xy star positions in fractions of w,h. -> row (0..1 of height) per column at WW columns, crispness"""
    h,w=rgb.shape[:2]; H=int(round(h*WW/w)); a=cv2.resize(rgb,(WW,H),interpolation=cv2.INTER_AREA)
    a=a-np.percentile(a.reshape(-1,3),0.2,axis=0)*0.9; g=np.maximum(a.mean(2),1e-5).astype(np.float32)
    g=cv2.medianBlur(g,5); L=np.log(g+0.02*np.median(g)); 
    pt=(xy*[WW,H]).astype(int); pt=pt[(pt[:,0]>=0)&(pt[:,0]<WW)&(pt[:,1]>=0)&(pt[:,1]<H)]
    st=np.zeros((H,WW),np.float32); st[pt[:,1],pt[:,0]]=1
    den=cv2.GaussianBlur(st,(0,0),WW*.02); top=np.percentile(den[:H//2],50)+1e-9 if den[:H//2].any() else 1
    star=np.clip(den/top,0,1)
    k=H/100; cols=np.arange(WW); rows=np.arange(H)[:,None]
    up_=lambda r:cv2.blur(L,(7,r))
    e=np.zeros_like(L); b=np.zeros_like(L)
    for r in (2,5,12):
        u=np.roll(up_(r),r//2+1,0); d=np.roll(up_(r),-(r//2+1),0); s=u-d; s[:r+2]=0; s[-r-2:]=0
        e=np.maximum(e,s); b=np.maximum(b,-s)
    n=max(np.percentile(e,99),.15)
    cs=np.cumsum(star,0)/k
    cost=(cs[-1]-cs)*0.3+np.cumsum(1-star,0)/k*0.12                                                    # stars lie above the line
    wide=cv2.GaussianBlur(L,(0,0),WW*.015); dark=np.clip((np.maximum.accumulate(wide,0)-L-0.25)/0.45,0,1)
    cost+=np.cumsum(dark,0)/k*0.5                                           # nothing dark above it
    low=np.where(np.cumsum(star[::-1],0)[::-1]>.5,0,1)                      # below the last stars
    bb=cv2.blur(b*(e<b),(WW//20,1)); cost+=np.cumsum(np.clip(bb-0.05,0,.3)*low,0)*5.0 # no cloud bank or lamp above it
    edge=-6*np.clip(e/n,0,1.3)
    p=seam(cost+edge,4,0.35)
    # columns with a real edge hold the line; the others (haze into cloud) run level between them
    c=cv2.dilate(e,np.ones((5,1)))[p,cols]/n; sure=cv2.blur((c>0.45).astype(np.float32)[None],(WW//40,1))[0]>0.7
    if sure.sum()>WW*.1:
        x=cols[sure]; lev=np.interp(cols,x,p[sure]); lev=np.where(sure,p,cv2.blur(lev.astype(np.float32)[None],(WW//16,1))[0])
        free=cost-np.cumsum(1-star,0)/k*0.12*(~sure)[None]
        p=seam(free+edge+np.where(sure,0.0,.15)*np.abs(rows-lev[None])/k*3,4,0.35)
        c=cv2.dilate(e,np.ones((5,1)))[p,cols]/n
    return (p+.5)/H, c, a
def mask(rgb,row):
    """soft mask: the line, then the edge of the picture itself (guided filter)"""
    h,w=rgb.shape[:2]; r=np.interp(np.arange(w)/w,np.arange(WW)/WW,row)*h
    m=(np.arange(h)[:,None]<r[None]).astype(np.float32); return m
def guided(I,p,r,eps):
    b=lambda x:cv2.blur(x,(2*r+1,2*r+1)); mi,mp=b(I),b(p); c=b(I*p)-mi*mp; v=b(I*I)-mi*mi; A=c/(v+eps); B=mp-A*mi; return b(A)*I+b(B)
