/* Finished shots at the level to aim for. Load after stage.js. from and to are beats.
   Set the look once: look({accent, dark, font}). Every shot accepts pictures and words of the current subject.
   Copy a shot into your scene and change it whenever the subject deserves something of its own. */
const LOOK = { accent: '#8a2be2', soft: '#c084fc', dark: '#05010d' };
const look = o => { Object.assign(LOOK, o); if (o.font) stage.style.fontFamily = o.font; };
const PX = WIDE ? -W * .19 : 0, PY = WIDE ? 0 : -H * .1, PW = WIDE ? W * .78 : W * .84, PH = WIDE ? H * .89 : H * .83;
const fill = (box, bg) => el(`<div class="fill" style="background:${bg}"></div>`, box);
const shade = box => fill(box, WIDE ? 'linear-gradient(270deg,#000 6%,#000000d8 28%,#0000 62%)' : 'linear-gradient(0deg,#000 8%,#000000d8 28%,#0000 58%)');
/* Caption beside (wide) or under (tall) a panel. */
const caption = (box, text, o = {}) => { const d = word(box, text, { y: WIDE ? .42 : .75, width: WIDE ? .42 : .88, max: WIDE ? H * .2 : W * .21, ...o }); if (WIDE && !o.center) { d.style.left = '52%'; d.style.right = '4%'; } return d; };
const spread = (a, b, n, i) => a + (b - a) * i / n;

/* Typed line on black with a cursor. Opening, false ending, last line. */
const typed = (from, to, text, o = {}) => scene(B(from), B(to), box => {
  const d = el(`<div class="word" style="top:${(o.y ?? .48) * 100}%;font-size:${o.size ?? (WIDE ? 104 : 80)}px;font-weight:800;transform:translateY(-50%)"><span></span><i style="display:inline-block;width:.45em;height:.95em;margin-right:.16em;vertical-align:-.14em;background:${LOOK.soft}"></i></div>`, box), done = from + (to - from) * .55;
  return t => { d.firstChild.textContent = text.slice(0, Math.round(text.length * prog(t, B(from), B(done)))); d.lastChild.style.opacity = t < B(done) || Math.floor((t - B(done)) / BEAT * 1.4) % 2 === 0 ? 1 : 0; d.style.transform = `translateY(-50%) scale(${1 + prog(t, B(from), B(to)) * .06})`; };
});
/* One or more words alone on black, each landing on its beat, with growing pressure before a drop. */
const punch = (from, to, list, o = {}) => scene(B(from), B(to), box => {
  if (o.glow) fill(box, `radial-gradient(ellipse at 50% 50%,${o.glow} 0,#000 75%)`); const ws = list.map(x => word(box, x, { y: .49, width: .82, max: WIDE ? 300 : 230 }));
  return t => ws.forEach((w, i) => { const a = B(spread(from, to, list.length, i)), b = B(spread(from, to, list.length, i + 1)); hit(w, t, a, b, { from: 1.3 }); if (t >= a && t < b) w.firstChild.style.transform = `scale(${1 + easeIn(prog(t, a, b)) * (o.push ?? .12)})`; });
});
/* The big landing: a page falls in from the camera, settles in 3D, scrolls, then flies past. */
const landing = (from, to, src, lines, o = {}) => scene(B(from), B(to), box => {
  fill(box, `radial-gradient(circle at ${WIDE ? 31 : 50}% 42%,${LOOK.accent}66 0,${LOOK.dark} 48%,#000 80%)`); const g = panel(box, src, PW, PH), s = shade(box), ws = lines.map(x => caption(box, x)), lead = Math.min(.5, (to - from) / 6);
  return t => { const x = snap(prog(t, B(from), B(from + 1.1))), d = prog(t, B(from), B(to)), out = easeIn(prog(t, B(to - .45), B(to))), [sx, sy] = shake(t, B(from), 26); g.scroll(easeInOut(d) * (o.scroll ?? H * .4));
    place(g, { x: PX + sx, y: PY + sy, z: mix(1100, -160, x) + out * 1300, rx: mix(-50, 16, x) - d * 8, ry: mix(0, WIDE ? 22 : -14, x) + d * (WIDE ? -8 : 10), rz: mix(16, WIDE ? -3 : 4, x) });
    ws.forEach((w, i) => hit(w, t, B(spread(from + lead, to, ws.length, i)), B(spread(from + lead, to, ws.length, i + 1)))); };
});
/* Whip: each picture swings in from the other side with its own word. */
const whips = (from, to, items) => scene(B(from), B(to), box => {
  fill(box, `radial-gradient(circle at 50% 40%,${LOOK.accent}55 0,#000 70%)`); const g = items.map(([src]) => panel(box, src, PW * 1.04, PH)); shade(box); const ws = items.map(([, x]) => caption(box, x));
  return t => items.forEach((it, i) => { const a = B(spread(from, to, items.length, i)), b = B(spread(from, to, items.length, i + 1)), on = t >= a && t < b, s = i % 2 ? -1 : 1; g[i].style.visibility = on ? 'visible' : 'hidden'; if (on) { const x = snap(prog(t, a, a + BEAT * .8)), d = prog(t, a, b); g[i].scroll((it[2] ?? 100) + d * 120); place(g[i], { x: mix(s * W * 1.2, PX, x), y: PY - d * 30, z: mix(500, 0, x) + d * 90, rx: 6, ry: mix(s * 60, s * (WIDE ? 14 : 9), x) - d * s * 5, rz: mix(s * 12, s * -2, x) }); } hit(ws[i], t, a + BEAT * .2, b); });
});
/* A tilted moving wall of many pictures. Needs 6 or more different ones to look rich. */
const wallOf = (box, srcs, cols, cw, ch) => { const w = el('<div style="position:absolute;left:50%;top:50%;display:flex;gap:26px;direction:ltr"></div>', box); for (let c = 0; c < cols; c++) { const k = el('<div style="display:flex;flex-direction:column;gap:26px"></div>', w); for (let r = 0; r < (WIDE ? 9 : 7); r++) el(`<img src="${srcs[(c * 5 + r) % srcs.length]}" width="${cw}" height="${ch}" style="display:block;object-fit:cover;object-position:top;border-radius:18px;box-shadow:0 0 0 2px #ffffff18">`, k); } return w; };
const wall = (from, to, srcs, text) => scene(B(from), B(to), box => {
  const w = wallOf(box, srcs, WIDE ? 5 : 4, WIDE ? 620 : 430, WIDE ? 388 : 760), cols = [...w.children]; fill(box, 'radial-gradient(ellipse at 50% 50%,#000d 0,#0007 42%,#0000 78%)'); const x = word(box, text, { y: .5, max: 260 });
  return t => { const d = prog(t, B(from), B(to)), sp = easeIn(d) * 1500 + d * 500; w.style.transform = `translate(-50%,-50%) rotateX(${mix(38, 24, d)}deg) rotateZ(${mix(-20, -11, d)}deg) scale(${mix(1.5, 1.06, snap(prog(t, B(from), B(from + 1.4)))) + easeIn(prog(t, B(to - .6), B(to))) * .6})`; cols.forEach((c, i) => c.style.transform = `translateY(${(i % 2 ? 1 : -1) * (sp - 900)}px)`); hit(x, t, B(from + (to - from) * .3), B(to)); };
});
/* An object with a transparent background: drops in, trembles, then bursts open on its own beat. after = second picture (optional). */
const reveal = (from, to, before, after, words2, o = {}) => scene(B(from), B(to), box => {
  const glow = fill(box, ''), cy = WIDE ? .5 : .42, cx = WIDE ? .3 : .5, z = o.size ?? (WIDE ? H * .76 : W * .87), mk = s => el(`<img src="${s}" style="position:absolute;width:${z}px;left:${cx * 100}%;top:${cy * 100}%">`, box), a = mk(before), b = after ? mk(after) : a, c = el(`<canvas width="${W}" height="${H}"></canvas>`, box).getContext('2d'), ws = words2.map(x => caption(box, x)), mid = o.open ?? (from + to) / 2;
  return t => { const op = t >= B(mid), q0 = prog(t, B(from), B(mid)), amp = easeIn(q0) * 26; if (a !== b) { a.style.visibility = op ? 'hidden' : 'visible'; b.style.visibility = op ? 'visible' : 'hidden'; } const e = op ? b : a, f = t / BEAT;
    e.style.transform = op ? `translate(-50%,-50%) scale(${mix(1.36, 1.02, snap(prog(t, B(mid), B(mid + .8)))) + prog(t, B(mid), B(to)) * .05})` : `translate(-50%,-50%) translate(${Math.sin(f * 70) * amp}px,${(1 - overshoot(prog(t, B(from), B(from + .5)))) * -H * .5 + Math.cos(f * 57) * amp * .5}px) rotate(${Math.sin(f * 49) * amp * .22}deg) scale(${1 + q0 * .1})`;
    glow.style.background = `radial-gradient(circle at ${cx * 100}% ${cy * 100}%,${LOOK.accent} 0,#0000 ${op ? 62 - 14 * prog(t, B(mid), B(mid + 1)) : 18 + q0 * 26}%)`; c.clearRect(0, 0, W, H); burst(c, 170, 1, W * cx, H * cy, t - B(mid), o.colors ?? [LOOK.soft, '#ffd45e', '#fff', LOOK.accent]);
    ws.forEach((w, i) => hit(w, t, B(i ? spread(mid, to, ws.length - 1, i - 1) : from + .25), B(i ? spread(mid, to, ws.length - 1, i) : ws.length > 1 ? mid : to))); };
});
/* A card spinning in from far away with a moving shine. */
const spinCard = (from, to, src, lines, o = {}) => scene(B(from), B(to), box => {
  fill(box, `radial-gradient(circle at ${WIDE ? 31 : 50}% ${WIDE ? 50 : 42}%,${LOOK.accent}aa 0,${LOOK.dark} 44%,#000 76%)`); const c = el(`<div class="panel" style="width:${o.width ?? 900}px;border-radius:34px"><img src="${src}"><div class="fill"></div></div>`, box), ws = lines.map(x => caption(box, x));
  return t => { const x = snap(prog(t, B(from), B(from + 1.4))), ry = mix(-250, -20, x) + Math.sin((t / BEAT - from - 1) * .75) * 24 * x; place(c, { x: PX, y: PY + Math.sin(t / BEAT * 1.3) * 14, z: mix(-900, 60, x) + easeIn(prog(t, B(to - .5), B(to))) * 1500, rx: mix(40, 10, x), ry, rz: mix(-26, -7, x) }); c.lastChild.style.background = `linear-gradient(115deg,#fff0 ${ry * 2 + 60}%,#ffffff59 ${ry * 2 + 72}%,#fff0 ${ry * 2 + 84}%)`; ws.forEach((w, i) => hit(w, t, B(spread(from + .6, to, ws.length, i)), B(spread(from + .6, to, ws.length, i + 1)))); };
});
/* Machine-gun cuts, faster and faster: 4 half beats, then quarter beats. Returns the cut beats for the sound. */
const rapid = (from, to, srcs) => { const cuts = []; let b = from; while (b < to - 1e-6) { cuts.push(b); b += b - from < (to - from) / 2 - 1e-6 ? .5 : .25; }
  cuts.forEach((c, i) => scene(B(c), B(cuts[i + 1] ?? to), box => { const g = panel(box, srcs[i % srcs.length], W * 1.12, H * 1.25), s = i % 2 ? 1 : -1; return t => { const u = t - B(c); g.scroll(u * 420); place(g, { y: H * .03, z: mix(260, 0, snap(clamp(u / .18))) + u * 320, rx: s * 4, ry: s * (9 - u * 20), rz: s * mix(7, 2.5, snap(clamp(u / .2))), s: 1 + i * .012 }); }; })); return cuts; };
/* The logo. Before the hit it draws itself (inline SVG) or glows out of the dark, then lands with rings, particles and drifting dust.
   logo: '<svg ...>' text or a picture path. lines: [[text, beat, {y, width, color}], ...] */
const logoHit = (from, land, to, logo, lines = [], o = {}) => scene(B(from), B(to), box => {
  const w = o.wall ? wallOf(box, o.wall, WIDE ? 6 : 4, WIDE ? 560 : 420, WIDE ? 350 : 740) : null, dk = fill(box, 'radial-gradient(ellipse at 50% 45%,#000000f5 0,#05010df0 45%,#000000b8 100%)'), gl = fill(box, ''), c = el(`<canvas width="${W}" height="${H}"></canvas>`, box).getContext('2d');
  const ly = o.y ?? (WIDE ? .31 : .36), lh = o.height ?? (WIDE ? H * .4 : H * .36), inline = /^\s*<svg/i.test(logo), lo = el(`<div style="position:absolute;left:50%;top:${ly * 100}%;height:${lh}px">${inline ? logo : `<img src="${logo}" style="height:100%">`}</div>`, box), sv = inline && lo.firstElementChild; if (sv) sv.style.cssText = `height:${lh}px;display:block;overflow:visible`;
  const ps = sv ? [...sv.querySelectorAll('path,polygon,circle,rect')].map(p => ({ p, len: p.getTotalLength(), fill: p.getAttribute('fill') })) : [], ws = lines.map(([x, , k]) => word(box, x, { y: .63, width: .7, ...k }));
  return t => { const pre = t < B(land), black = t >= B(land - .35) && pre, x = snap(prog(t, B(land), B(land + 1.1))), [sx, sy] = shake(t, B(land), 30), u = (t - B(land)); for (const e of [w, dk, gl]) if (e) e.style.visibility = pre ? 'hidden' : 'visible'; lo.style.visibility = black ? 'hidden' : 'visible';
    ps.forEach(({ p, len, fill: f }, i) => { if (pre) p.style.cssText = `fill:none;stroke:${LOOK.soft};stroke-width:2.4;stroke-dasharray:${len};stroke-dashoffset:${len * (1 - easeInOut(prog(t, B(from + .2 + i * .1), B(land - .5))))}`; else p.style.cssText = f ? '' : 'fill:#fff'; }); if (!sv) lo.style.opacity = pre ? easeIn(prog(t, B(from), B(land - .4))) * .35 : 1;
    lo.style.transform = `translate(-50%,-50%) translate(${sx}px,${sy}px) scale(${pre ? .94 + prog(t, B(from), B(land)) * .06 : mix(1.75, 1, x) + prog(t, B(land + 1), B(to)) * .04})`; lo.style.filter = `drop-shadow(0 0 ${pre ? 22 : mix(120, 34, x)}px ${LOOK.soft})`;
    if (!pre) { if (w) w.style.transform = `translate(-50%,-50%) rotateX(26deg) rotateZ(-12deg) translateY(${u * -34}px) scale(1.25)`; gl.style.background = `radial-gradient(circle at 50% ${ly * 100}%,${LOOK.accent} 0,#0000 ${mix(85, 46 + 3 * Math.sin(t / BEAT * Math.PI / 2), x)}%)`; gl.style.opacity = mix(1, .55, x); }
    c.clearRect(0, 0, W, H); if (!pre) { const k = prog(t, B(land), B(land + 2.6)); if (k < 1) for (let j = 0; j < 3; j++) { c.globalAlpha = .8 * (1 - k); c.strokeStyle = j ? LOOK.soft : '#fff'; c.lineWidth = j ? 5 : 9; c.beginPath(); c.arc(W / 2, H * ly, easeOut(k) * H * .85 * (1 - j * .16), 0, 7); c.stroke(); } c.globalAlpha = 1; burst(c, 220, 50, W / 2, H * ly, u, [LOOK.soft, '#fff', LOOK.accent, '#ff5fa8'], 1700);
      c.fillStyle = LOOK.soft; for (let i = 0; i < 70; i++) { c.globalAlpha = (.15 + .5 * rnd(i + 4)) * prog(t, B(land + 1), B(land + 3)); const s = 1.5 + rnd(i + 2) * 3.5; c.fillRect(rnd(i + 31) * W + Math.sin(t + i) * 18, (rnd(i) * H - u * (20 + rnd(i + 9) * 60) + H * 9) % H, s, s); } c.globalAlpha = 1; }
    ws.forEach((d, i) => hit(d, t, B(lines[i][1]), B(to), { from: 1.5 })); };
});
