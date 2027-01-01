---
name: edit-video
description: Make or edit teasers, promos, reels and clips with real motion, beat-synced cuts, sound design and frame checks. Use for ادیت ویدیو, تیزر, ریلز, موشن or any request to create or edit a video.
---

# Edit video

A good video has an idea, tension and release, and something happening on the beat all the time. Still pictures with a slow zoom and a fade are a slideshow, not a video.

The kit in this skill's `scripts` folder draws scenes in Chrome frame by frame, so 3D, type, particles and real footage are all exact and on the beat. Use it unless the project already has its own video system. Work in a new folder with your files beside the scene.

## 1. Know the material

- Look at every picture and at stills from every clip before planning. Note the strongest moment of each clip in seconds.
- For a site or app, capture the real thing: `node render.js capture URL page.jpg --size 1080x1920 --full --hide ".cookie,.chat"`. Never invent screens or claims.
- Sound: with a given song, run `run.ps1 beats.py song.mp3` and use its BPM, offset and drops. Without one, compose with `sound.py`.

## 2. Write the plan first

Make `plan.md` with one row per shot: beats from and to, what is seen, how it moves, words on screen, sound on the cut. Check it:

- One sentence for the idea. What does the viewer feel at the start, and what changes?
- The first 2 seconds raise a question or hit hard. No logo intro.
- Tension, a moment of silence, then the biggest hit. Later a second surprise, such as a false ending or a burst of very short shots.
- Shots last 0.3 to 3 seconds, with varied lengths. Every shot has its own movement; neighbours do not repeat the same one.
- At most 4 words at a time, large, on screen at least 0.7 seconds. One font with real Persian letters.
- Every cut and hit is on a beat, and the largest ones have a sound.
- Length: what the user asked. Otherwise 15 to 35 seconds.

## 3. Build

Start from a proven level. `example-teaser.html` and `example-music.py` rebuild a teaser that worked very well: quiet typed lines, silence, a page crashing in on the drop, a wall of screens, whip pans, a mood change, a false ending, a machine-gun burst, then the logo hit. Read them and `shots.js` before writing.

`shots.js` holds those shots ready to use: `typed`, `punch`, `landing`, `whips`, `wall`, `reveal`, `spinCard`, `rapid`, `logoHit`. Give them the current subject's pictures and words. A straight copy is not enough: design at least three shots of your own around what is special in this subject (a wheel that really spins, a counter that runs, a product that opens), at the same level of depth and impact.

`scene.html` loads `/kit/stage.js`, then `/kit/shots.js`, inside `<body>`. Your own shot is a pure function of time:

```html
<script>
setBeat(150);
scene(0, B(8), box => { const w = word(box, 'حالا ببین.', { y: .48 }); return t => hit(w, t, B(4), B(8)); });
flash(B(8));
scene(B(8), B(12), box => { const g = panel(box, 'page.jpg', 900, 1600), w = word(box, 'همه‌چیز توشه', { y: .8 });
  return t => { const x = snap(prog(t, B(8), B(10))), [sx, sy] = shake(t, B(8));
    g.scroll(easeInOut(prog(t, B(8), B(12))) * 700);
    place(g, { x: sx, y: sy - 160, z: mix(1000, -160, x), rx: mix(-50, 14, x), ry: mix(0, -14, x), rz: 4 }); hit(w, t, B(9), B(12)); }; });
finish(B(12));
</script>
```

- Footage: `node render.js frames clip.mp4 frames/a --from 2 --to 6`, then `clip(box, 'frames/a', count)`. Use `ramp` for speed changes that land on a beat, and `zoom`, `x`, `y`, `rot` for punch-ins that follow the subject. Match colour between clips with `filter`.
- Movement starts fast and settles (`snap`), or gathers speed into the next cut (`easeIn`). Keep a small drift after it settles. Never linear, never a plain fade between every shot.
- Use depth: background, subject, text and particles move by different amounts.
- Music: a Python file with `from sound import Track`, run through `run.ps1`. Same BPM as the scene. Put `boom`, `whoosh`, `riser` and `silence` on the same beats as the picture.
- For horizontal and vertical versions, use `WIDE`, `W` and `H` to compose each one. Do not crop one into the other.

## 4. Look, fix, then render

0. While designing, check single moments with `node render.js stills scene.html 1.2,3.4`; it is much faster than the full sheet.
1. `node render.js sheet scene.html --size 1080x1920` makes `sheet.jpg`: the start, middle and end of every shot. Open it and look. Find text outside the frame or over a face, empty or too dark shots, two shots that look alike, and unreadable words. Fix and repeat at least once.
2. Rework the two weakest shots before rendering.
3. `node render.js video scene.html out.mp4 --audio music.wav --size 1080x1920`. It is slow (often 5 to 20 frames a second), so run it in the background with a long timeout and one render at a time. For the final file add `--blur`: real motion blur, about 4 times slower. Preview without it.
4. `node check.js out.mp4 --bpm 150`, then open `check.jpg`. Fix every FIX line, unless it describes something you planned.

Deliver the finished file. Say what you checked, and that you saw frames and measured the sound but did not watch or hear it like a person would.
