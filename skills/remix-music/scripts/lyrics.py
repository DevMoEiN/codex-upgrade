"""lyrics.py ROOT LANG [song ...]  Transcribe the aligned vocals. Times are printed as bar numbers of the aligned song.
Needs ffmpeg with the whisper filter and the model from setup.ps1. Text is approximate."""
import os, re, subprocess, sys
from common import *
root, lang = sys.argv[1:3]; p = project(root); BAR, _ = grid(p['bpm']); kit = os.environ.get('REMIX_TOOLKIT') or os.path.expanduser('~/.codex/remix-toolkit')
if not os.path.exists(f'{kit}/whisper.bin'): sys.exit(f'No model at {kit}/whisper.bin. Run setup.ps1, or choose the lines from the hook candidates.')
for n in songs(p, sys.argv[3:]):
    out = f'{root}/an/{n}.srt'; esc = lambda x: os.path.abspath(x).replace('\\', '/').replace(':', '\\\\:').replace("'", "\\\\\\'")   # ffmpeg reads the option twice
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{root}/st/{n}/vocals.wav', '-af', f'highpass=f=120,aresample=16000,whisper=model={esc(kit + "/whisper.bin")}:language={lang}:queue=20:destination={esc(out)}:format=srt', '-f', 'null', '-'], check=True)
    text = open(out, encoding='utf-8', errors='replace').read()
    sec = lambda s: sum(float(x) * m for x, m in zip(s.replace(',', '.').split(':'), (3600, 60, 1)))
    lines = [f'bar {sec(a) * SR / BAR - 1:6.2f} - {sec(b) * SR / BAR - 1:6.2f}  {" ".join(t.split())}' for a, b, t in re.findall(r'([\d:,.]+) --> ([\d:,.]+)\s*\n(.*?)(?=\n\s*\n|\Z)', text, re.S)]
    open(f'{root}/an/{n}.lyrics.txt', 'w', encoding='utf-8').write('\n'.join(lines)); print('##', n); print('\n'.join(lines), flush=True)
