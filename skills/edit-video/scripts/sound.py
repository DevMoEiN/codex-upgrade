"""Music and sound design on the same beat grid as the picture. Positions are beats.

    from sound import Track
    s = Track(bpm=150, beats=80)
    s.heartbeat(0); s.riser(12, 15.5); s.silence(15.5, 16); s.boom(16)
    s.groove(16, 16, roots=[29, 29, 25, 28]); s.riff([77, None, 80, 77], 16)
    s.whoosh(24); s.save('music.wav')
    s.sample('impact.mp3', 16, .6)      # any sound file of your own
"""
import re, subprocess, numpy as np, wave
SR = 44100
note = lambda m: 440 * 2 ** ((m - 69) / 12)
T = lambda d: np.arange(int(SR * d)) / SR
def filt(x, lo=0, hi=20000):
    f = np.fft.rfftfreq(x.shape[-1], 1 / SR) + 1e-6; g = (1 / (1 + (lo / f) ** 4) if lo else 1) / (1 + (f / hi) ** 4); return np.fft.irfft(np.fft.rfft(x, axis=-1) * g, x.shape[-1], axis=-1)

class Track:
    def __init__(s, bpm, beats, seed=7):
        s.beat = 60 / bpm; s.n = int(round(SR * s.beat * beats)); s.rng = np.random.default_rng(seed); s.bus = {k: np.zeros((2, s.n)) for k in ('drum', 'bass', 'mus', 'fx')}; s.kicks = []; s.mutes = []
        t = T(.32); x = np.sin(2 * np.pi * np.cumsum(48 + 150 * np.exp(-t * 38)) / SR) * np.exp(-t * 9); x[:200] += s.rng.normal(size=200) * .3 * np.linspace(1, 0, 200); s._kick = np.tanh(x * 3) * .9
        t = T(.28); s._clap = filt(s.rng.normal(size=(2, len(t))), 900, 7000) * sum(np.where(t >= o, np.exp(-(t - o) * (90 if o < .02 else 17)), 0) for o in (0, .011, .022)) * .55
    def put(s, bus, x, b, v=1., pan=0.):
        i = int(round(b * s.beat * SR)); x = np.stack([x * (1 - max(0, pan)), x * (1 + min(0, pan))]) if x.ndim == 1 else x
        if i < 0: x = x[:, -i:]; i = 0
        j = min(s.n, i + x.shape[1])
        if j > i: s.bus[bus][:, i:j] += x[:, :j - i] * v
    def sample(s, path, b, v=1., bus='fx'):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout; x = np.frombuffer(raw, np.float32).reshape(-1, 2).T.astype(float); s.put(bus, x / max(1e-6, abs(x).max()), b, v)
    # hits
    def kick(s, b, v=1.): s.put('drum', s._kick, b, v); s.kicks.append(b)
    def clap(s, b, v=.85): s.put('drum', s._clap, b, v)
    def hat(s, b, v=.3, d=.03): t = T(d * 3); s.put('drum', filt(s.rng.normal(size=len(t)), 8000, 18000) * np.exp(-t / d * 1.6) * .6, b, v, .3)
    def boom(s, b, v=1.): t = T(2.6); x = np.tanh(np.sin(2 * np.pi * np.cumsum(34 + 70 * np.exp(-t * 7)) / SR) * 2.2) * np.exp(-t * 1.7); s.put('fx', x + filt(s.rng.normal(size=(2, len(t))), 60, 3500) * np.exp(-t * 4) * .35, b, v)
    def heartbeat(s, b, v=.8):
        for o, k in ((0, 1), (.24, .7)): t = T(.3); s.put('fx', np.sin(2 * np.pi * np.cumsum(42 + 30 * np.exp(-t * 30)) / SR) * np.exp(-t * 14) * np.minimum(1, t * 400), b + o / s.beat, v * k)
    def tick(s, b, v=.5): t = T(.03); s.put('fx', filt(s.rng.normal(size=len(t)), 1800, 6500) * np.exp(-t * 220), b, v)
    def whoosh(s, b, v=.5, d=.5):
        """Peaks exactly on beat b."""
        t = T(d); u = t / d; x = sum(filt(s.rng.normal(size=(2, len(t))), 250 * 2 ** k, 500 * 2 ** k) * np.exp(-((u * 5 - k) / 1.1) ** 2) for k in range(6)); s.put('fx', x * np.where(u < .8, (u / .8) ** 3, ((1 - u) / .2)), b - d * .8 / s.beat, v)
    def riser(s, a, b, v=.9): t = T((b - a) * s.beat); u = t / t[-1]; x = sum(filt(s.rng.normal(size=(2, len(t))), 200 * 2 ** k, 420 * 2 ** k) * np.exp(-((u * 6 - k) / 1.1) ** 2) for k in range(7)); s.put('fx', (x + np.sin(2 * np.pi * np.cumsum(90 * 2 ** (u * 3.2)) / SR) * .25) * u ** 2, a, v)
    def drone(s, a, b, midi=29, v=.4): t = T((b - a) * s.beat); u = t / t[-1]; x = sum(np.sign(np.sin(2 * np.pi * note(midi) * m * t + i)) * .25 for i, m in enumerate((1, 1.006, 1.5, 2))); s.put('fx', (filt(x, 30, 160) * (1 - u ** 2) + filt(x, 30, 900) * u ** 2) * np.minimum(1, t * 1.2) * np.minimum(1, (t[-1] - t) * 40) * (.35 + .65 * u), a, v)
    # music
    def bass(s, midi, b, d=.3, v=.9, slide=None): t = T(d); f = note(midi); g = f + ((note(slide) if slide else f) - f) * np.exp(-t * 22); x = np.sin(2 * np.pi * np.cumsum(g) / SR); s.put('bass', (np.tanh(x * 3.4) + .25 * np.tanh(8 * x)) * np.minimum(1, t * 300) * np.minimum(1, (d - t) * 60) * np.exp(-t * .9) * .6, b, v)
    def bell(s, midi, b, v=.5, decay=9., pan=0.): d = .34 if decay > 5 else 1.4; t = T(d); f = note(midi); x = sum(a / h * np.sin(2 * np.pi * f * m * h * t + h) for m, a in ((1, 1), (1.504, .75), (2.01, .2)) for h in (1, 3, 5, 7) if f * m * h < 15000); s.put('mus', np.tanh(x * 1.6) * (np.exp(-t * decay) + .35 * np.exp(-t * 45)) * np.minimum(1, (d - t) * 80) * .5, b, v, pan)
    def riff(s, notes, b, v=.5, step=.5, decay=9.):
        for i, m in enumerate(notes):
            if m: s.bell(m, b + i * step, v, decay, .25 * (-1) ** i)
    def pad(s, notes, a, b, v=.055):
        t = T((b - a) * s.beat)
        for m in notes: s.put('mus', filt(np.sign(np.sin(2 * np.pi * note(m) * t)) + np.sign(np.sin(2 * np.pi * note(m) * 1.006 * t)), 120, 1100) * np.minimum(1, t * 3) * np.minimum(1, (t[-1] - t) * 2), a, v)
    def groove(s, at, beats, roots=(29, 29, 25, 28), hats=1, bass=True):
        """Kick on every beat, clap on 2 and 4, hats and bass. roots: MIDI bass note for each bar."""
        for k in range(int(beats)):
            b = at + k; r = roots[(k // 4) % len(roots)] + 12; s.kick(b)
            if k % 4 in (1, 3): s.kick(b + .75, .6)
            if k % 2: s.clap(b)
            for h in range(4 * hats): s.hat(b + h / (4 * hats), .22 if h % 2 else .36, .03 if h % 4 != 2 else .07)
            if bass: s.bass(r, b + .02, .29 * s.beat / .4); s.bass(r + (12 if k % 4 == 3 else 0), b + .5, .16 * s.beat / .4, .75)
    def silence(s, a, b): s.mutes.append((a, b))
    def save(s, path='music.wav', lufs=-13.5):
        rev = lambda x: (lambda ir: np.fft.irfft(np.fft.rfft(x, s.n + ir.shape[1]) * np.fft.rfft(ir, s.n + ir.shape[1]), s.n + ir.shape[1])[:, :s.n] / max(1e-9, np.sqrt((ir ** 2).sum() / 2)))(filt(np.random.default_rng(3).normal(size=(2, int(SR * 1.8))) * np.exp(-T(1.8) * 3.4), 250, 6000))
        duck = np.ones(s.n); L = int(.26 * SR)
        for b in s.kicks:
            i = int(b * s.beat * SR); m = max(0, min(L, s.n - i)); duck[i:i + m] = np.minimum(duck[i:i + m], np.linspace(.25, 1, L)[:m])
        mus = filt(s.bus['mus'], 200, 11000); x = s.bus['drum'] * .85 + s.bus['bass'] * .62 * duck + (mus + rev(mus) * .22) * .62 * (.45 + .55 * duck) + (s.bus['fx'] + rev(filt(s.bus['fx'], 200, 9000)) * .12) * .75; f = int(.012 * SR)
        for a, b in s.mutes: i, j = int(a * s.beat * SR), int(b * s.beat * SR); m = len(x[0, i:i + f]); x[:, i:i + f] *= np.linspace(1, 0, f)[:m]; x[:, i + f:j] = 0
        x = np.tanh(filt(x, 28, 19000) * 1.05); m = min(s.n, int(.5 * SR)); x[:, -m:] *= np.linspace(1, 0, m); x *= .85 / max(1e-9, abs(x).max())
        def write():
            with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x.T * 32767).astype('<i2').tobytes())
        write(); log = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
        loud = float(re.findall(r'I:\s+(-?[\d.]+|-inf) LUFS', log)[-1])
        if loud > lufs: x *= 10 ** ((lufs - loud) / 20); write()
        rms = [20 * np.log10(np.sqrt((x[:, i:i + int(4 * s.beat * SR)] ** 2).mean()) + 1e-6) for i in range(0, s.n, int(4 * s.beat * SR))]; print(path, f'{s.n / SR:.2f} s. Loudness of each 4 beats:', ' '.join(f'{r:.0f}' for r in rms))
