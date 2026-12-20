# the same measure as the one run on the photographers' pictures in the browser
import numpy as np,cv2,glob
def stat(y):
    """y RGB 0..1"""
    H=round(300*y.shape[0]/y.shape[1]); a=cv2.GaussianBlur(cv2.resize(y.astype(np.float32),(300,H),interpolation=cv2.INTER_AREA),(0,0),2)*255
    reg=lambda p,q:a[int(p*H):int(np.ceil(q*H))].reshape(-1,3); s=lambda p:100*(p.max(1)-p.min(1))/np.maximum(p.max(1),1)
    sky=reg(.03,.5); sky=sky[np.argsort(sky.mean(1))]; g=reg(.8,1); n=len(sky); mid=sky[int(n*.35):int(n*.5)]; core=sky[int(n*.975):int(n*.995)]
    return f'sky {mid.mean(0).round()} sat {np.median(s(mid)):.0f} | core {core.mean(0).round()} sat {np.median(s(core)):.0f} | core/sky {core.mean()/mid.mean():.1f} | land {np.median(g.mean(1)):.0f} sat {np.median(s(g)):.0f}'
if __name__=='__main__':
    import sys
    for f in sys.argv[1:]: print(f.split('/')[-1],stat(cv2.imread(f)[...,::-1]/255.))
