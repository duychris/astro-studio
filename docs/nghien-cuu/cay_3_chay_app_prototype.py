"""Bước 3: đưa P, M qua các bước của app trên bản sao: cay_3 <dự án> <mask> <thư mục P, M> <dự án mới>
Mã thử nghiệm, không nằm trong app. Xem tach-cay.md."""
import sys,json,shutil; from pathlib import Path; sys.path.insert(0,'.'); import numpy as np
R,mask,S,D=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4])
from astrostudio import stages_milkyway as M, mwlayers as L
from astrostudio.project import Project
D.mkdir(parents=True,exist_ok=True); shutil.copy(R/mask,D)
d=json.load(open(R/'project.json',encoding='utf-8')); keep=('00_stack_camera','01_combine'); d['state']={k:v for k,v in d['state'].items() if k in keep}; d.pop('stack_files',None); d['name']=D.name
for s in d['pipeline']:
    if s['stage']=='export': s['params']={'name':'cay','quality':95}
json.dump(d,open(D/'project.json','w',encoding='utf-8'),ensure_ascii=False)
P=np.load(S/'P.npy',mmap_mode='r'); m=np.load(S/'M.npy'); old=M.painted_sky; at=[0,0]
def painted(file,w,h,frame=None):
    if frame is None: return old(file,w,h,frame)
    at[:]=int(round(frame[2])),int(round(frame[3])); print('cat tai',at,flush=True); return np.array(m[at[1]:at[1]+h,at[0]:at[0]+w])
M.painted_sky=painted; M.with_land=lambda a,land,mm: np.array(P[at[1]:at[1]+a.shape[0],at[0]:at[0]+a.shape[1]])
L._snug=lambda x,*_: x.astype(np.float32); L._share=lambda raw,line,x,*_: x
print(Project(D).run(start='mw_split'),flush=True)
