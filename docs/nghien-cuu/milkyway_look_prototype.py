# Prototype, not used by the app: second Milky Way look, built from the linear data (see milkyway-tien-canh.md).
# Needs mw/small.npz and mw/bg.npy, made by the script in milkyway_background_prototype.py.
import sys; S=sys.argv[1]
import numpy as np,cv2
z=np.load(S+'/mw/small.npz'); a,sl,m=z['a'],z['sl'],z['m']; bg=np.load(S+'/mw/bg.npy'); H,W=m.shape
G=lambda x,s:cv2.GaussianBlur(x,(0,0),s); sm=lambda x,l,h:(lambda t:t*t*(3-2*t))(np.clip((x-l)/(h-l),0,1))
def Gm(x,k,s):
    """blur of x using only the pixels with weight k (done small when the blur is wide)"""
    f=max(1,int(s/12)); q=lambda v:cv2.resize(v,(W//f,H//f),interpolation=cv2.INTER_AREA) if f>1 else v
    kk=k if x.ndim==2 else k[...,None]; n=G(q((x*kk).astype(np.float32)),s/f); d=G(q(k.astype(np.float32)),s/f); r=n/np.maximum(d if x.ndim==2 else d[...,None],1e-4)
    return cv2.resize(r,(W,H),interpolation=cv2.INTER_CUBIC) if f>1 else r
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
dk=(G((sl-bg).mean(2).astype(np.float32),2.5)<-.011)&(cv2.dilate((m<.5).astype(np.uint8),np.ones((151,61),np.uint8))>0)&(yy>H*.5); lnd=(m<.6).astype(np.uint8)
n_,lab=cv2.connectedComponents((dk|(lnd>0)).astype(np.uint8)); keepl=np.unique(lab[lnd>0]); LM=np.isin(lab,keepl[keepl>0]).astype(np.uint8)
LM=cv2.morphologyEx(cv2.morphologyEx(LM,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
TOP=np.argmax(LM>0,0).astype(np.float32); TOP=cv2.medianBlur(TOP[None],5)[0]; TOP=cv2.GaussianBlur(TOP[None],(0,0),2)[0]
SKY=sm(TOP-yy,-2.5,3.5); CL=sm(TOP-yy,20,34)                         # CL: sky that no trailed ridge touches
# ---- sky -------------------------------------------------------------
S_=sm(m,.9,.995); res=sl-bg
line=430+(1075-430)*xx/W; dist=(yy-line)*.966                      # rough line of the galactic plane
far=sm(np.abs(dist+60),150,420)*S_+.03*S_                         # sky away from the band
wide=Gm(res,far,170); wl=wide.mean(2,keepdims=True); res=res-(wide-wl)-.75*wl   # colour cast out completely, brightness mostly
res=res-np.median(res[(far>.8)],axis=0)
L=res.mean(2); C=res-L[...,None]
def nr(x,s): return Gm(x,S_,s)
u=np.clip((L+.03)/.2,0,1); L1=cv2.fastNlMeansDenoising((u*65535).astype(np.uint16),h=[float(np.median(np.abs(L-G(L,1.2))[S_>.9])*1.48/.2*65535*1.5)],templateWindowSize=5,searchWindowSize=17,normType=cv2.NORM_L1)/65535*.2-.03
trust=sm(nr(L,12),.004,.035) if 0 else sm(Gm(L,S_,12),.004,.035); L=(L1*(1-.35*trust)+L*.35*trust).astype(np.float32)
C=nr(C,9)                                                          # colour is smooth, detail lives in brightness
def sky(gain=1.,detail=1.,sat=.55,base=.17,tint=(.80,.93,1.27),warm=.5):
    # detail: lift of mid and fine structure only where there is signal
    sig=sm(nr(L,30),.002,.02)*sm(m,.97,1)
    D=L.copy()
    for s,k in ((3,.25),(9,.45),(28,.5)): D+=detail*k*sig*(L-nr(L,s))
    ll=sm(yy/H,.5,.64); D=D*(1-ll)+Gm(L,S_,5)*ll; t=D*gain*(1-.35*ll)
    Y=base+.62*np.arcsinh(np.maximum(t,-.03)/.030)/np.arcsinh(.13/.030)*1.0
    Y=np.where(Y<base,base*np.exp((Y-base)/base*.9),Y)              # below the empty sky: soft towards dark, never cut
    Y=np.where(Y>.62,.62+.28*np.tanh((Y-.62)/.28),Y)
    ch=C/np.maximum(np.abs(L[...,None])+.016,.016)                 # relative colour
    ch=np.clip(ch,-.6,.6)*sat; on=sm(nr(L,26),-.002,.035)[...,None]
    ti=np.array(tint,np.float32); cold=Y[...,None]*(ti/ti.mean())
    hot=Y[...,None]*(1+ch*np.array([1,.9,warm*2]))
    y=cold*(1-on)+hot*on
    lim=.5*(y[...,0]+y[...,2]); ex=np.maximum(y[...,1]-lim,0)*1.0; y[...,1]-=ex; y+=(ex/3)[...,None]          # no green or yellow-green rim
    low=sm(yy/H,.45,.72)[...,None]; yl=y.mean(2,keepdims=True); yt=yl*np.array([.93,.955,1.115],np.float32); y=yt+(y-yt)*(1-.8*sm(yy/H,.5,.68)[...,None])*1+0*low                          # glow at the horizon stays quiet
    f1=Gm(y,CL,9); f2=Gm(y,CL,40); wq=sm(Gm(CL,np.ones_like(CL),9),.02,.45)[...,None]; f1=f1*wq+f2*(1-wq); y=y*CL[...,None]+f1*(1-CL[...,None])
    return np.clip(y,0,1)
# ---- land ------------------------------------------------------------
def land(ev=.5,tint=(.84,.97,1.19)):
    core=sm(yy-TOP,26,40)*sm(1-m,.9,.99); x=Gm(a*1.0,core,3); fill=x
    for s in (8,20,50): k=sm(G(core,s),.03,.3)[...,None]; fill=np.where(core[...,None]>.5,fill,Gm(a,core,s))
    q=np.where(core[...,None]>.5,a,fill); q=core[...,None]*a+(1-core[...,None])*fill
    LL=q.mean(2); LL=cv2.bilateralFilter(LL.astype(np.float32),9,.05,3)
    LL=np.maximum(LL-.02,0)*ev; Y=LL/(LL+.42)*1.05; Y=.035+.965*Y
    cc=G(q/np.maximum(q.mean(2,keepdims=True),1e-3),25); cc=1+(cc-1)*.16            # only a trace of its own colour
    ti=np.array(tint,np.float32); return np.clip(Y[...,None]*cc*ti/ti.mean(),0,1)
def stars(y,amount=.8,small=.75,sky_mask=None):
    sx=np.maximum(a-sl,0); q=sx.mean(2); pk=cv2.dilate(q,np.ones((5,5),np.uint8)); p=np.percentile(pk[m>.99][::7],[88,99.6])
    keep=1-small*(1-sm(pk,p[0],p[1])); e=float(np.percentile(q[m>.99][::7],99.9))
    z=np.arcsinh(5*q/e)/np.arcsinh(5*3)*amount*keep*sky_mask; c=G(sx,1.5)/np.maximum(G(q,1.5),1e-7)[...,None]; c=np.clip(1+(c-1)*.4,.6,1.45)
    return 1-(1-y)*(1-np.clip(z[...,None]*c,0,1))
HAZE=.8
def mask():
    k=SKY                                                  # the ghost edge of the trailed ridge goes to the land
    return k
def build(skyp={},landp={},starp={}):
    k=mask(); s=sky(**skyp); g=land(**landp)
    # horizon: sky falls softly to a cool tone, never red
    top=TOP.copy(); soft=((m>.05)&(m<.95)).sum(0).astype(np.float32); soft=G(soft[None],25)[0]; hz=sm(soft,40,130)
    top=cv2.GaussianBlur(top[None],(0,0),6)[0]; e=np.clip(top-14,0,H-1).astype(int); edge=G(np.stack([nr(s,9)[e,np.arange(W)]]),40)[0]      # far ridges sit in haze
    dep=(yy-top); f=(np.exp(-np.maximum(dep,0)/75)*(.35+.65*hz)*(dep>-60)).astype(np.float32)*HAZE; g=g*(1-f[...,None])+edge[None]*.92*f[...,None]
    kk=sm(m,.12,.97); k=(k*(1-hz)+np.minimum(sm(TOP-yy,-30,16),1)*hz).astype(np.float32)
    y=s*k[...,None]+g*(1-k[...,None]); y=stars(y,sky_mask=k*sm(m,.97,1),**starp); return np.clip(y,0,1)
if __name__=='__main__':
    V=[(dict(gain=1.25,detail=.85,sat=.5,base=.215,tint=(.885,.90,1.215)),dict(ev=.45,tint=(.87,.95,1.18)),dict(small=.78)),(dict(gain=1.45,detail=.9,sat=.55,base=.2,tint=(.86,.92,1.22)),dict(ev=.38,tint=(.86,.96,1.18)),dict(small=.8)),(dict(gain=1.3,detail=.8,sat=.55,base=.235,tint=(.92,.88,1.20)),dict(ev=.5,tint=(.9,.93,1.17)),dict(small=.78))]
    T=[]
    for i,v in enumerate(V):
        y=build(*v); b=(y[...,::-1]*255).astype(np.uint8); cv2.imwrite(f'{S}/mw/n5_{i}.jpg',b,[1,94]); T.append(cv2.resize(b,(1200,810),interpolation=cv2.INTER_AREA))
    o=cv2.resize(cv2.imread(S+'/mw/result1_ban_B.jpg'),(1200,810),interpolation=cv2.INTER_AREA); cv2.imwrite(S+'/mw/n5.jpg',np.vstack([np.hstack([o,T[0]]),np.hstack(T[1:])]),[1,92])

    import importlib.util; sp=importlib.util.spec_from_file_location('st',S+'/mw/stat.py'); st=importlib.util.module_from_spec(sp); sp.loader.exec_module(st)
    for i in range(3): print(i,st.stat(cv2.imread(f'{S}/mw/n5_{i}.jpg')[...,::-1]/255.))
    b=cv2.imread(S+'/mw/n5_0.jpg'); c=lambda y,x:b[y:y+500,x:x+750]; cv2.imwrite(S+'/mw/n5c.jpg',np.vstack([np.hstack([c(600,900),c(50,1400)]),np.hstack([c(900,100),c(950,1600)])]),[1,93])
