/* Scene kit. Include it in your HTML: <script src="/kit/stage.js"></script>
   Every picture is a pure function of time, so any frame can be drawn on its own.
   Times are in seconds. Use B(n) for the time of beat n. */
const q = new URLSearchParams(location.search), W = +(q.get('w') || 1080), H = +(q.get('h') || 1920), WIDE = W > H;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), prog = (t, a, b) => clamp((t - a) / (b - a)), mix = (a, b, x) => a + (b - a) * x;
const easeOut = x => 1 - (1 - x) ** 4, snap = x => x >= 1 ? 1 : 1 - 2 ** (-11 * x), easeIn = x => x ** 3, easeInOut = x => x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2, overshoot = x => 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2;
const rnd = i => { let x = Math.imul(i + 1, 0x9E3779B1); x ^= x >>> 15; x = Math.imul(x, 0x85EBCA6B); x ^= x >>> 13; return (x >>> 0) / 4294967296; };  // use instead of Math.random
let BEAT = .5, OFFSET = 0; const setBeat = (bpm, offset = 0) => { BEAT = 60 / bpm; OFFSET = offset; }, B = n => OFFSET + n * BEAT;
document.head.insertAdjacentHTML('beforeend', `<style>*{box-sizing:border-box;margin:0}body{background:#000;overflow:hidden}#stage{position:relative;width:${W}px;height:${H}px;overflow:hidden;background:#000;color:#fff}
.scene{position:absolute;inset:0;display:none;overflow:hidden;perspective:1500px}.scene>canvas,.fill{position:absolute;inset:0;width:100%;height:100%}
.word{position:absolute;left:0;right:0;text-align:center;font-weight:900;line-height:1.15;white-space:nowrap;will-change:transform}.word span{display:inline-block}
.panel{position:absolute;left:50%;top:50%;overflow:hidden;border-radius:26px;box-shadow:0 0 0 2px #ffffff1f,0 60px 160px #000;backface-visibility:hidden;will-change:transform}.panel img{display:block;width:100%}
#vignette{position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% 48%,#0000 55%,#000000a0 100%)}#flash{position:absolute;inset:0;opacity:0;background:#fff;pointer-events:none}</style>`);
const stage = document.body.appendChild(Object.assign(document.createElement('div'), { id: 'stage' }));
const el = (html, parent = stage) => { const d = document.createElement('template'); d.innerHTML = html.trim(); return parent.appendChild(d.content.firstChild); };
const scenes = [], words = [], loads = [], flashes = [];

/* scene(from, to, el => t => {...})  Build once, then draw for time t. */
const scene = (a, b, make) => { const box = el('<div class="scene"></div>'); scenes.push([a, b, box, make(box)]); };

/* word(box, text, {y, width, max, color})  Font size fits the given share of the frame. hit() makes it land. */
const word = (box, text, o = {}) => { const d = el(`<div class="word" style="top:${(o.y ?? .5) * 100}%;${o.color ? `color:${o.color}` : ''}"><span></span></div>`, box); d.firstChild.textContent = text; words.push([d, o]); return d; };
const hit = (d, t, a, b, o = {}) => {
  const on = t >= a && t < b; d.style.visibility = on ? 'visible' : 'hidden'; if (!on) return;
  const x = snap(prog(t, a, a + (o.dur ?? .22))), split = (1 - snap(prog(t, a, a + .28))) * (o.split ?? 30), out = o.out ? easeIn(prog(t, b - o.out, b)) : 0;
  d.style.transform = `translateY(-50%) scale(${mix(o.from ?? 1.8, 1, x) * (1 + prog(t, a, b) * .035) + out * .6})`; d.style.opacity = prog(t, a, a + .05) * (1 - out);
  d.style.textShadow = `${split}px 0 #ff2d6fcc,${-split}px 0 #22d3eecc,0 8px 50px #000,0 0 24px #000c`;
};
/* panel(box, src, width, height): a picture or tall page capture as a 3D card. place() moves it, d.scroll(px) scrolls it. */
const panel = (box, src, w, h) => { const d = el(`<div class="panel" style="width:${w}px;height:${h}px"><img src="${src}"></div>`, box); d.scroll = y => d.firstChild.style.transform = `translateY(${-y}px)`; return d; };
const place = (d, { x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, s = 1 } = {}) => d.style.transform = `translate(-50%,-50%) translate3d(${x}px,${y}px,${z}px) rotateX(${rx}deg) rotateY(${ry}deg) rotateZ(${rz}deg) scale(${s})`;

/* clip(box, 'frames/shot1', count, fps): real footage extracted with "render.js frames".
   c.draw(sourceSecond, {zoom, x, y, rot, filter, alpha}) covers the frame. x and y are the focus point, 0 to 1. */
const clip = (box, dir, count, fps = 60) => {
  const cv = el(`<canvas width="${W}" height="${H}"></canvas>`, box), g = cv.getContext('2d'), kept = new Map();
  const load = i => { if (!kept.has(i)) { if (kept.size > 90) kept.delete(kept.keys().next().value); const m = new Image(); m.src = `${dir}/${String(i + 1).padStart(5, '0')}.jpg`; kept.set(i, m.decode().then(() => m)); } return kept.get(i); };
  return { el: cv, seconds: count / fps, draw(sec, o = {}) { const i = clamp(Math.floor(sec * fps + 1e-4), 0, count - 1); pending.push(load(i).then(m => { const z = Math.max(W / m.width, H / m.height) * (o.zoom ?? 1), w = m.width * z, h = m.height * z, fx = o.x ?? .5, fy = o.y ?? .5;
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); g.globalAlpha = o.alpha ?? 1; g.filter = o.filter ?? 'none'; g.translate(W / 2, H / 2); g.rotate((o.rot ?? 0) * Math.PI / 180); g.translate(-W / 2, -H / 2); g.drawImage(m, clamp(W / 2 - w * fx, W - w, 0), clamp(H / 2 - h * fy, H - h, 0), w, h); })); } };
};
/* ramp([[outTime, sourceTime], ...]): speed ramp. Steep parts play fast, flat parts slow. */
const ramp = pts => t => { let i = pts.findIndex(p => t < p[0]); if (i < 0) i = pts.length - 1; i = Math.max(1, i); const [a, x] = pts[i - 1], [b, y] = pts[i]; return mix(x, y, prog(t, a, b)); };
const shake = (t, at, amp = 18) => { const x = t - at; return x < 0 || x > .5 ? [0, 0] : [Math.sin(x * 102) * amp * Math.exp(-x * 12), Math.cos(x * 82) * amp * Math.exp(-x * 12)]; };
const flash = (at, power = .6, color = '#fff') => flashes.push([at, power, color]);
/* burst(ctx, n, seed, x, y, secondsSinceStart, colors, speed): particles. Clear the canvas yourself. */
const burst = (c, n, seed, cx, cy, u, colors, speed = 1300) => { if (u < 0) return; for (let i = 0; i < n; i++) { const a = rnd(seed + i) * 6.283, v = (.25 + rnd(seed + i + 999) ** .6) * speed, al = clamp(1.35 - u * (.9 + rnd(seed + i + 5))); if (al <= 0) continue; const s = 4 + rnd(seed + i + 77) * 12, st = 1 + 3 * Math.exp(-u * 4); c.save(); c.globalAlpha = al; c.fillStyle = colors[i % colors.length]; c.translate(cx + Math.cos(a) * v * (1 - Math.exp(-u * 3.2)), cy + Math.sin(a) * v * (1 - Math.exp(-u * 3.2)) + u * u * 520); c.rotate(a); c.fillRect(-s * st / 2, -s / 4, s * st, s / 2); c.restore(); } };

let pending = [];
/* finish(seconds): call last. */
const finish = (seconds, o = {}) => {
  el('<div id="vignette"></div>'); const fl = el('<div id="flash"></div>');
  // Film grain: one noise tile, moved to a new place 24 times a second. finish(s, { grain: 0 }) turns it off.
  const tile = document.createElement('canvas'); tile.width = tile.height = 512; const tg = tile.getContext('2d'), px = tg.createImageData(512, 512); for (let i = 0; i < px.data.length; i += 4) { px.data[i] = px.data[i + 1] = px.data[i + 2] = rnd(i) * 255; px.data[i + 3] = 255; } tg.putImageData(px, 0, 0);
  const gr = el(`<div style="position:absolute;inset:0;pointer-events:none;mix-blend-mode:overlay;opacity:${o.grain ?? .1};background:url(${tile.toDataURL()})"></div>`); window.DURATION = seconds; window.CUTS = scenes.map(s => s[0]).filter(x => x > 0);
  window.seek = async t => { t += 1e-6; pending = []; for (const [a, b, box, draw] of scenes) { const on = t >= a && t < b; box.style.display = on ? 'block' : 'none'; if (on) draw(t); }
    let m = 0; for (const [at, p, c] of flashes) { const v = t >= at ? p * Math.exp(-(t - at) * 12) : 0; if (v > m) { m = v; fl.style.background = c; } } fl.style.opacity = m; const k = Math.floor(t * 24); gr.style.backgroundPosition = `${Math.floor(rnd(k) * 512)}px ${Math.floor(rnd(k + 7777) * 512)}px`; await Promise.all(pending); };
  window.ready = (async () => { await Promise.all(loads); for (const [d] of words) await document.fonts.load(`900 100px ${getComputedStyle(d).fontFamily}`, d.textContent); await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode()));
    for (const s of scenes) s[2].style.display = 'block';
    for (const [d, o] of words) { const s = d.firstChild; d.style.fontSize = '100px'; d.style.fontSize = Math.min(o.max ?? H * .2, 100 * (o.width ?? .84) * W / s.offsetWidth) + 'px'; } })();
};
