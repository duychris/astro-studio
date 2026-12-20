# Prototype, not used by the app: Milky Way look measured against award pictures (see milkyway-tien-canh.md).
# Run: python milkyway_look_prototype.py <folder with mw/in.npy, mw/sl.npy (starless), mw/m.npy (sky mask), mw/stat.py>
import sys; S=sys.argv[1]; sys.path[:0]=[S+'/mw','.']
import numpy as np,cv2
from astrostudio import nightscape as N

import importlib.util; sp=importlib.util.spec_from_file_location('st',S+'/mw/stat.py'); st=importlib.util.module_from_spec(sp); sp.loader.exec_module(st)
sm=N._smooth; a=np.load(S+'/mw/in.npy'); sl=np.load(S+'/mw/sl.npy'); m=np.load(S+'/mw/m.npy'); h,w=m.shape
core=N.prepare(sl+N.PEDESTAL,m,{'haze':.8}); det=core['detail']; air=m+(1-m)*core['near_sky']
def cap(y,k,s):
    L=y.mean(2,keepdims=True); hi=y.max(2,keepdims=True); q=(hi-y.min(2,keepdims=True))/np.maximum(hi,1e-4); return np.clip(L+(y-L)*np.where(q>k,k+(q-k)*s,q)/np.maximum(q,1e-4),0,1)
LIFT=2.0
def look(lift=1.0,lane=.35,mw=.3,ground=-.5,stars=.75,small=.6,neutral=.6,sat=-.05):
    y=N.develop(core,{'haze':.8,'mw':mw,'small_stars':0,'ground_ev':ground,'saturation':sat})
    L=y.mean(2); ww=1200; size=(ww,round(h*ww/w)); lo=lambda x:cv2.resize(x,size,interpolation=cv2.INTER_AREA); up=lambda x:cv2.resize(x,(w,h),interpolation=cv2.INTER_LINEAR)
    d=lo(det)
    # 1. colour of the sky away from the Milky Way: take the wide red / brown cast out, brightness stays
    ys=lo(y); s1=d>.5; base=np.median(ys[s1].mean(1))
    Ls=ys.mean(2); dd=np.maximum(d,0); sky_only=lambda x,s:cv2.GaussianBlur(x*dd,(0,0),ww*s)/np.maximum(cv2.GaussianBlur(dd,(0,0),ww*s),.05)
    f1,f2=sky_only(Ls,.012),sky_only(Ls,.035); f=.45*f1+.55*f2                                   # the band as a whole, not its small knots
    lo_,hi=np.percentile(f[s1],[30,99.6]); t=np.clip((f-lo_)/(hi-lo_),0,1.1)
    wl=np.dstack([cv2.GaussianBlur(ys[...,c],(0,0),ww*.04) for c in range(3)]); cast=wl/np.maximum(wl.mean(2,keepdims=True),1e-4)
    band=sm(t,.12,.5)[...,None]; want=np.array([.97,.975,1.055])*(1-band)+np.array([1.07,.985,.945])*band
    band_=up(band[...,0].astype(np.float32))
    k=np.clip(want/np.maximum(cast,.3),.75,1.35); wt=(neutral*lo(air.astype(np.float32)))[...,None]; y=y*up((1+(k-1)*wt).astype(np.float32))
    g=1+(LIFT*lift-1)*(t**.85)*dd; y=y*up(g.astype(np.float32))[...,None]
    # inside the band the dust lanes stay dark: more local contrast where the light is
    lf=cv2.GaussianBlur(lo(y.mean(2)),(0,0),ww*.0022); env=sky_only(lf,.02); q=np.clip((lf/np.maximum(env,.02))**(lane*band[...,0]*dd),.55,1.6); y=y*up(q.astype(np.float32))[...,None]
    y=y*(1-.12*(1-band_)*det)[...,None]
    Q=y.mean(2); P=np.where(Q>.5,.5+.32*np.tanh((Q-.5)/.42),Q); y=y*(P/np.maximum(Q,1e-4))[...,None]        # shoulder: the core keeps its detail
    hi_=sm(y.mean(2),.5,.9)[...,None]; y=y.mean(2,keepdims=True)+(y-y.mean(2,keepdims=True))*(1-.15*hi_)             # bright parts go towards white
    y=cap(np.clip(y,0,None),.30,.35)
    # 3. stars on their own: few small ones, clean colour
    sx=np.maximum(a-sl,0); q=sx.mean(2); r=cv2.dilate(q,np.ones((5,5),np.uint8)); p=np.percentile(r[m>.99][::7],[90,99.7]); keep=1-small*(1-sm(r,p[0],p[1]))
    e=float(np.percentile(q[m>.99][::7],99.9)); z=np.arcsinh(6*q/e)/np.arcsinh(6*3); c=sx/np.maximum(q,1e-9)[...,None]; c=1+(c-1)*.45
    z=np.clip(z*stars*keep*m*(1-.6*(1-det)),0,1)[...,None]*np.clip(c,.5,1.6)
    return np.clip(1-(1-np.clip(y,0,1))*(1-np.clip(z,0,1)),0,1).astype(np.float32)
if __name__=='__main__':
    V={'A':dict(lift=.85,lane=.35,ground=-.6,small=.65), 'B':dict(lift=.95,lane=.5,ground=-.6,small=.65), 'C':dict(lift=.75,lane=.5,ground=-.6,small=.5,sat=.1)}
    t=[]
    for n,p in V.items():
        y=look(**p); print(n,st.stat(y)); b=(y[...,::-1]*255).astype(np.uint8); cv2.imwrite(f'{S}/mw/pro{n}.jpg',cv2.resize(b,(2400,round(2400*h/w)),interpolation=cv2.INTER_AREA),[1,94]); t.append(cv2.resize(b,(1250,round(1250*h/w)),interpolation=cv2.INTER_AREA)); 
        if n=='A': cv2.imwrite(S+'/mw/crop.jpg',np.vstack([np.hstack([b[1300:1860,1900:2740],b[300:860,3500:4340]]),np.hstack([b[1850:2410,200:1040],b[2150:2710,2900:3740]])]),[1,93])
    o=cv2.resize(cv2.imread(S+'/mw/diu.jpg'),t[0].shape[1::-1],interpolation=cv2.INTER_AREA); cv2.imwrite(S+'/mw/pro.jpg',np.vstack([np.hstack([o,t[0]]),np.hstack(t[1:])]),[1,92])
