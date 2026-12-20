# Prototype, not used by the app: three Milky Way looks that keep the star dust (see milkyway-tien-canh.md).
# Needs mw/small.npz and mw/bg.npy, made by milkyway_background_prototype.py.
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
L=res.mean(2).astype(np.float32); C=res-L[...,None]
def nr(x,s): return Gm(x,S_,s)
Lr=L.copy(); sg=sm(Gm(L,S_,14),.004,.04); nz=sm(TOP-yy,230,40); L=cv2.bilateralFilter(L,9,.008,2.6); L=L*(1-.45*(1-sg))+Gm(Lr,S_,2.6)*.45*(1-sg); L=L*(1-nz)+Gm(Lr,CL,7)*nz; C=nr(C,7)                      # light noise reduction only: the grain of faint stars stays
ST=np.maximum(a-sl,0); SQ=ST.mean(2); SC=G(ST,1.2)/np.maximum(G(SQ,1.2),1e-7)[...,None]
def sky(gain=1.,detail=.3,sat=.6,base=.17,tint=(.9,.95,1.15),warm=(1.06,1.,.94),knee=.030,dust=.5,big=1.,top=.66,hor=.7):
    D=L.copy(); sig=sm(nr(L,40),.0,.03)*sm(m,.97,1)
    for s_,k in ((12,.5),(45,.6)): D+=detail*k*sig*(L-nr(L,s_))
    D*=gain; D=D*(1-.55*nz*(1-sm(xx/W,.75,.95)*.4))
    bnd=sm(nr(L,30),.004,.035); dust=dust*(.4+.6*bnd)
    pk=cv2.dilate(SQ,np.ones((5,5),np.uint8)); p=np.percentile(pk[m>.99][::7],[80,99.5]); w=dust+(big-dust)*sm(np.log(pk+1e-6),np.log(p[0]+1e-6),np.log(p[1]))
    f=lambda t:np.arcsinh(np.maximum(t,-.03)/knee)/np.arcsinh(.13/knee)
    Y0=base+top*f(D)*.9; Y0=np.where(Y0<base,base*np.exp((Y0-base)/base*.8),Y0); Y0=np.where(Y0>.6,.6+.26*np.tanh((Y0-.6)/.26),Y0)
    ch=np.clip(C/(np.abs(nr(L,7))[...,None]+.022),-.6,.6)*sat; on=sm(nr(L,22),-.004,.04)[...,None]
    ti=np.array(tint,np.float32); ti=ti/ti.mean(); wa=np.array(warm,np.float32); wa=wa/wa.mean()
    y=Y0[...,None]*(ti*(1-on)+wa*(1+ch)*on)
    lim=.5*(y[...,0]+y[...,2]); ex=np.maximum(y[...,1]-lim,0); y[...,1]-=ex; y+=(ex/3)[...,None]
    low=sm(yy/H,.48,.70)[...,None]; yl=y.mean(2,keepdims=True); y=yl*ti+(y-yl*ti)*(1-hor*low)
    f1=Gm(y,CL,9); f2=Gm(y,CL,40); wq=sm(Gm(CL,np.ones_like(CL),9),.02,.45)[...,None]; y=y*CL[...,None]+(f1*wq+f2*(1-wq))*(1-CL[...,None])
    # stars go in as light: the same curve, on top of the sky, so thousands of faint ones become star dust
    z=np.arcsinh(SQ*w/.05)/np.arcsinh(.6/.05)*.95; c=np.clip(1+(SC-1)*.6,.55,1.5); q=np.clip(z[...,None]*c,0,1)*CL[...,None]
    return np.clip(1-(1-np.clip(y,0,1))*(1-q),0,1)
# ---- land ------------------------------------------------------------
def land(ev=.5,tint=(.84,.97,1.19),own=.16):
    core=sm(yy-TOP,26,40)*sm(1-m,.9,.99); x=Gm(a*1.0,core,3); fill=x
    for s in (8,20,50): k=sm(G(core,s),.03,.3)[...,None]; fill=np.where(core[...,None]>.5,fill,Gm(a,core,s))
    q=np.where(core[...,None]>.5,a,fill); q=core[...,None]*a+(1-core[...,None])*fill
    LL=q.mean(2); LL=cv2.bilateralFilter(LL.astype(np.float32),9,.05,3)
    LL=np.maximum(LL-.02,0)*ev; Y=LL/(LL+.42)*1.05; Y=.035+.965*Y
    cc=G(q/np.maximum(q.mean(2,keepdims=True),1e-3),25); cc=1+(np.clip(cc,.6,1.5)-1)*own            # only a trace of its own colour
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
    y=s*k[...,None]+g*(1-k[...,None]); return np.clip(y,0,1)
if __name__=='__main__':
    V=[(dict(gain=1.25,sat=.42,base=.155,tint=(.95,.97,1.08),warm=(1.04,1.,.96),dust=.5),dict(ev=.4,own=.2,tint=(.94,.98,1.08)),{}),
       (dict(gain=1.35,sat=.38,base=.185,tint=(.80,.93,1.27),warm=(1.03,1.,.97),dust=.45),dict(ev=.47,own=.08,tint=(.82,.96,1.22)),{}),
       (dict(gain=1.5,detail=.42,sat=.65,base=.12,tint=(.90,.96,1.14),warm=(1.08,1.,.92),dust=.42),dict(ev=.3,own=.3,tint=(.95,.98,1.07)),{})]
    T=[]
    for i,v in enumerate(V):
        y=build(*v); b=(y[...,::-1]*255).astype(np.uint8); cv2.imwrite(f'{S}/mw/n7_{i}.jpg',b,[1,94]); T.append(cv2.resize(b,(1200,810),interpolation=cv2.INTER_AREA))
    o=cv2.resize(cv2.imread(S+'/mw/result1_ban_D.jpg'),(1200,810),interpolation=cv2.INTER_AREA); cv2.imwrite(S+'/mw/n7.jpg',np.vstack([np.hstack([o,T[0]]),np.hstack(T[1:])]),[1,92])

    import importlib.util; sp=importlib.util.spec_from_file_location('st',S+'/mw/stat.py'); st=importlib.util.module_from_spec(sp); sp.loader.exec_module(st)
    for i in range(3): print(i,st.stat(cv2.imread(f'{S}/mw/n7_{i}.jpg')[...,::-1]/255.))
    R=[]
    for i in range(3): b=cv2.imread(f'{S}/mw/n7_{i}.jpg'); R.append(np.vstack([b[520:970,950:1600],b[50:500,1500:2150],b[900:1350,0:650]]))
    cv2.imwrite(S+'/mw/n7c.jpg',np.hstack(R),[1,93])
    names=['1 - TU NHIEN','2 - XANH LANH','3 - AM, TUONG PHAN']; P=[]
    for i,n in enumerate(names):
        b=cv2.resize(cv2.imread(f'{S}/mw/n7_{i}.jpg'),(1600,1080),interpolation=cv2.INTER_AREA); cv2.putText(b,n,(40,1040),cv2.FONT_HERSHEY_SIMPLEX,1.3,(255,255,255),3,cv2.LINE_AA); P+=[b,np.full((12,1600,3),255,np.uint8)]
    cv2.imwrite(S+'/mw/chon_huong.jpg',np.vstack(P[:-1]),[1,93])
