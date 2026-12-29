"""python khunhieu.py in.mp4 out.mp4 sky|nosky freeze_seconds [first last]   works on the Y, U, V planes of the file, so no colour conversion"""
import sys,subprocess,collections,numpy as np,cv2,time
src,dst,mode,freeze=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]); part=[int(v) for v in sys.argv[5:7]] or None
W,H=2160,2876; FPS=24; N=5; cv2.setNumThreads(6)
m=cv2.imdecode(np.fromfile('C:/Users/admin/Pictures/AstroStudio/x9ultra-doc-timelapse/cache/00_timelapse_prep/sky_mask.png',np.uint8),0).astype(np.float32); m/=m.max()
if m.shape[1]>m.shape[0]: raise SystemExit(f'mask lies down {m.shape}')
m=cv2.resize(m,(W,H),interpolation=cv2.INTER_AREA)
hard=cv2.erode((m<.5).astype(np.uint8),np.ones((7,7),np.uint8)).astype(np.float32)
land=np.minimum(cv2.GaussianBlur(hard,(0,0),3),hard); half=lambda a:cv2.resize(a,(W//2,H//2),interpolation=cv2.INTER_AREA)
Lw=(land,half(land),half(land)); rows=int(np.nonzero(land.max(1)>0)[0][0])&~1
print('dat',round(float(land.mean()),3),'tu hang',rows,flush=True)
sel=['-vf',f'trim=start_frame={part[0]}:end_frame={part[1]},setpts=PTS-STARTPTS'] if part else []
rd=subprocess.Popen(['ffmpeg','-v','error','-i',src,*sel,'-f','rawvideo','-pix_fmt','yuv420p','-'],stdout=subprocess.PIPE)
tail=['-vf',f'tpad=stop_mode=clone:stop_duration={freeze:g}'] if freeze else []
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s',f'{W}x{H}','-r',str(FPS),'-i','-',*tail,'-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','14','-preset','medium','-threads','8','-movflags','+faststart',dst],stdin=subprocess.PIPE)
def frame():
    b=rd.stdout.read(W*H*3//2)
    if len(b)<W*H*3//2: return None
    a=np.frombuffer(b,np.uint8); y=a[:W*H].reshape(H,W); q=W*H//4
    p=(y,a[W*H:W*H+q].reshape(H//2,W//2),a[W*H+q:].reshape(H//2,W//2)); c=[x[(rows if i==0 else rows//2):].astype(np.float32) for i,x in enumerate(p)]
    return p,c,[cv2.GaussianBlur(x,(0,0),s) for x,s in zip(c,(3,2,2))]
rng=np.random.default_rng(1); D=[rng.random((H,W),np.float32)-.5]+[rng.random((H//2,W//2),np.float32)-.5 for _ in 'uv']
def ground(k,win):
    """mean over time of the land; a frame whose light or shape differs there does not count"""
    c=win[k][1]; w=[np.full_like(x,1e-3) for x in c]; s=[x*1e-3 for x in c]
    # measured against the usual light of these frames, not of this one: a torch on the grass for a moment is left out
    b=[np.median(np.stack([f[2][i] for f in win]),0).astype(np.float32) for i in range(3)]
    for j,(_,c2,b2) in enumerate(win):
        d=cv2.absdiff(b2[0],b[0]); wy=np.exp(-(d/3.)**2); wc=cv2.resize(wy,(c[1].shape[1],c[1].shape[0]),interpolation=cv2.INTER_AREA)*np.exp(-((np.abs(b2[1]-b[1])+np.abs(b2[2]-b[2]))/3)**2)
        for i,v in enumerate((wy,wc,wc)): w[i]+=v; s[i]+=v*c2[i]
    y,u,v=[a/b for a,b in zip(s,w)]
    # what stands still in every frame is the sensor's own pattern: colour specks smoothed, light a little; the lit tent stays as it is
    lit=np.clip((cv2.GaussianBlur(y,(0,0),12)-70)/30,0,1); lit=cv2.dilate(lit,np.ones((25,25),np.uint8)); dim=1-lit
    q=np.clip(np.rint(y),0,255).astype(np.uint8); hp=y-cv2.GaussianBlur(y,(0,0),4); sg=1.4826*float(np.median(np.abs(hp[::3,::3])))
    y=y+(cv2.fastNlMeansDenoising(q,None,max(1.,float(.8*sg)),5,11).astype(np.float32)-y)*.5*dim
    d2=cv2.resize(dim,(u.shape[1],u.shape[0]),interpolation=cv2.INTER_AREA)
    u,v=[a+(cv2.GaussianBlur(cv2.medianBlur(a,5),(0,0),3)-a)*.9*d2 for a in (u,v)]
    return [y,u,v]
def sky(p):
    """light: small hard grain only; what stands out as a star, a twig or an edge keeps its own pixels"""
    y=p[0].astype(np.float32); hp=y-cv2.GaussianBlur(y,(0,0),6); sg=1.4826*float(np.median(np.abs(hp[:rows:3,::3])))
    keep=np.clip((cv2.GaussianBlur(np.abs(hp),(0,0),1.2)/sg-1.5)/1.2,0,1); n=cv2.fastNlMeansDenoising(p[0],None,float(.75*sg),5,13).astype(np.float32)
    o=[y+(n-y)*.7*(1-keep)]; k2=half(keep)
    for x in p[1:]:
        f=x.astype(np.float32); o.append(f+(cv2.GaussianBlur(f,(0,0),2.2)-f)*.85*(1-k2))
    return o,sg
LAMP=(53,140) if mode=='sky' else (53,141); first=part[0] if part else 0; before=None      # one frame each: a lamp by the tree
box=np.zeros((H,W),np.float32); box[int(.69*H):int(.76*H),int(.48*W):int(.61*W)]=1; box=cv2.GaussianBlur(box,(0,0),12); Bx=(box,half(box),half(box))
buf=collections.deque(); n=0; t0=time.time(); pos=0; end=False
while True:
    while not end and len(buf)<pos+N+1:
        f=frame()
        if f is None: end=True
        else: buf.append(f)
    if pos>=len(buf): break
    p=buf[pos][0]; g=ground(pos,list(buf)); sg=0
    o,sg=sky(p) if mode=='sky' else ([x.astype(np.float32) for x in p],0)
    now=[]
    for i in range(3):
        r=rows if i==0 else rows//2; l=Lw[i][r:]; o[i][r:]=o[i][r:]*(1-l)+g[i]*l
        if n+first in LAMP and before: o[i]=o[i]*(1-Bx[i])+before[i]*Bx[i]
        now.append(o[i]); ch=o[i]!=p[i]; q=np.where(ch,np.clip(np.rint(o[i]+D[i]*.9),0,255),p[i]).astype(np.uint8); wr.stdin.write(q.tobytes())
    before=now; n+=1
    if n%10==1: print(f'{n} khung, nhieu troi {sg:.1f}, {time.time()-t0:.0f}s',flush=True)
    if pos<N: pos+=1
    else: buf.popleft()
wr.stdin.close(); print('xong',n,'khung, ma',wr.wait(),flush=True)
