"""analyze.py ROOT [song ...]  Tempo, first bar, key, energy, bass notes per bar and repeated vocal bars (hooks).
project.json may fix a song's "bpm" (halve or double a wrong guess) and "beat" (shift the first bar by N beats)."""
import json, sys, numpy as np, soundfile as sf
from scipy.signal import stft, resample_poly
from common import *
MAJ = np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]); MIN = np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
root = sys.argv[1]; p = project(root); sr = SR // 2

def chroma(y, lo, hi):
    f, t, Z = stft(y, sr, nperseg=8192, noverlap=8192 - 2048); A = abs(Z); k = (f > lo) & (f < hi)
    pk = np.zeros_like(A, bool); pk[1:-1] = (A[1:-1] > A[:-2]) & (A[1:-1] >= A[2:])
    C = np.zeros((12, A.shape[1])); np.add.at(C, np.round(12 * np.log2(f[k] / 440) + 69).astype(int) % 12, np.sqrt(A[k] * pk[k])); return t, C
def keys(c): return sorted([(round(float(np.corrcoef(np.roll(m, i), c)[0, 1]), 2), NOTES[i] + q) for i in range(12) for m, q in ((MAJ, ''), (MIN, 'm'))], reverse=True)[:4]
db = lambda y: 20 * np.log10(np.sqrt(np.mean(y ** 2)) + 1e-6) if len(y) else -99.

for n in songs(p, sys.argv[2:]):
    S = {s: resample_poly(sf.read(f'{root}/stems/{n}/{s}.wav', dtype='float32')[0].mean(1), 1, 2) for s in STEMS}
    src = S['drums'] if db(S['drums']) > -45 else S['drums'] + S['bass'] + S['other']
    f, _, Z = stft(src, sr, nperseg=512, noverlap=448); M = np.log1p(100 * abs(Z)); D = np.maximum(0, np.diff(M, axis=1)); fr = sr / 64
    low, mid, al = D[f < 150].mean(0), D[(f > 200) & (f < 5000)].mean(0), D.mean(0); al = al - np.convolve(al, np.ones(345) / 345, 'same'); t = (np.arange(D.shape[1]) + 1) / fr
    F = lambda b: abs(np.exp(-2j * np.pi * t * b / 60) @ al)
    g = np.arange(60, 180, .1); sc = np.array([F(b) + .5 * F(2 * b) + .5 * F(4 * b) for b in g]); tops = []
    for i in np.argsort(-sc):
        if all(abs(g[i] - x) > 2 for x in tops): tops.append(round(float(g[i]), 1))
        if len(tops) == 4: break
    want = p['songs'][n].get('bpm') or min((tops[0] * m for m in (.5, 1, 2)), key=lambda b: abs(np.log(b / p['bpm'])))   # half or double time, whichever is nearest the project
    g = np.arange(want - .6, want + .6, .004); v = [np.exp(-2j * np.pi * t * b * 2 / 60) @ al for b in g]; i = int(np.argmax(np.abs(v))); bpm = float(g[i]); T = 60 / bpm
    t0 = ((-np.angle(v[i]) / 2 / np.pi) % 1) * T / 2
    nb = int((len(src) / sr - t0) // (T / 2)); at = lambda x: np.array([x[max(0, int((t0 + k * T / 2 - .03) * fr)):int((t0 + k * T / 2 + .05) * fr)].max(initial=0) for k in range(nb)])
    L, Mi = at(low), at(mid); pl = np.array([L[k::8].mean() for k in range(8)]); pm = np.array([Mi[k::8].mean() for k in range(8)])
    tc, C = chroma(S['other'], 100, 2000); tb, B = chroma(S['bass'], 35, 300); _, V = chroma(S['vocals'], 120, 1500)
    H = C / (C.sum(0) + 1e-6) + B / (B.sum(0) + 1e-6); w = max(1, int(T * sr / 2048)); nov = np.zeros(H.shape[1])
    for k in range(w, H.shape[1] - w): nov[k] = np.abs(H[:, k:k + w].mean(1) - H[:, k - w:k].mean(1)).sum()
    hn = np.array([np.mean([nov[min(len(nov) - 1, int((t0 + (k * 8 + o) * T / 2) * sr / 2048))] for k in range(nb // 8)] or [0]) for o in range(8)])
    z = lambda a: (a - a.mean()) / (a.std() + 1e-6)
    # snare on beats 2 and 4, kick and chord change on beat 1
    bar1 = [z(pm)[(o + 2) % 8] + z(pm)[(o + 6) % 8] - z(pm)[o] - z(pm)[(o + 4) % 8] + z(pl)[o] + 1.5 * z(hn)[o] for o in range(8)]
    o = int(np.argmax(bar1)); s0 = t0 + o * T / 2 + p['songs'][n].get('beat', 0) * T
    while s0 - 4 * T > -.2: s0 -= 4 * T
    while s0 <= -.2: s0 += 4 * T
    out = [f'## {n}: bpm {bpm:.2f} (other candidates {tops}), first bar at {s0:.3f}s, start-of-bar confidence {sorted(bar1)[-1] - sorted(bar1)[-2]:.1f} (under 1 = check by listening or by the bass notes)',
           f'key from chords {keys(C.sum(1) + B.sum(1))}   key from vocals {keys(V.sum(1))}', 'bar  start  vocal drums bass other (dB)  bass note per beat']
    bars = []; k = 0
    while s0 + (k + 1) * 4 * T <= len(src) / sr + 1:
        a, e = s0 + k * 4 * T, s0 + (k + 1) * 4 * T; q = slice(max(0, int(a * sr)), int(e * sr)); bn = []
        for h in range(4):
            m = (tb >= a + h * T) & (tb < a + (h + 1) * T); bn.append(NOTES[int(B[:, m].sum(1).argmax())] if m.any() and B[:, m].sum() > 0 else '-')
        lv = [int(round(db(S[s][q]))) for s in STEMS]; bars.append(dict(start=a, levels=lv, bass=bn)); out.append(f"{k:3d} {a:7.2f}  {lv[0]:4d} {lv[1]:4d} {lv[2]:4d} {lv[3]:4d}   {' '.join(bn)}"); k += 1
    _, _, Z = stft(S['vocals'], sr, nperseg=1024, noverlap=1024 - 441); P = np.log1p(50 * abs(Z[4:200])).reshape(49, 4, -1).mean(1); X = []
    for b in bars:
        x = P[:, np.clip(np.round((b['start'] + np.linspace(0, 4 * T, 120, endpoint=False)) * sr / 441).astype(int), 0, P.shape[1] - 1)]; x = x - x.mean(1, keepdims=True); X.append((x / (np.linalg.norm(x) + 1e-6)).ravel())
    X = np.array(X); R = X @ X.T; loud = [b['levels'][0] > -32 for b in bars]
    rep = sorted(((sum(R[i, j] > .55 for j in range(len(X)) if j != i and loud[j]), i) for i in range(len(X)) if loud[i]), reverse=True)
    out.append('hook candidates (vocal bars that repeat): ' + ', '.join(f'bar {i} x{c + 1}' for c, i in rep[:16] if c))
    json.dump(dict(bpm=bpm, s0=s0, T=T, bars=bars), open(f'{root}/an/{n}.json', 'w')); open(f'{root}/an/{n}.txt', 'w', encoding='utf-8').write('\n'.join(out)); print('\n'.join(out), flush=True)
