"""Mix engine. All positions and lengths are in bars of the project tempo. Gains are in dB.

    from mixkit import Mix
    m = Mix(ROOT, bars=96)
    m.vox('a', src=16, n=4, at=8)      # vocal of song a, its bars 16-20, placed at bar 8
    m.beat('b', src=28, n=4, at=8)     # drums, bass and instruments of song b under it
    m.drop(8)                          # riser before bar 8 and an impact on it
    m.finish('Remix.mp3', lufs=-12)    # mixes, checks the arrangement, masters, checks the file
"""
import json, subprocess, sys, re, os, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
from common import *
rng = np.random.default_rng(7)
db = lambda x: 10 ** (x / 20)
rms = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-6) if len(x) else -120.
def filt(x, kind, fc, o=2): return sosfilt(butter(o, fc, kind, fs=SR, output='sos'), x, axis=0)
def stereo(x): return np.repeat(np.asarray(x, np.float32)[:, None], 2, 1)

def sweepf(x, kind, f0, f1):
    """Filter whose cutoff glides from f0 to f1 over the clip."""
    H = 2048; o = np.zeros((len(x) + 3 * H, 2), np.float32); w = np.hanning(2 * H + 1)[:-1, None]; xx = np.vstack([np.zeros((H, 2)), x, np.zeros((3 * H, 2))]); fr = np.fft.rfftfreq(2 * H, 1 / SR)
    for i in range(0, len(x) + H, H):
        fc = f0 * (f1 / f0) ** min(1, i / len(x)); r = (fr + 1e-3) / fc; g = 1 / np.sqrt(1 + (r if kind == 'low' else 1 / r) ** 6)
        y = np.fft.irfft(np.fft.rfft(xx[i:i + 2 * H] * w, axis=0) * g[:, None], axis=0); o[i:i + 2 * H] += y[:len(o[i:i + 2 * H])]
    return o[H:H + len(x)]

def kick(l=.32, f=48):
    t = np.arange(int(l * SR)) / SR; p = 2 * np.pi * np.cumsum(f + 110 * np.exp(-t * 38)) / SR
    return stereo(np.tanh(1.6 * np.sin(p) * np.exp(-t * 9)) * np.minimum(1, (l - t) / .03) * .8 + .12 * rng.standard_normal(len(t)) * np.exp(-t * 400))
def clap():
    t = np.arange(int(.22 * SR)) / SR; e = sum((t >= d) * np.exp(-np.maximum(0, t - d) * (130 if d < .02 else 24)) for d in (0, .009, .018, .027))
    return (filt(filt(rng.standard_normal((len(t), 2)), 'high', 900), 'low', 7500) * e[:, None] * .32).astype(np.float32)
def hat(l=.05):
    t = np.arange(int(l * SR)) / SR; return (filt(rng.standard_normal((len(t), 2)), 'high', 7500) * np.exp(-t * 90)[:, None] * .22).astype(np.float32)
def impact():
    t = np.arange(int(2.2 * SR)) / SR; b = np.sin(2 * np.pi * np.cumsum(38 + 60 * np.exp(-t * 14)) / SR) * np.exp(-t * 2.6) * .7
    return (filt(rng.standard_normal((len(t), 2)), 'low', 5000) * np.exp(-t * 3.2)[:, None] * .13 + b[:, None]).astype(np.float32)
def env(x, a, r, H=64):
    m = np.abs(x).max(1); k = len(m) // H; m = m[:k * H].reshape(-1, H).max(1); o = np.zeros(k); v = 0; ka, kr = np.exp(-H / SR / a), np.exp(-H / SR / r)
    for i, q in enumerate(m): c = ka if q > v else kr; v = c * v + (1 - c) * q; o[i] = v
    return np.interp(np.arange(len(x)), np.arange(k) * H + H / 2, o)
def comp(x, th, ratio, a=.006, r=.12, mk=0):
    return x * db(-np.maximum(0, 20 * np.log10(env(x, a, r) + 1e-6) - th) * (1 - 1 / ratio) + mk)[:, None]

class Mix:
    def __init__(s, root, bars):
        s.root = root; s.p = project(root); s.BAR, s.bpm = grid(s.p['bpm']); s.BEAT = s.BAR // 4; s.S16 = s.BAR // 16
        s.bars = bars; s.n = int(bars * s.BAR) + 4 * SR; s.cache = {}; s.env = {}; s.gain = {}; s.log = []
        s.b = {k: np.zeros((s.n, 2), np.float32) for k in ('vox', 'drums', 'bass', 'music', 'fx', 'rev', 'dly')}
        s._kick, s._clap, s._hat = kick(), clap(), hat()

    # --- sources
    def stem(s, song, st):
        k = (song, st)
        if k not in s.cache: s.cache[k] = sf.read(f'{s.root}/st/{song}/{st}.wav', dtype='float32')[0]
        return s.cache[k]
    def get(s, song, st, b, n):
        x = s.stem(song, st); i = int(round((b + 1) * s.BAR)); m = int(round(n * s.BAR)); o = np.zeros((m, 2), np.float32); j = max(i, 0); y = x[j:max(j, i + m)]; o[j - i:j - i + len(y)] = y; return o
    def level(s, song):
        """Gain that puts every song's voice and its beat at the same loudness."""
        if song not in s.gain:
            def active(x):
                e = np.sqrt((x[:len(x) // 4410 * 4410].mean(1).reshape(-1, 4410) ** 2).mean(1)); return 20 * np.log10(np.sqrt(np.mean(e[e > np.percentile(e, 98) * .25] ** 2)) + 1e-6)
            L = min(len(s.stem(song, q)) for q in STEMS); s.gain[song] = (-17.5 - active(s.stem(song, 'vocals')), -15.5 - active(sum(s.stem(song, q)[:L] for q in STEMS[1:])))
        return s.gain[song]
    def breath(s, song, b, lo, hi):
        """Quietest point of the voice near a bar line, so a line is never cut in the middle of a word."""
        h = 441; per = s.BAR / h
        if song not in s.env: y = s.stem(song, 'vocals').mean(1); e = np.sqrt((y[:len(y) // h * h].reshape(-1, h) ** 2).mean(1)); s.env[song] = np.convolve(e, np.hanning(9) / np.hanning(9).sum(), 'same')
        a = max(0, int((b + 1 + lo) * per)); q = s.env[song][a:max(a + 1, int((b + 1 + hi) * per))]
        return b if not len(q) else (a + int(np.argmin(q + 1e-4 * np.abs(np.arange(len(q)) + lo * per - 30) * .02))) / per - 1

    # --- placing
    def add(s, bus, x, at, g=0, rev=0, dly=0):
        i = int(round(at * s.BAR))
        if i < 0: x = x[-i:]; i = 0
        x = x[:max(0, s.n - i)] * db(g); s.b[bus][i:i + len(x)] += x
        if rev: s.b['rev'][i:i + len(x)] += x * rev
        if dly: s.b['dly'][i:i + len(x)] += x * dly
    def clip(s, song, st, src, n, at, g=0, fi=.008, fo=.03, hp=0, lp=0, sweep=None, rev=0, dly=0, throw=None):
        x = s.get(song, st, src, n).copy(); a, e = min(len(x) // 2, max(1, int(fi * SR))), min(len(x) // 2, max(1, int(fo * SR)))
        x[:a] *= (np.sin(np.linspace(0, np.pi / 2, a)) ** 2)[:, None]; x[-e:] *= (np.cos(np.linspace(0, np.pi / 2, e)) ** 2)[:, None]
        if hp: x = filt(x, 'high', hp)
        if lp: x = filt(x, 'low', lp)
        if sweep: x = sweepf(x, *sweep)
        s.add(dict(vocals='vox', drums='drums', bass='bass', other='music')[st], x, at, g, rev, dly)
        if throw is not None: y = x.copy(); y[:max(0, len(y) - s.BEAT)] = 0; s.add('dly', y, at, g + throw)   # echo on the last beat only
    def vox(s, song, src, n, at, g=0, edges=(-.08, .3), rev=.14, dly=.05, throw=None, layer=False, **k):
        """Voice. edges: how far (bars) around the bar line to look for a breath. layer=True allows it over another voice."""
        x0, x1 = s.breath(song, src, *edges), s.breath(song, src + n, *edges)
        s.clip(song, 'vocals', x0, x1 - x0, at + (x0 - src), s.level(song)[0] + g, fi=.012, fo=.05, rev=rev, dly=dly, throw=throw, **k)
        s.log.append(('vox', song, at + x0 - src, at + x1 - src, src, layer))
    def beat(s, song, src, n, at, g=0, d=0, b=0, o=0, parts='dbo', **k):
        """Backing. parts: d drums, b bass, o other instruments. d/b/o adjust each one. Effects apply to the instruments."""
        for q, st, v in (('d', 'drums', d), ('b', 'bass', b), ('o', 'other', o)):
            if q in parts:
                s.clip(song, st, src, n, at, s.level(song)[1] + g + v, fi=.003, fo=.012, **(k if q == 'o' else {})); s.log.append((st, song, at, at + n, src, False))

    # --- movement
    def riser(s, bars): n = int(bars * s.BAR); return sweepf(rng.standard_normal((n, 2)) * .25, 'high', 300, 7000) * (np.linspace(0, 1, n) ** 2.2)[:, None]
    def drop(s, at, up=1., g=0): s.add('fx', s.riser(up), at - up, -11 + g); s.add('fx', impact(), at, -8 + g)
    def fill(s, song, src, at, beats=1, g=0):
        """Roll made from one drum hit of a song. Put it on the last beat before a switch."""
        x = s.get(song, 'drums', src, .25); l = s.S16 // 2; N = int(beats * 8)
        for k in range(N): s.add('drums', x[:l] * np.linspace(1, .2, l)[:, None], at + k / 32, s.level(song)[1] + g - 7 + k * 5 / N)
    def chop(s, song, src, pattern, at, g=0, l=2):
        """Repeat a syllable: pattern is a list of 16th-note positions, l its length in 16ths."""
        x = s.get(song, 'vocals', src, l / 16).copy(); x[:300] *= np.linspace(0, 1, 300)[:, None]; x[-900:] *= np.linspace(1, 0, 900)[:, None]
        for q in pattern: s.add('vox', x, at + q / 16, s.level(song)[0] + g, rev=.25, dly=.2)
    def drums(s, at, n, four=False, g=-12, claps=True, hats=True):
        """Extra kick, clap and hat that run on across switches and glue different beats together."""
        for b in range(int(n)):
            for q in ((0, 4, 8, 12) if four else (0, 6, 10)): s.add('drums', s._kick, at + b + q / 16, g)
            for q in (4, 12) if claps else (): s.add('drums', s._clap, at + b + q / 16, g + 1)
            for q in range(2, 16, 4) if hats else (): s.add('drums', s._hat, at + b + q / 16, g - 1)
    def build(s, at, n=2, g=-19):
        """Claps that double in speed towards a drop at bar at+n."""
        for b in range(n):
            for q in range(0, 16, 4 if b < n - 1 else 2): s.add('drums', s._clap, at + b + q / 16, g + b * 4 + q * .2)

    # --- arrangement check
    def check(s):
        step = 8; N = int(s.bars * step); who = {k: [set() for _ in range(N)] for k in ('vox', 'drums', 'bass', 'other')}
        lead = [set() for _ in range(N)]
        for kind, song, a, e, _, layer in s.log:
            for i in range(max(0, int(np.ceil(a * step - .3))), min(N, int(e * step + .3))):
                who[kind][i].add(song)
                if kind == 'vox' and not layer: lead[i].add(song)
        back = [who['drums'][i] or who['bass'][i] or who['other'][i] for i in range(N)]
        sung = [i for i in range(N) if lead[i]]; cross = [i for i in sung if back[i] and not (lead[i] & back[i])]
        runs = []; i = 0
        while i < N:
            j = i; key = (frozenset(lead[i]), frozenset(back[i]))
            while j < N and (frozenset(lead[j]), frozenset(back[j])) == key: j += 1
            runs.append((i / step, (j - i) / step, key)); i = j
        # Short breaths between lines are not a switch.
        blocks = []
        for a, l, key in runs:
            if blocks and (l < .5 or key == blocks[-1][2]): blocks[-1][1] += l
            else: blocks.append([a, l, key])
        def spans(ix): 
            out = []
            for i in ix:
                if out and i == out[-1][1]: out[-1][1] = i + 1
                else: out.append([i, i + 1])
            return [(a / step, (b - a) / step) for a, b in out if b - a > step // 4]
        sec = lambda b: f'{int(b * s.BAR / SR // 60)}:{b * s.BAR / SR % 60:04.1f}'
        print('--- arrangement'); [print(f"  {sec(a)}  bar {a:6.2f}  {l:5.2f} bars  voice {'+'.join(sorted(k[0])) or '-':<16} beat {'+'.join(sorted(k[1])) or '-'}") for a, l, k in blocks]
        bad = []; pct = 100 * len(cross) / max(1, len(sung)); longest = max(blocks, key=lambda x: x[1])
        if len(s.p['songs']) > 1 and pct < 30: bad.append(f'Only {pct:.0f}% of the singing is over another song\'s beat (want 30% or more). This is songs played in a row, not a remix.')
        if longest[1] * s.BAR / SR > 30: bad.append(f'Nothing switches for {longest[1] * s.BAR / SR:.0f} s from {sec(longest[0])}. Bring in another voice or beat.')
        for nm, ix in (('Two lead voices overlap', [i for i in range(N) if len(lead[i]) > 1]), ('Two basses overlap (muddy)', [i for i in range(N) if len(who['bass'][i]) > 1]), ('Nothing is playing', [i for i in range(N) if not back[i] and not who['vox'][i]])):
            for a, l in spans(ix): bad.append(f'{nm} at {sec(a)} for {l:.2f} bars.')
        print(f'  {len(blocks)} sections, {pct:.0f}% of the singing over another song\'s beat'); [print('  FIX:', x) for x in bad]
        return bad

    # --- mixdown
    def finish(s, out, lufs=-12., strict=True):
        bad = s.check()
        if bad and strict: sys.exit('Arrangement not accepted. Fix the points above. Use strict=False only for something you did on purpose.')
        B = s.b; v = comp(filt(B['vox'], 'high', 95), -17, 2.6, mk=2.5); v = v + filt(v, 'high', 3500, 1) * .12
        ir = rng.standard_normal((int(2.4 * SR), 2)) * np.exp(-np.arange(int(2.4 * SR)) / SR * 3.1)[:, None]; ir = filt(filt(ir, 'high', 320), 'low', 6500); ir[:int(.02 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0))
        rv = fftconvolve(B['rev'], ir, axes=0)[:s.n] * .55
        d = filt(filt(B['dly'], 'high', 350), 'low', 4200); D = s.BEAT * 3 // 4; dl = np.zeros_like(d); g = .5
        for k in range(1, 7): y = np.zeros_like(d); y[k * D:] = d[:-k * D] * g; g *= .56; dl += y * ([1, .35] if k % 2 else [.35, 1])
        ke = env(filt(B['drums'], 'low', 120), .002, .11); ke = np.clip(ke / (np.percentile(ke, 97) + 1e-6), 0, 1); ve = np.clip(env(v, .02, .25) / .18, 0, 1)
        mu = filt(B['music'], 'high', 110) * ((1 - .28 * ke) * (1 - .2 * ve))[:, None]      # room for kick and voice
        bs = B['bass']; lo = stereo(filt(bs, 'low', 140).mean(1)); bs = comp(filt(bs, 'high', 140) + lo, -13, 3, a=.01, r=.15, mk=1) * (1 - .5 * ke)[:, None]
        x = filt(v + mu + bs + B['drums'] + B['fx'] + (rv + dl) * (1 - .25 * ke)[:, None], 'high', 27); x = comp(x, -9, 1.7, a=.02, r=.2)
        x = x[:int(s.bars * s.BAR) + 3 * SR]; f = 3 * SR; x[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.5
        pre = f'{s.root}/pre.wav'; sf.write(pre, x.astype(np.float32), SR, subtype='FLOAT')
        tone = 'highshelf=f=4500:g=2:w=0.7,equalizer=f=250:t=q:w=1:g=-1'; lim = f'aresample={SR * 4},alimiter=limit=0.84:attack=4:release=90:level=false,aresample={SR}'; gain = 0.
        for _ in range(3):
            I, _p = loudness(pre, f'{tone},volume={gain:.2f}dB,{lim}')
            if abs(I - lufs) < .3: break
            gain += lufs - I
        codec = ['-c:a', 'libmp3lame', '-b:a', '320k'] if out.lower().endswith('.mp3') else ['-c:a', 'pcm_s24le']
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', pre, '-af', f'{tone},volume={gain:.2f}dB,{lim}', *codec, out], check=True)
        ok = listen(out)
        if strict and not ok: sys.exit(f'{out} was written, but fix the points above first.')
        return ok and not bad

def loudness(path, chain='anull'):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', f'{chain},ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    return float(re.findall(r'I:\s+(-?[\d.]+|-inf) LUFS', e)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+|-inf) dBFS', e)[-1])

def listen(path):
    """What can be measured in the finished file: loudness, clipping, holes and balance."""
    I, peak = loudness(path); raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
    y = np.frombuffer(raw, np.float32).reshape(-1, 2); x = y.mean(1); h = SR // 20; e = np.array([rms(x[i:i + h]) for i in range(0, len(x) - 4 * SR, h)])
    holes = [round(i * .05, 1) for i in range(20, len(e)) if e[i] < -36]; band = lambda k, f: rms(sosfilt(butter(4, f, k, fs=SR, output='sos'), x)); B = [band('low', 100), band('band', [250, 2500]), band('high', 5000)]
    bad = []
    if peak > -.3: bad.append(f'peak {peak} dBFS is too high')
    if holes: bad.append(f'near silence at {holes[:12]} s')
    if B[0] - B[1] > 9: bad.append('bass is much louder than voice and instruments')
    if B[1] - B[2] > 24: bad.append('dull: very little above 5 kHz')
    print(f'--- file: {len(y) / SR / 60:.2f} min, {I} LUFS, true peak {peak} dBFS, low/mid/high {B[0]:.0f}/{B[1]:.0f}/{B[2]:.0f} dB'); [print('  FIX:', b) for b in bad]
    if not bad: print('  measurements OK. The feel still needs a human ear.')
    return not bad
