# Prototype, not used by the app: four Milky Way looks after reference pictures A13, A7, A8, A10 (see milkyway-tien-canh.md).
# Needs mw/small.npz and mw/bg.npy, made by milkyway_background_prototype.py. The comparison sheet also needs local copies of the references.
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
hz0=sm(G(((m>.05)&(m<.95)).sum(0).astype(np.float32)[None],25)[0],40,110); TOP=TOP*(1-hz0)+G(G(TOP[None],45),20)[0]*hz0
SKY=sm(TOP-yy,-2.5,3.5); CL=sm(TOP-yy,20,34)                         # CL: sky that no trailed ridge touches
# ---- sky -------------------------------------------------------------
S_=sm(m,.9,.995); res=sl-bg
line=430+(1075-430)*xx/W; dist=(yy-line)*.966                      # rough line of the galactic plane
far=sm(np.abs(dist+60),150,420)*S_+.03*S_                         # sky away from the band
wide=Gm(res,far,170); wl=wide.mean(2,keepdims=True); res=res-(wide-wl)-.75*wl   # colour cast out completely, brightness mostly
res=res-np.median(res[(far>.8)],axis=0)

# ---- the way A13 does it: one continuous curve per channel on top of a sky that gets lighter towards the horizon ----
nr=lambda x,s:Gm(x,S_,s)
def smooth_sky(strength=1.):
    L=res.mean(2).astype(np.float32); C=res-L[...,None]
    sig=sm(Gm(L,S_,10),.003,.030)                                   # 0 = empty sky, 1 = bright cloud
    n=float(np.median(np.abs(L-G(L,1.5))[S_>.9])*1.48); u=np.clip((L+.04)/.24,0,1)
    d=cv2.fastNlMeansDenoising((u*65535).astype(np.uint16),h=[n/.24*65535*1.1*strength],templateWindowSize=5,searchWindowSize=21,normType=cv2.NORM_L1).astype(np.float32)/65535*.24-.04
    Ld=d*(1-sig)+(.6*d+.4*L)*sig; Ld=Ld*(1-.6*(1-sig))+Gm(Ld,S_,4)*.6*(1-sig)
    return Ld,nr(C,4)*sig[...,None]+nr(C,16)*(1-sig[...,None])
LD,CD=smooth_sky()
ST=np.maximum(a-sl,0); SQ=ST.mean(2)
WIDE=3.6
def shoulder(y,a=.55,c=.95): return np.where(y>a,a+(c-a)*np.tanh((y-a)/(c-a)),y)
def sky(gain=9.,toe=.010,detail=.35,wb=(.90,1.05,.92),top=.062,hor=.20,sat=1.,star=1.,tint_top=(.74,1.,1.28),tint_hor=(.95,1.01,1.04),stops=None,right=None,wide=None,wide_tint=(1.02,1.,1.03),red=.75,lane=.30,edge=.85):
    D=LD.copy(); sig=sm(nr(LD,25),.004,.03)
    for s_,k in ((7,.5),(24,.6)): D+=detail*k*sig*(LD-nr(LD,s_))
    r=(D[...,None]+CD*sat)*np.array(wb,np.float32); lum=np.maximum(D,0)
    lw=np.maximum(nr(LD,22),0); wt=.75*lw/(lw+toe)+.25*lum/(lum+toe); r=r*wt[...,None]
    edge_=np.maximum(sm(yy/np.maximum(TOP,1),.80,.97),sm(xx/W,.86,1)*sm(yy/H,.35,.55))[...,None]                       # near the horizon and in the lit corner the colour is street light, not sky
    rl=r.mean(2,keepdims=True); r=rl+(r-rl)*(1-edge*edge_); r=r*(1-.55*edge_)
    lim=np.maximum(.46*r[...,0]+.54*r[...,2],.80*r[...,0]); ex=np.maximum(r[...,1]-lim,0)*(1-.75*sm(rl[...,0],.03,.07)); r[...,1]-=ex; r[...,0]+=ex*.45; r[...,2]+=ex*.35   # no teal rim
    rr=np.maximum(r[...,0]-1.45*r[...,1],0)*(1-sm(rl[...,0],.02,.07)); r[...,0]-=red*rr; r+=(red/3*rr)[...,None]                  # faint clouds: brown-grey, not red
    glow_=np.maximum(Gm(LD,S_,55),0)[...,None]*np.array(wide_tint,np.float32)*(WIDE if wide is None else wide); r=r+glow_*(1-edge_)/gain                                   # S curve: the faint mottles of an empty sky stay quiet
    alt=np.clip(yy/np.maximum(TOP,1),0,1)[...,None]; p=top+(hor-top)*alt**1.9
    tc=np.array(tint_top,np.float32)*(1-alt)+np.array(tint_hor,np.float32)*alt; tc=tc/tc.mean(2,keepdims=True); ped=p*tc
    if stops is not None:                                            # sky colour given at the top, the middle and the horizon (0-255)
        q_=np.array(stops,np.float32)/255; al=alt[...,0]; ped=np.dstack([np.interp(al,np.linspace(0,1,len(q_)),q_[:,c]) for c in range(3)]).astype(np.float32)
        if right is not None: k_=(sm(xx/W,.25,.95)*sm(al,.35,1))[...,None]; ped=ped*(1-k_)+np.array(right,np.float32)/255*k_
        ped=G(ped,40)
    inb=sm(Gm(np.maximum(LD,0),S_,70),.0035,.011)*(1-sm(yy/np.maximum(TOP,1),.62,.80))      # dust lanes only exist in front of the band; elsewhere a dip is leftover background
    ped=ped*(1+lane*np.clip(np.minimum(G(D,1.5),0)/.010,-1,0)*inb)[...,None]     # dust lanes: a little darker than the sky, never black
    y=shoulder(ped+gain*r)
    f1=Gm(y,CL,9); f2=Gm(y,CL,40); wq=sm(Gm(CL,np.ones_like(CL),9),.02,.45)[...,None]; y=y*CL[...,None]+(f1*wq+f2*(1-wq))*(1-CL[...,None])
    # stars: small, even, nearly white; only the brightest keep a colour and a small glow
    er=cv2.erode(SQ,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3))); q=.45*SQ+.55*er; pk=cv2.dilate(SQ,np.ones((5,5),np.uint8)); hi=sm(np.log(pk+1e-6),np.log(.08),np.log(.45))
    bnd=sm(nr(LD,30),.004,.03); z=np.maximum(q-.006*(1-.8*bnd),0)*(3.6+5.5*hi+1.6*bnd)*star; z=.72*np.tanh(z/.72); c=G(ST,1.3)/np.maximum(G(SQ,1.3),1e-7)[...,None]; c=np.clip(1+(c/np.median(c[SQ>.05],axis=0)-1)*(.35+.5*hi)[...,None],.6,1.5)
    z=(z*CL*(1-.5*alt[...,0]**3))[...,None]*c; glow=G((np.maximum(SQ-.25,0)*hi).astype(np.float32),5)[...,None]*c*1.6*CL[...,None]
    return np.clip(1-(1-np.clip(y,0,1))*(1-np.clip(z,0,1))*(1-np.clip(glow,0,.5)),0,1)
def land(ev=1.,own=.16,tint=(.93,.98,1.09),contrast=.9,black=.02,white=.72,dark_tint=(1.04,1.,.92),lift=.03,lo=1.):
    core=sm(yy-TOP,26,40)*sm(1-m,.9,.99); fill=a
    for s in (8,20,50): k=sm(G(core,s),.03,.3)[...,None]; fill=np.where(core[...,None]>.5,fill,Gm(a,core,s))
    q=core[...,None]*a+(1-core[...,None])*fill; LL=cv2.bilateralFilter(q.mean(2).astype(np.float32),9,.05,3)
    lg=np.log(np.maximum(LL,.01)); det=lg-G(lg,60)                   # folds of the cloud sea
    v=np.maximum(LL-black,0)*ev; Y=white*(v/(v+.55))**1.25*np.exp(contrast*det*sm(LL,.12,.4)); Y=lift+Y*lo if lo!=1. else lift+Y
    cc=G(np.clip(q,0,1)/np.maximum(q.mean(2,keepdims=True),1e-3),18); cc=1+(np.clip(cc,.6,1.5)-1)*own
    dark=sm(LL,.03,.25)[...,None]; ti=np.array(tint,np.float32)*dark+np.array(dark_tint,np.float32)*(1-dark)
    return np.clip(Y[...,None]*cc*ti/ti.mean(2,keepdims=True),0,1)
def build(skyp={},landp={},haze=.75):
    s=sky(**skyp); g=land(**landp); soft=((m>.05)&(m<.95)).sum(0).astype(np.float32); hz=sm(G(soft[None],25)[0],40,130)
    e=np.clip(TOP-14,0,H-1).astype(int); edge=G(nr(s,9)[e,np.arange(W)][None],40)[0]; dep=yy-TOP
    f=(np.exp(-np.maximum(dep,0)/75)*(.25+.75*hz)*(dep>-60)).astype(np.float32)*haze; g=g*(1-f[...,None])+edge[None]*.9*f[...,None]
    k=(SKY*(1-hz)+np.minimum(sm(TOP-yy,-30,16),1)*hz).astype(np.float32)[...,None]; return np.clip(s*k+g*(1-k),0,1)
STYLES={
 'A13':(dict(gain=9.5,toe=.005,star=.7,top=.072,hor=.225,wb=(.89,1.04,.95),detail=.5),dict(white=.78,contrast=1.1)),
 'A7':(dict(gain=5.8,toe=.004,detail=.5,wb=(1.0,.88,1.02),sat=1.,star=.95,stops=[(36,50,74),(62,74,106),(96,96,116),(112,108,122)],wide=4.2,wide_tint=(1.18,.86,1.16),red=.1,lane=.22),
       dict(white=.86,contrast=.9,own=.10,tint=(.99,.97,1.04),dark_tint=(1.03,.99,.98),lift=.10)),
 'A8':(dict(gain=6.8,toe=.005,detail=.5,wb=(1.0,.90,1.0),sat=.95,star=.7,stops=[(24,29,34),(44,46,52),(92,88,80),(142,134,108)],right=(150,108,98),wide=4.,wide_tint=(1.16,.92,.98),red=.1,lane=.25),
       dict(white=.80,contrast=1.1,own=.10,tint=(1.04,.98,1.0),dark_tint=(1.36,.92,.74),lift=.055)),
 'A10':(dict(gain=7.4,toe=.004,detail=.55,wb=(.95,1.06,.84),sat=1.,star=.8,stops=[(58,60,78),(84,87,108),(112,110,118),(150,134,118)],wide=4.2,wide_tint=(1.08,1.,.94),red=.45,lane=.25),
       dict(white=.62,contrast=1.,own=.08,tint=(.97,.96,1.10),dark_tint=(1.14,.98,.88),lift=.04))}
if __name__=='__main__':
    rows=[]
    for n in ('A7','A8','A10','A13'):
        y=build(*STYLES[n]); b=(y[...,::-1]*255+np.random.default_rng(1).random(y.shape)).clip(0,255).astype(np.uint8); cv2.imwrite(f'{S}/mw/kieu_{n}.jpg',b,[1,95])
        ref=cv2.imread(f'{S}/mw/{n.lower()}.jpg'); ref=ref[:,:{'A7':605,'A8':907,'A10':1192,'A13':816}[n]]; ref=ref[:844] if n=='A10' else ref; s=min(1000/ref.shape[1],810/ref.shape[0]); ref=cv2.resize(ref,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
        pad=np.zeros((810,1000,3),np.uint8); oy,ox=(810-ref.shape[0])//2,(1000-ref.shape[1])//2; pad[oy:oy+ref.shape[0],ox:ox+ref.shape[1]]=ref; rows.append(np.hstack([pad,cv2.resize(b,(1200,810),interpolation=cv2.INTER_AREA)]))
        q=lambda A:np.median(A.reshape(-1,3),0).round().astype(int); rgb=y*255; print(n,'top',q(rgb[20:120,1700:2300]),'mid',q(rgb[500:600,2000:2300]),'hor',q(rgb[950:1050,900:1300]),'core90/99',np.percentile(G(y.astype(np.float32),3)[600:820,950:1350].reshape(-1,3),[90,99],axis=0).__mul__(255).round().astype(int).tolist(),'cloud',q(rgb[1400:1600,1600:2300]),'land',q(rgb[1350:1600,50:500]))
    cv2.imwrite(S+'/mw/n11.jpg',np.vstack(rows),[1,92])
    R_=[]
    for n in ('A7','A8','A10'): b=cv2.imread(f'{S}/mw/kieu_{n}.jpg'); R_.append(np.vstack([b[520:970,950:1600],b[850:1300,600:1250],b[1050:1500,1750:2400]]))
    cv2.imwrite(S+'/mw/n11c.jpg',np.hstack(R_),[1,93])
