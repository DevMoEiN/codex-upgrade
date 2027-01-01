"""separate.py ROOT [song ...]  Split each song into vocals, drums, bass, other. Finished songs are skipped."""
import subprocess, sys, time, os
from common import *
import soundfile as sf, torch
from demucs.pretrained import get_model
from demucs.apply import apply_model
root = sys.argv[1]; p = project(root)
torch.set_num_threads(max(2, (os.cpu_count() or 4) - 2))
model = None
for n in songs(p, sys.argv[2:]):
    if all(os.path.exists(f'{root}/stems/{n}/{s}.wav') for s in STEMS): print(n, 'already separated'); continue
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p['songs'][n]['file'], '-map', '0:a:0', '-ac', '2', '-ar', str(SR), f'{root}/in/{n}.wav'], check=True)
    if model is None: model = get_model('htdemucs'); model.eval()
    t = time.time(); x = torch.from_numpy(sf.read(f'{root}/in/{n}.wav', dtype='float32')[0].T.copy())
    r = x.mean(0); mu, sd = r.mean(), r.std() + 1e-8
    with torch.no_grad(): out = apply_model(model, ((x - mu) / sd)[None], shifts=0, overlap=.2, split=True)[0] * sd + mu
    os.makedirs(f'{root}/stems/{n}', exist_ok=True)
    for s, a in zip(model.sources, out): sf.write(f'{root}/stems/{n}/{s}.wav', a.numpy().T, SR, subtype='FLOAT')
    print(n, 'separated in', round(time.time() - t), 's', flush=True)
