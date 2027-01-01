---
name: remix-music
description: Make a real remix or mashup from songs, with separated vocals, matched tempo and key, bass swaps, drops and lyric-aware switches. Use for ریمیکس, مشاپ, میکس آهنگ or any request to mix songs.
---

# Remix music

A remix is one new track. A voice from one song sings over the beat of another, the best lines answer each other, and energy rises and falls on purpose. Whole songs played one after another with crossfades are a playlist, not a remix.

The scripts in this skill's `scripts` folder do the signal work. Your job is the musical choices. Use the scripts; do not write a simpler mixer. Run everything through `run.ps1`:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "<skill>\scripts\run.ps1" analyze.py work
```

If the toolkit is missing, `setup.ps1` builds it (about 1.5 GB). Ask before that download. The songs are the user's to choose; once they have said what they want, do not question it again.

## 1. Prepare

Create `work/project.json`, with short ASCII song names:

```json
{"bpm": 100, "songs": {"a": {"file": "D:/music/one.mp3", "semitones": 0}, "b": {"file": "D:/music/two.mp3", "semitones": -2}}}
```

1. `separate.py work`: often about 5 minutes per song without a strong computer. Run it in the background, tell the user, and continue with other work. Finished songs are skipped. Run at most two at once.
2. `analyze.py work`: tempo, first bar, key, energy per bar, bass notes and repeated vocal bars. Full tables are in `work/an/*.txt`. Read them.
3. Choose the common tempo so most voices change less than 10%, 15% at the very most. Half and double time count as the same tempo. Choose `semitones` between -3 and +3 so the bass notes of the songs share a key or its relative or neighbouring key. The bass-note table is more reliable than the key guess.
4. `align.py work`: must print OK for every song. If a song is not aligned, set its `"bpm"` or shift it with `"beat": 1` to `3` in `project.json`, then repeat steps 2 and 4.
5. `lyrics.py work fa`: the words with bar numbers. They are approximate, and sung parts can come out as "music". Use them to find line starts, hooks and words that connect two songs.

## 2. Write the arrangement down first

Make `work/plan.md` with one row per 2 to 8 bars: time, whose voice and which bars, whose beat, what changes, why this switch works (shared word, answer, same melody, surprise). Then check it:

- Open with a recognisable hook in the first 10 seconds, filtered or bare, then a drop.
- Every singer gets 10 to 25 seconds at a time and comes back later. Something changes every 4 to 8 bars.
- At least half the singing is over another song's beat.
- One lead voice and one bass at a time. The bass changes exactly on a bar line.
- Two valleys at least: remove drums and bass, let a voice stand alone, build for 2 bars, drop.
- Voices enter and leave between lines, never inside a word.
- The finale brings back every hook, 2 bars each, over one continuous beat.
- Length: what the user asked. Otherwise 4 to 6 minutes, never over 10.

## 3. Build it

Write `work/remix.py` with `mixkit.py`. Read the docstrings there. Positions are bars; bar numbers of a song are those in its analysis table.

```python
import sys
from mixkit import Mix
m = Mix('work', bars=96)
m.vox('a', 0, 4, 0, rev=.35); m.beat('a', 0, 4, 0, parts='o', o=3, sweep=('low', 350, 9000))  # filtered hook
m.drop(4)                                                    # riser, then impact on bar 4
m.beat('b', 28, 4, 4, o=3); m.vox('a', 36, 4, 4)             # voice of a over the beat of b
m.fill('a', 37.25, 7.75)                                     # roll on the last beat before a switch
m.beat('b', 20, 6, 8, parts='o', o=5, rev=.25); m.vox('b', 20, 8, 8, rev=.28); m.build(14); m.drop(16, 2)  # valley
m.finish('Remix.mp3')
```

`finish` refuses an arrangement that is a playlist, has two basses or lead voices together, or has a hole, then masters to -12 LUFS and measures the file. Fix what it prints. Do not pass `strict=False` to get past it unless that moment is intended.

## 4. Improve it once

The first version that passes is a draft. Go through the printed sections and rework the three weakest: a switch with no reason, a section that repeats an earlier one, a drop without a real quiet part before it. Run `lyrics.py`-style transcription or listen to levels again only where you changed something.

Deliver the MP3 and a short table: time, voice, beat, special moment. Say that you measured the timing and levels but cannot hear it, and ask which switch they would change. Keep `work`, so a change takes minutes.
