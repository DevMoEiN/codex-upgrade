// node render.js stills  scene.html 0,1.5,3 [--size 1080x1920]       pictures at those seconds, plus sheet.jpg
// node render.js sheet   scene.html [--size ...]                     a picture just after every cut and mid-scene
// node render.js video   scene.html out.mp4 [--audio music.wav] [--fps 60] [--size ...] [--jobs 3] [--blur]
//        --blur adds real motion blur (4 pictures per frame, 4 times slower): for the final render
// node render.js frames  footage.mp4 frames/shot1 [--from 3.2] [--to 6] [--fps 60]     footage for clip()
// node render.js capture https://site/page page.jpg [--size 1080x1920] [--full] [--hide ".banner,.chat"]
const fs = require('fs'), path = require('path'), cp = require('child_process');
const args = process.argv.slice(2), opt = {}, pos = [];
for (let i = 0; i < args.length; i++) if (args[i].startsWith('--')) opt[args[i].slice(2)] = args[i + 1] && !args[i + 1].startsWith('--') ? args[++i] : true; else pos.push(args[i]);
process.env.PATH = path.join(require('os').homedir(), '.codex', 'media-tools') + path.delimiter + process.env.PATH;   // ffmpeg that Codex's sandbox may run
const [mode, input, third] = pos, FPS = +(opt.fps || 60), [W, H] = (opt.size || '1080x1920').split('x').map(Number), die = m => { console.error('ERROR: ' + m); process.exit(1); };
const ff = (a, stdio) => { const r = cp.spawnSync('ffmpeg', ['-y', '-v', 'error', ...a], { stdio: stdio || 'inherit' }); if (r.status !== 0) die('ffmpeg failed'); };
function playwright() {
  const roots = [process.cwd(), __dirname]; try { const g = cp.execSync('npm root -g', { encoding: 'utf8' }).trim(); roots.push(g, ...['@playwright/cli', '@playwright/test', '@playwright/mcp', 'playwright'].map(x => path.join(g, x))); } catch {}
  for (const n of ['playwright-core', 'playwright']) for (const r of roots) { try { return require(require.resolve(n, { paths: [r] })); } catch {} }
  die('playwright-core not found. Run: npm install playwright-core');
}
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.json': 'application/json' };
async function browser() { const pw = playwright(); for (const channel of ['chrome', 'msedge']) { try { return await pw.chromium.launch({ channel, args: ['--force-color-profile=srgb', '--hide-scrollbars'] }); } catch {} } return pw.chromium.launch({ args: ['--force-color-profile=srgb', '--hide-scrollbars'] }); }
async function open(br) {
  const root = path.dirname(path.resolve(input)), c = await br.newContext({ viewport: { width: W, height: H } }), p = await c.newPage(), errors = [];
  p.on('pageerror', e => errors.push(e.message));
  await c.route('**/*', r => { const u = new URL(r.request().url()); if (u.host !== 'video.test') return r.continue(); const name = decodeURIComponent(u.pathname), base = name.startsWith('/kit/') ? __dirname : root, f = path.resolve(base, '.' + (name.startsWith('/kit/') ? name.slice(4) : name));
    if (!f.startsWith(path.resolve(base)) || !fs.existsSync(f)) { errors.push('missing file ' + name); return r.fulfill({ status: 404, body: '' }); } r.fulfill({ body: fs.readFileSync(f), contentType: TYPES[path.extname(f).toLowerCase()] || 'application/octet-stream' }); });
  await p.goto(`http://video.test/${encodeURIComponent(path.basename(input))}?w=${W}&h=${H}`); if (!await p.evaluate(() => !!window.seek)) die('scene did not call finish(). ' + errors.join('; '));
  try { await p.evaluate(() => window.ready); } catch (e) { die('assets did not load: ' + [e.message, ...errors].join('; ')); }
  const cd = await c.newCDPSession(p);
  const shot = async (t, quality = 95) => { await p.evaluate(async t => { await seek(t); await new Promise(r => requestAnimationFrame(() => r())); }, t); if (errors.length) die(`at ${t.toFixed(2)}s: ${errors.join('; ')}`); return Buffer.from((await cd.send('Page.captureScreenshot', { format: 'jpeg', quality, optimizeForSpeed: true })).data, 'base64'); };
  return { p, shot, info: await p.evaluate(() => ({ duration: window.DURATION, cuts: window.CUTS })) };
}
async function stills(s, times) {
  fs.rmSync('stills', { recursive: true, force: true }); fs.mkdirSync('stills'); let i = 0; for (const t of times) fs.writeFileSync(`stills/${String(i++).padStart(3, '0')}-${t.toFixed(2)}s.jpg`, await s.shot(t, 90));
  const cols = W > H ? 4 : 7; fs.writeFileSync('stills/list.txt', fs.readdirSync('stills').filter(f => f.endsWith('.jpg')).map(f => `file '${f}'\nduration 1`).join('\n'));
  ff(['-f', 'concat', '-i', 'stills/list.txt', '-vf', `scale=${W > H ? 480 : 270}:-2,tile=${cols}x${Math.ceil(times.length / cols)}:padding=6`, '-frames:v', '1', 'sheet.jpg']); console.log('sheet.jpg, left to right:', times.map(t => t.toFixed(2)).join(' '));
}
(async () => {
  if (!input) die('see the usage lines at the top of this file');
  if (mode === 'frames') { if (!third) die('give an output folder'); fs.mkdirSync(third, { recursive: true }); if (fs.readdirSync(third).some(f => /^\d{5}\.jpg$/.test(f))) die(`${third} already has frames; use a new folder`); ff([...(opt.from ? ['-ss', opt.from] : []), ...(opt.to ? ['-t', String(opt.to - (opt.from || 0))] : []), '-i', input, '-vf', `fps=${FPS},scale='min(2560,iw)':-2`, '-q:v', '2', path.join(third, '%05d.jpg')]); console.log(third, fs.readdirSync(third).length, 'frames at', FPS, 'fps'); return; }
  const br = await browser();
  try {
    if (mode === 'capture') { const p = await br.newPage({ viewport: { width: W > H ? W : 540, height: W > H ? H : 960 }, deviceScaleFactor: W > H ? 1.5 : 2 }); await p.goto(input, { waitUntil: 'networkidle' }); if (opt.hide) await p.addStyleTag({ content: `${opt.hide}{display:none!important}` }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(800); await p.screenshot({ path: third, type: 'jpeg', quality: 94, fullPage: !!opt.full }); console.log(third); return; }
    const s = await open(br), D = s.info.duration;
    if (mode === 'stills') return await stills(s, third.split(',').map(Number));
    if (mode === 'sheet') { const e = [0, ...s.info.cuts, D].sort((a, b) => a - b), t = []; for (let i = 0; i < e.length - 1; i++) { if (e[i + 1] - e[i] < .02) continue; t.push(Math.min(e[i] + .1, (e[i] + e[i + 1]) / 2)); if (e[i + 1] - e[i] > .5) t.push((e[i] + e[i + 1]) / 2, e[i + 1] - .08); } return await stills(s, t.map(x => Math.round(x * 1000) / 1000)); }
    if (mode !== 'video' || !third) die('unknown command, or no output file');
    const a = await s.shot(D * .37), b = (await s.shot(D * .8), await s.shot(D * .37)); if (!a.equals(b)) die('the same moment drew two different pictures. Remove Math.random, Date, CSS animations and state kept between frames.');
    const total = Math.round(D * FPS), jobs = Math.min(+(opt.jobs || 3), Math.ceil(total / 60)), parts = [], t0 = Date.now(), N = opt.blur ? 4 : 1;
    const work = async k => { const x = k ? await open(br) : s, out = `${third}.part${k}.mp4`, from = Math.round(total * k / jobs), to = Math.round(total * (k + 1) / jobs); parts[k] = out;
      const enc = cp.spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS * N), '-i', '-', '-vf', (N > 1 ? `tmix=frames=3,select='eq(mod(n\\,${N})\\,2)',setpts=N/${FPS}/TB,` : '') + 'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-r', String(FPS), out], { stdio: ['pipe', 'inherit', 'inherit'] }), done = new Promise(r => enc.on('close', r));
      for (let i = from * N; i < to * N; i++) if (!enc.stdin.write(await x.shot(i / FPS / N))) await new Promise(r => enc.stdin.once('drain', r)); enc.stdin.end(); if (await done) die('encoding failed'); };
    await Promise.all([...Array(jobs).keys()].map(work)); const list = `${third}.list.txt`; fs.writeFileSync(list, parts.map(f => `file '${path.basename(f)}'`).join('\n'));
    ff(['-f', 'concat', '-safe', '0', '-i', list, ...(opt.audio ? ['-i', opt.audio, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k', '-af', `apad,atrim=0:${D}`] : []), '-c:v', 'copy', '-movflags', '+faststart', '-t', String(D), third]);
    for (const f of [...parts, list]) fs.unlinkSync(f); fs.writeFileSync(third.replace(/\.\w+$/, '') + '.cuts.json', JSON.stringify(s.info)); console.log(`${third}: ${total} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  } finally { await br.close(); }
})().catch(e => die(e.message));
