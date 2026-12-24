"""Đọc kịch bản bằng VieNeu (giọng Hải Đăng), mỗi câu một WAV.   python giong.py <thư mục ra> [id cảnh ...]"""
import json,sys,os
from pathlib import Path
os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING','1')
from vieneu import Vieneu
out=Path(sys.argv[1]);want=sys.argv[2:];out.mkdir(parents=True,exist_ok=True)
t=Vieneu();v=t.get_preset_voice('Hải Đăng')
for c in json.loads((Path(__file__).parent/'kich-ban.json').read_text('utf-8')):
    if want and c['id'] not in want: continue
    for i,s in enumerate(c['doc']):
        t.save(t.infer(s,voice=v),str(out/f"{c['id']}_{i}.wav"));print(c['id'],i,flush=True)
