// 把网页动画逐帧截下来，直接合成 MP4。不用装依赖，需要 Node 22 以上、Chrome 或 Edge、ffmpeg。
// 用法：node render.mjs 页面.html --dur 12 [--fps 30] [--size 1080x1920] [--out 成片.mp4] [--audio 声音.wav] [--from 0] [--scale 1] [--jobs 2]
// 页面要提供 window.seek(秒)，画面只由这个秒数决定；seek 可以返回 Promise。
// 先走低清：--scale 0.5 --fps 15。浏览器和 ffmpeg 找不到时，用环境变量 CHROME_PATH、FFMPEG 指定。
import { spawn } from 'node:child_process';
import { existsSync, globSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const 参 = process.argv.slice(2), 取 = (名, 默认) => { const i = 参.indexOf('--' + 名); return i < 0 ? 默认 : 参[i + 1]; };
if (!参[0] || 参[0].startsWith('--') || !(+取('dur', 0) > 0)) { console.log('用法：node render.mjs 页面.html --dur 12 --fps 30 --size 1080x1920 --out 成片.mp4'); process.exit(1); }
const 网址 = /^(https?|file):/.test(参[0]) ? 参[0] : pathToFileURL(resolve(参[0])).href;
const [宽, 高] = 取('size', '1080x1920').split('x').map(Number), 率 = +取('fps', 30), 起 = +取('from', 0), 倍 = +取('scale', 1);
const 总 = Math.round(+取('dur') * 率), 出 = resolve(取('out', '成片.mp4')), 声 = 取('audio', ''), 路数 = Math.max(1, Math.min(4, +取('jobs', 2)));
const 浏览器 = [process.env.CHROME_PATH, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/snap/bin/chromium'].find(p => p && existsSync(p));
if (!浏览器) { console.log('没找到 Chrome 或 Edge，请设置 CHROME_PATH'); process.exit(1); }
const 影 = process.env.FFMPEG || globSync('AppData/Local/Microsoft/WinGet/Packages/*FFmpeg*/*/bin/ffmpeg.exe', { cwd: homedir() }).map(p => join(homedir(), p))[0] || 'ffmpeg';
const 睡 = ms => new Promise(r => setTimeout(r, ms)), 家 = mkdtempSync(join(tmpdir(), 'render-'));
const 进程 = spawn(浏览器, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${家}`, '--no-first-run', '--hide-scrollbars', '--allow-file-access-from-files', '--force-color-profile=srgb', '--mute-audio', 'about:blank'], { stdio: 'ignore' });

async function 开页(口) {      // 每一路开自己的标签页，互不等待
  const 页 = await (await fetch(`http://127.0.0.1:${口}/json/new?about:blank`, { method: 'PUT' })).json();
  const 线 = new WebSocket(页.webSocketDebuggerUrl), 候 = new Map(); let 号 = 0;
  await new Promise((好, 坏) => { 线.onopen = 好; 线.onerror = 坏; });
  线.onmessage = m => { const d = JSON.parse(m.data); if (d.id) { const [好, 坏] = 候.get(d.id); 候.delete(d.id); d.error ? 坏(new Error(d.error.message)) : 好(d.result); } else if (d.method === 'Runtime.exceptionThrown') console.log('页面报错：', d.params.exceptionDetails.exception?.description?.split('\n')[0] ?? d.params.exceptionDetails.text); };
  const 发 = (method, params = {}) => new Promise((好, 坏) => { const id = ++号; 候.set(id, [好, 坏]); 线.send(JSON.stringify({ id, method, params })); });
  const 算 = async 式 => { const r = await 发('Runtime.evaluate', { expression: 式, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text); return r.result.value; };
  await 发('Page.enable'); await 发('Runtime.enable'); await 发('Emulation.setFocusEmulationEnabled', { enabled: true });
  await 发('Emulation.setDeviceMetricsOverride', { width: 宽, height: 高, deviceScaleFactor: 倍, mobile: false });
  const 导航 = await 发('Page.navigate', { url: 网址 }); if (导航.errorText) throw new Error('打不开页面：' + 导航.errorText);
  for (let i = 0; i < 150 && await 算('document.readyState') !== 'complete'; i++) await 睡(100);
  await 算('document.fonts.ready.then(() => 1)');
  for (let i = 0; i < 50 && !await 算('typeof window.seek === "function"'); i++) await 睡(100);
  if (!await 算('typeof window.seek === "function"')) throw new Error('页面要提供 window.seek(秒)');
  return async t => { await 算(`Promise.resolve(window.seek(${t})).then(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))))`); return Buffer.from((await 发('Page.captureScreenshot', { format: 'jpeg', quality: 96 })).data, 'base64'); };
}

let 码 = 0;
try {
  const 口文件 = join(家, 'DevToolsActivePort'); let 口;
  for (let i = 0; i < 100 && !口; i++) { await 睡(100); if (existsSync(口文件)) 口 = readFileSync(口文件, 'utf8').split('\n')[0]; }
  if (!口) throw new Error('浏览器没有启动');
  const 截 = await Promise.all(Array.from({ length: 路数 }, () => 开页(口)));
  // JPEG 是全范围加 601 矩阵，视频要有限范围加 709，不转会偏色
  const 合 = spawn(影, ['-y', '-v', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', 率, '-i', '-', ...(声 ? ['-i', resolve(声), '-c:a', 'aac', '-b:a', '256k', '-shortest'] : []),
    '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2:in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium',
    '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', 出].map(String), { stdio: ['pipe', 'inherit', 'inherit'] });
  const 完 = new Promise((好, 坏) => { 合.on('error', () => 坏(new Error('ffmpeg 没找到或启动失败，请设置 FFMPEG'))); 合.on('close', c => c ? 坏(new Error('ffmpeg 出错')) : 好()); }); 完.catch(() => {}); 合.stdin.on('error', () => {});
  const 始 = Date.now();
  for (let f = 0; f < 总; f += 路数) {      // 一批几帧同时截，按顺序送进去
    const 批 = await Promise.all(截.slice(0, 总 - f).map((s, k) => s(起 + (f + k) / 率)));
    for (const 图 of 批) if (!合.stdin.write(图)) await Promise.race([new Promise(r => 合.stdin.once('drain', r)), 完]);
    if (f === 0 || Math.floor(f / 60) !== Math.floor((f - 路数) / 60)) { const 每 = (Date.now() - 始) / (f + 批.length); console.log(`${f + 批.length}/${总} 帧，每帧 ${每.toFixed(0)} 毫秒，还要约 ${Math.ceil((总 - f - 批.length) * 每 / 1000)} 秒`); }
  }
  合.stdin.end(); await 完; console.log('成片', 出);
} catch (e) { console.log('出错：', e.message); 码 = 1; } finally { 进程.kill(); await 睡(400); try { rmSync(家, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { /* 被占用就留着 */ } }
process.exit(码);
