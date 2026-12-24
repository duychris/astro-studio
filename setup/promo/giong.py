"""Đọc kịch bản bằng VieNeu (giọng Hải Đăng): mỗi cảnh một hơi liền, không ghép từng nửa câu.
  python giong.py <thư mục ra> <số lượt> [id cảnh ...]
Chữ tiếng Anh cứ viết như thường, bộ đọc tự phát âm; đừng phiên âm kiểu "Sờ tiu đi ô"."""
import json
import os
import sys
from pathlib import Path
import numpy as np
os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
os.environ.setdefault('HF_HUB_OFFLINE', '1')                 # model đã có sẵn trên máy
from vieneu import Vieneu
out, n, want = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
out.mkdir(parents=True, exist_ok=True)
t = Vieneu()
v = t.get_preset_voice('Hải Đăng')
for c in json.loads((Path(__file__).parent / 'kich-ban.json').read_text('utf-8')):
    if want and c['id'] not in want:
        continue
    for k in range(n):
        a = t.infer(' '.join(c['noi']), voice=v, temperature=.6, silence_p=.3, phoneme_dict={'AI': 'ˌeɪˈaɪ'})
        t.save(np.asarray(a), str(out / f"{c['id']}-{k}.wav"))
        print(c['id'], k, round(len(a) / 48000, 2), flush=True)
