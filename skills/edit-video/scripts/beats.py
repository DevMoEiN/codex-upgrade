"""beats.py song.mp3 [--bpm N]  Tempo, first beat, bars and energy of a song, for cutting pictures to it."""
import subprocess, sys, numpy as np
# A hit shows up as it enters the analysis window, hence F * .75 in the times.
SR = 22050; a = sys.argv; raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', a[1], '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout; y = np.frombuffer(raw, np.float32)
H = 64; F = 256; n = (len(y) - F) // H; f = np.fft.rfftfreq(F, 1 / SR); w = np.hanning(F); D = []; prev = None
for i in range(0, n, 4096):
    X = np.log1p(100 * abs(np.fft.rfft(y[np.arange(i, min(n, i + 4096))[:, None] * H + np.arange(F)] * w, axis=1))); Z = np.vstack([X[:1] if prev is None else prev, X]); D.append(np.maximum(0, np.diff(Z, axis=0))); prev = X[-1:]
D = np.vstack(D); t = (np.arange(len(D)) * H + F * .75) / SR; al = D.mean(1); al = al - np.convolve(al, np.ones(345) / 345, 'same'); low = D[:, f < 150].mean(1)
S = lambda b: abs(np.exp(-2j * np.pi * t * b / 60) @ al); g = np.arange(70, 180, .1); s = np.array([S(b) + .5 * S(2 * b) for b in g]); top = float(a[a.index('--bpm') + 1]) if '--bpm' in a else float(g[s.argmax()])
for w, st in ((.8, .02), (.03, .001)):      # finer pulses give a sharper tempo
    g = np.arange(top - w, top + w, st); top = float(g[np.argmax([S(b) / 2 + S(2 * b) + S(4 * b) for b in g])])
if abs(top - round(top * 2) / 2) < .03: top = round(top * 2) / 2      # studio tempos are nearly always whole or half numbers
bpm = top; B = 60 / bpm
# exact phase from the 16th-note grid, then the 16th that carries the beat
q = B / 4; ph = ((-np.angle(np.exp(-2j * np.pi * t * 4 / B) @ al) / 2 / np.pi) % 1) * q
first_frame = lambda sec: max(0, int((sec * SR - F * .75) / H)); z = lambda x: (x - x.mean()) / (x.std() + 1e-9); mid = D[:, (f > 200) & (f < 5000)].mean(1)
slot = lambda x: (lambda v: np.array([v[k::16].mean() for k in range(16)]))(np.array([x[first_frame(ph + k * q - .03):first_frame(ph + k * q + .04) + 1].max(initial=0) for k in range(int((len(y) / SR - ph) / q) // 16 * 16)]))
L, M, A = z(slot(low)), z(slot(mid)), z(slot(al))      # average bar in 16ths: kick on 1, snare on 2 and 4, beats stronger than what lies between
R = lambda x, o, k: x[(o + k) % 16]; score = [1.5 * R(L, o, 0) + R(M, o, 4) + R(M, o, 12) - R(M, o, 0) - R(M, o, 8) + .5 * sum(R(A, o, k) - R(A, o, k + 2) for k in (0, 4, 8, 12)) + .4 * sum(R(L, o, k) + R(M, o, k) - R(L, o, k + 1) - R(M, o, k + 1) for k in range(0, 16, 2)) for o in range(16)]
t1 = ph + int(np.argmax(score)) * q
gap = sorted(score)[-1] - max(v for k, v in enumerate(score) if (k - int(np.argmax(score))) % 4); print('beat position:', 'clear' if gap > 5 else 'UNSURE. Check it: compare with the start of a sung line; other choices are 1 to 3 sixteenths later')
print(f'bpm {bpm:.2f}  offset {t1:.3f}  (in the scene: setBeat({bpm:.2f}, {t1:.3f}); a bar is 4 beats = {4 * B:.3f} s)\nIf the pulse feels half or double, run again with --bpm.')
e = [20 * np.log10(np.sqrt(np.mean(y[int((t1 + k * 4 * B) * SR):int((t1 + (k + 1) * 4 * B) * SR)] ** 2)) + 1e-6) for k in range(int((len(y) / SR - t1) / 4 / B))]; jump = sorted(range(1, len(e)), key=lambda k: e[k] - e[k - 1], reverse=True)[:6]
print('bar:second:loudness ', ' '.join(f'{k}:{t1 + k * 4 * B:.1f}:{x:.0f}' for k, x in enumerate(e))); print('likely drops (biggest rise): ' + ', '.join(f'bar {k} at {t1 + k * 4 * B:.2f}s (+{e[k] - e[k - 1]:.0f} dB)' for k in sorted(jump) if e[k] - e[k - 1] > 1.5))
