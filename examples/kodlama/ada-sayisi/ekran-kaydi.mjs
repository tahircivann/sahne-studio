// Ekran kayıtları: Ada Avı (https://tahircivann.github.io/ada-avi/) oyununu Chrome'da görünmez açar,
// her klip için durumu hazırlar ve oynatılan adımları kaydeder. Kareler 30 fps MP4 olur. FFmpeg ve Chrome gerekir.
// node examples/kodlama/ada-sayisi/ekran-kaydi.mjs <boş profil klasörü> <çıktı klasörü> [klip ...]
// Klipler: kesif pilot dfs kod zorluk ciz. Bir klip adı yazılmazsa hepsi kaydedilir.
import { spawn, execFileSync } from 'node:child_process';
import { writeFileSync, mkdirSync, rmSync } from 'node:fs';
const [profile, out, ...only] = process.argv.slice(2), port = 9381, W = 1184, H = 806, S = 1.25;
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, `--window-size=${W},${H}`,
   '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
let ws, opened;
for (let i = 0; i < 50 && !ws; i++) {
  try { const p = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page');
    if (p) { ws = new WebSocket(p.webSocketDebuggerUrl); opened = new Promise(o => ws.onopen = o); break } } catch {}
  await sleep(200)
}
await opened;
let id = 0, frames = null; const pend = new Map(), logs = [];
ws.onmessage = e => {
  const m = JSON.parse(e.data);
  if (pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id) }
  else if (m.method === 'Page.screencastFrame') {
    send('Page.screencastFrameAck', { sessionId: m.params.sessionId });
    if (frames) frames.push({ t: m.params.metadata.timestamp, data: m.params.data })
  }
  else if (m.method === 'Runtime.exceptionThrown') logs.push('EXC ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 160))
};
const send = (method, params = {}) => new Promise(o => { const n = ++id; pend.set(n, o); ws.send(JSON.stringify({ id: n, method, params })) });
const js = async e => (await send('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true })).result?.result?.value;
const click = sel => js(`(()=>{const el=document.querySelector(${JSON.stringify(sel)});if(!el)return 'yok:'+${JSON.stringify(sel)};el.click();return 'ok'})()`);
const type = async (text, ms = 70) => { for (const ch of text) { await send('Input.insertText', { text: ch }); await sleep(ms) } };
const label = () => js("document.getElementById('labToggle')?.textContent.trim()");
// Explore mode shows the BFS/DFS panel; the code task shows the workshop.
const explore = async () => { if (/Keşfe dön/.test(await label())) { await click('#labToggle'); await sleep(1200) } };
const study = async () => { if (/Kod yaz/.test(await label())) { await click('#labToggle'); await sleep(1500) } };
// The order the pilot flies: each cell as it leaves the queue (BFS) or the stack (DFS).
const route = algo => js(`(()=>{const DFS=${algo==='dfs'};const cells=[...document.querySelectorAll('#matcells .cell:not(.axis)')];
 const grid={};for(const c of cells){const m=c.getAttribute('aria-label').match(/\\((\\d+), (\\d+)\\) (\\d)/);grid[m[1]+','+m[2]]=m[3]}
 const R=Math.max(...Object.keys(grid).map(k=>+k.split(',')[0]))+1,C=Math.max(...Object.keys(grid).map(k=>+k.split(',')[1]))+1;
 const seen=new Set(),order=[],YON=[[0,1],[1,0],[0,-1],[-1,0]];
 for(let r=0;r<R;r++)for(let c=0;c<C;c++){if(grid[r+','+c]!=='1'||seen.has(r+','+c))continue;
  const q=[[r,c]];seen.add(r+','+c);
  while(q.length){const [x,y]=DFS?q.pop():q.shift();order.push(x+','+y);
   for(const [dx,dy] of YON){const k=(x+dx)+','+(y+dy);if(grid[k]==='1'&&!seen.has(k)){seen.add(k);q.push([x+dx,y+dy])}}}}
 return order})()`);
const tap = (r, c) => js(`(()=>{const el=[...document.querySelectorAll('#matcells .cell:not(.axis)')].find(x=>x.getAttribute('aria-label').startsWith('(${r}, ${c})'));el.click();return document.getElementById('routeCount')?.textContent})()`);
async function record(name, seconds, act) {
  frames = [];
  await send('Page.startScreencast', { format: 'jpeg', quality: 88, maxWidth: Math.round(W * S), maxHeight: Math.round(H * S), everyNthFrame: 1 });
  const start = Date.now() / 1000;
  await act();
  const left = seconds - (Date.now() / 1000 - start);
  if (left > 0) await sleep(left * 1000);
  const end = Date.now() / 1000;
  await send('Page.stopScreencast');
  const got = frames; frames = null;
  const dir = `${out}/${name}-kareler`; rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true });
  let list = '';
  got.forEach((f, i) => {
    writeFileSync(`${dir}/${String(i).padStart(5, '0')}.jpg`, Buffer.from(f.data, 'base64'));
    const next = i + 1 < got.length ? got[i + 1].t : end;
    list += `file '${String(i).padStart(5, '0')}.jpg'\nduration ${Math.max(0.001, next - Math.max(f.t, i ? f.t : start)).toFixed(4)}\n`
  });
  list += `file '${String(got.length - 1).padStart(5, '0')}.jpg'\n`;
  writeFileSync(`${dir}/liste.txt`, list);
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', `${dir}/liste.txt`, '-vf', 'fps=30,scale=1480:-2:flags=lanczos,format=yuv420p',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-movflags', '+faststart', `${out}/${name}.mp4`]);
  rmSync(dir, { recursive: true, force: true });
  console.log(name, got.length, 'kare', (got.length / (end - start)).toFixed(1), 'fps', (end - start).toFixed(1), 's')
}
const clips = {
  // Captions 1–2: the first map in 3D while BFS explores it on its own.
  async kesif() {
    await explore(); await click('#three'); await click('#bfs'); await click('#reset'); await sleep(1500);
    await record('kesif', 13.5, async () => { await sleep(1300); await click('#play') })
  },
  // Caption 3: the pilot flies the BFS route, one cell as it leaves the queue.
  async pilot() {
    await explore(); await click('#three'); await click('#bfs'); await click('#reset'); await sleep(500);
    console.log('  hız', await click('#speed'), await js("document.getElementById('speed').textContent"));
    await click('#pilot'); await sleep(1200);
    // The matrix builds its cells when it opens, and only there do cells take clicks.
    await click('#matrix'); await sleep(1000);
    const order = await route('bfs');
    console.log('  rota', order.length, order.slice(0, 8).join(' '));
    await record('pilot', 8, async () => {
      const began = Date.now() / 1000;
      await sleep(400);
      // After each pick the game animates the pushes, then asks where to fly next.
      const ready = async () => { for (let i = 0; i < 40; i++) { if (await js("/nereye uçmalı|hücresine tıkla/.test(document.body.innerText)")) return true; await sleep(100) } return false };
      for (const k of order.slice(0, 6)) {
        if (Date.now() / 1000 - began > 6.2) break;
        const [r, c] = k.split(','); await ready(); await sleep(250); console.log('  tık', k, await tap(r, c))
      }
      await sleep(400); await click('#three')
    });
    await click('#exitpilot'); await sleep(800)
  },
  // Caption 4: DFS takes the newest cell from the stack.
  async dfs() {
    await explore(); await click('#three'); await click('#dfs'); await click('#reset'); await sleep(1200);
    await record('dfs', 6.5, async () => { await sleep(600); await click('#play') })
  },
  // Caption 5: fill the blanks of cozum.py and run the tests.
  async kod() {
    await study(); await sleep(800);
    await record('kod', 8.5, async () => {
      await sleep(500);
      await click('#fillNext'); await sleep(300); await type('ada += 1');
      await sleep(250); await click('#fillNext'); await sleep(300); await type('tara(grid, r, c)', 55);
      await sleep(400); await click('#execute')
    })
  },
  // Caption 6: the three levels; Zor has no hints and must keep the input.
  async zorluk() {
    await study(); await sleep(300);
    await record('zorluk', 7, async () => {
      await sleep(400); await click('#difficulty'); await sleep(2200);
      await js("document.getElementById('rank2')?.scrollIntoView({block:'center'});document.getElementById('rank2')?.focus()")
    });
    await js("document.querySelector('dialog[open]')?.close()"); await sleep(500)
  },
  // Caption 7: draw your own islands.
  async ciz() {
    await explore(); await click('#three'); await sleep(800);
    await record('ciz', 7, async () => {
      await sleep(400); await click('#edit'); await sleep(1300);
      for (const i of [3, 4, 10, 11, 17, 18, 24, 27]) { await js(`document.querySelectorAll('#paint > *')[${i}]?.click()`); await sleep(330) }
      await sleep(500);
      await js("[...document.querySelectorAll('dialog[open] button')].find(b=>/keşfet/i.test(b.textContent))?.click()")
    })
  },
};
try {
  await send('Page.enable'); await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: S, mobile: false });
  await send('Page.navigate', { url: 'https://tahircivann.github.io/ada-avi/' });
  await sleep(7000);
  for (const [name, run] of Object.entries(clips)) if (!only.length || only.includes(name)) await run();
  console.log('hatalar', logs.slice(0, 8));
} catch (e) { console.error('HATA', e.stack, logs) }
finally { ws.close(); chrome.kill() }
