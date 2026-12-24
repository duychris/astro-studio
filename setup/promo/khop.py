"""Tìm lúc bắt đầu và kết thúc của từng câu phụ đề trong giọng đọc liền một hơi, theo các chỗ ngắt hơi thật.
  python -s khop.py <thư mục giọng> [id=lượt ...]     in các lượt; ghi khop.json với lượt được chọn"""
import itertools
import json
import re
import sys
import wave
from pathlib import Path
import numpy as np

VOWEL = {'studio': 3, 'astro': 2, 'skyradar': 3, 'timelapse': 2, 'windows': 2, 'ai': 2, '11': 3, 'studio.skyradar.vn': 10}


def load(f):
    with wave.open(str(f)) as w:
        r, c = w.getframerate(), w.getnchannels()
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)[::c] / 32768, r


def size(s):
    """số âm tiết, thêm một ít cho mỗi dấu câu vì chỗ đó nghỉ hơi"""
    return sum(VOWEL.get(w.strip('.,?').lower(), 1) for w in s.split()) + .9 * len(re.findall(r'[,.?](?:\s|$)', s))


def pauses(a, r):
    k = r // 100
    e = 20 * np.log10(np.sqrt(np.convolve(a * a, np.ones(2 * k) / 2 / k, 'same')[::k]) + 1e-6)
    low = e < np.percentile(e, 90) - 27
    on = np.nonzero(~low)[0]
    out, i = [], on[0]
    while i < on[-1]:
        if low[i]:
            j = i
            while low[j]:
                j += 1
            if j - i >= 5:
                out.append((i / 100, j / 100))
            i = j
        i += 1
    return float(on[0] / 100), float(on[-1] / 100), [(float(p), float(q)) for p, q in out]


def lines(a, r, noi):
    """-> [(đầu, cuối)] cho từng dòng, điểm khớp (nhỏ là tốt)"""
    a0, a1, gap = pauses(a, r)
    s = np.cumsum([size(x) for x in noi])
    due = a0 + (a1 - a0) * s[:-1] / s[-1]
    best = (9e9, None)
    for c in itertools.combinations(gap, len(noi) - 1):
        d = sum(abs((p + q) / 2 - t) - 1.2 * min(q - p, .35) for (p, q), t in zip(c, due))
        best = min(best, (d, c))
    if best[1] is None:
        return None, 9e9, gap
    cut = best[1]
    return list(zip([a0] + [q for _, q in cut], [p for p, _ in cut] + [a1])), best[0], gap


if __name__ == '__main__':
    d, chosen = Path(sys.argv[1]), dict(x.split('=') for x in sys.argv[2:])
    res = {}
    for c in json.loads((Path(__file__).parent / 'kich-ban.json').read_text('utf-8')):
        t = []
        for f in sorted(d.glob(c['id'] + '-*.wav')):
            a, r = load(f)
            got, score, gap = lines(a, r, c['noi'])
            n = sum(size(x) for x in c['noi'])
            print(f.stem, f'{len(a) / r:.2f}s nhịp {n / (len(a) / r):.1f} điểm {score:+.2f} đỉnh {abs(a).max():.2f}', got and [(round(p, 2), round(q, 2)) for p, q in got], 'nghỉ', [(round(p, 2), round(q - p, 2)) for p, q in gap])
            if got:
                t.append((score, f.name, got))
        if t:
            k = chosen.get(c['id'])
            _, f, got = next(x for x in t if x[1] == f"{c['id']}-{k}.wav") if k else min(t)
            res[c['id']] = {'file': f, 'lines': got}
    (d / 'khop.json').write_text(json.dumps(res, indent=1), 'utf-8')
