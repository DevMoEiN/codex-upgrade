"""align.py ROOT [song ...]  Bring every stem to the project's tempo and its "semitones" shift, with bar 0 on the grid.
Measures the drums afterwards and corrects offset and drift, so songs lock together."""
import json, subprocess, sys, os, numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt
from common import *
root = sys.argv[1]; p = project(root); BAR, BPM = grid(p['bpm']); BEAT = BAR / 4 / SR
OPT = dict(vocals='formant=preserved:transients=mixed:pitchq=quality', drums='transients=crisp:pitchq=quality', bass='transients=mixed:pitchq=quality:window=long', other='transients=mixed:pitchq=quality')

def render(n, a, off, slope, stems):
    r = BPM / a['bpm'] / (1 - slope); pad = 4 * a['T'] - a['s0'] - off * r   # one empty bar in front
    trim = ''
    if pad < 0: trim, pad = f'atrim=start={-pad:.6f},asetpts=PTS-STARTPTS,', 0
    ps = []
    for s in stems:
        pitch = 1. if s == 'drums' else 2 ** (p['songs'][n].get('semitones', 0) / 12)
        ps.append(subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-i', f'{root}/stems/{n}/{s}.wav', '-af', f'{trim}adelay={pad * 1000:.3f}:all=1,rubberband=tempo={r:.6f}:pitch={pitch:.6f}:{OPT[s]}', '-ar', str(SR), '-c:a', 'pcm_f32le', f'{root}/st/{n}/{s}.wav']))
    if any(x.wait() for x in ps): sys.exit(f'{n}: ffmpeg rubberband failed')
    return r

def timing(n):
    y, _ = sf.read(f'{root}/st/{n}/drums.wav', dtype='float32'); y = y.mean(1); T = []
    for band, win in (([30, 150], .008), ([1200, 9000], .002)):
        x = sosfiltfilt(butter(2, band, 'band', fs=SR, output='sos'), y); w = int(SR * win); e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'same')); ref = np.percentile(e, 97)
        for k in range(8, int(len(y) / SR / BEAT) - 1):
            c = k * BEAT; a = int((c - .09) * SR); q = e[a:int((c + .09) * SR)]; pre = e[a - int(.03 * SR):a].max()
            if q.max() < .5 * ref or pre > .35 * q.max(): continue
            T.append((c, (int(np.argmax(q > .4 * q.max())) + a) / SR - c))
    if len(T) < 12: return None
    T = np.array(T); s = 0.
    for _ in range(3):
        d = T[:, 1] - s * T[:, 0]; o = np.median(d); keep = abs(d - o) < .03
        if keep.sum() < 12: break
        s, o = np.polyfit(T[keep, 0], T[keep, 1], 1)
    d = T[:, 1]; return float(o), float(s), float(np.median(d)), float(np.median(abs(d - np.median(d)))), len(T)

bad = []
for n in songs(p, sys.argv[2:]):
    a = json.load(open(f'{root}/an/{n}.json')); os.makedirs(f'{root}/st/{n}', exist_ok=True); off = slope = 0.
    r = render(n, a, 0, 0, ['drums']); m = timing(n)
    for _ in range(2):
        if not m or (abs(m[2]) < .008 and abs(m[1]) < 5e-5): break
        off += m[0]; slope += m[1]; r = render(n, a, off, slope, ['drums']); m = timing(n)
    render(n, a, off, slope, [s for s in STEMS if s != 'drums'])
    if not m: print(f'{n}: speed x{r:.3f}, too few clear drum hits to measure the timing. Check by ear.'); continue
    ok = abs(m[2]) < .015 and m[3] < .02
    print(f"{n}: speed x{r:.3f}, pitch {p['songs'][n].get('semitones', 0):+}, drums off grid by {m[2] * 1000:+.0f} ms, spread {m[3] * 1000:.0f} ms over {m[4]} hits  {'OK' if ok else 'NOT ALIGNED: fix bpm or beat in project.json'}", flush=True)
    if abs(r - 1) > .15: print(f'   warning: {abs(r - 1) * 100:.0f}% speed change; the voice will sound unnatural. Use another target tempo, half or double time, or only its instruments.')
    if not ok: bad.append(n)
sys.exit(1 if bad else 0)
