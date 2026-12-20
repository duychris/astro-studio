# Prototype: additive sky light as a smooth surface through the darkest blocks, subtracted in linear data.
# New build from linear data. Everything is worked out at 2400 px so that trying is quick.
import sys; S=sys.argv[1]
import numpy as np,cv2
a=np.load(S+'/mw/in.npy'); sl=np.load(S+'/mw/sl.npy'); m=np.load(S+'/mw/m.npy'); W=2400; H=round(W*a.shape[0]/a.shape[1])
r=lambda x:cv2.resize(x.astype(np.float32),(W,H),interpolation=cv2.INTER_AREA); a,sl,m=r(a),r(sl),r(m)
np.savez(S+'/mw/small.npz',a=a,sl=sl,m=m)
for y in range(0,H,100):
    s=m[y]>.98
    if s.sum()>200: print(y,s.sum(),*[np.round(np.percentile(sl[y][s],q,axis=0),3) for q in (5,50,95)])
# additive sky light: smooth surface through the darkest parts of each block, per channel
g=48; ys=[];xs=[];v=[]
for y in range(0,H-g,g):
    for x in range(0,W-g,g):
        if m[y:y+g,x:x+g].min()>.99: ys.append((y+g/2)/H*2-1); xs.append((x+g/2)/W*2-1); v.append(np.median(sl[y:y+g,x:x+g].reshape(-1,3),0))
ys,xs,v=map(np.array,(ys,xs,v)); B=lambda x,y:np.stack([np.ones_like(x),x,y,x*x,x*y,y*y,y**3,y*y*x],-1)
A=B(xs,ys); w=np.ones(len(v)); L=v.mean(1)
for i in range(30):
    c=np.linalg.lstsq(A*w[:,None],v*w[:,None],rcond=None)[0]; d=L-(A@c).mean(1); s=np.median(np.abs(d))*1.5; w=np.where(d>0,1/(1+(d/(.3*s))**2),1)**.5
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); bg=(B(xx/W*2-1,yy/H*2-1)@c).astype(np.float32)
res=sl-bg; s=m>.99; print('bg',np.percentile(bg[s],[1,50,99],axis=0)); print('res',np.percentile(res[s],[1,10,50,90,99,99.9],axis=0).round(4))
np.save(S+'/mw/bg.npy',bg)
v=np.clip((res+.02)/.14,0,1)*m[...,None]; cv2.imwrite(S+'/mw/n1.jpg',np.vstack([(v[...,::-1]*255).astype(np.uint8),(np.clip(sl[...,::-1]/.5,0,1)**.8*255).astype(np.uint8)]),[1,90])
