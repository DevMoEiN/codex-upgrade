"""Shared grid and file helpers. A bar is a whole number of samples, so nothing drifts."""
import json, os, sys
sys.stdout.reconfigure(encoding='utf-8')
SR = 44100
STEMS = ('vocals', 'drums', 'bass', 'other')
NOTES = 'C C# D D# E F F# G G# A A# B'.split()

def project(root):
    p = json.load(open(f'{root}/project.json', encoding='utf-8'))
    for d in ('in', 'stems', 'st', 'an'): os.makedirs(f'{root}/{d}', exist_ok=True)
    return p

def grid(bpm):
    """Return (samples per bar, exact BPM of that grid)."""
    bar = round(SR * 240 / bpm / 16) * 16
    return bar, SR * 240 / bar

def songs(p, names):
    bad = [n for n in names if n not in p['songs']]
    if bad: sys.exit(f'Not in project.json: {bad}')
    return names or list(p['songs'])
