// 给网页截图并做一遍客观检查。不用装依赖，需要 Node 22 以上和 Chrome 或 Edge。
// 用法：node look.mjs 页面.html或网址 [--out 看] [--size 1440x900,390x844] [--full] [--at 0,1.5,3] [--wait 800] [--pages 6] [--key ArrowRight] [--dpr 1]
// --at：依次跳到这些秒数再截图。页面要提供 window.seek(秒)
// --pages：翻页幻灯用，每截一页按一次 --key，逐页检查
// 宽度小于 600 时按手机算，默认截两倍像素；要一倍就加 --dpr 1
// 浏览器找不到时，用环境变量 CHROME_PATH 指定。
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const 参 = process.argv.slice(2);
const 取 = (名, 默认) => { const i = 参.indexOf('--' + 名); return i < 0 ? 默认 : 参[i + 1]; };
const 目标 = 参[0];
if (!目标 || 目标.startsWith('--')) { console.log('用法：node look.mjs 页面.html --out 看 --size 1440x900,390x844 --full'); process.exit(1); }
const 出 = resolve(取('out', '看')), 等 = +取('wait', 800), 全页 = 参.includes('--full');
const 页数 = +取('pages', 1), 翻页键 = 取('key', 'ArrowRight'), 倍 = +取('dpr', 0);
const 尺寸 = 取('size', '1440x900,390x844').split(',').map(s => s.split('x').map(Number));
const 时刻 = 取('at', '') ? 取('at').split(',').map(Number) : [null];
const 网址 = /^(https?|file):/.test(目标) ? 目标 : pathToFileURL(resolve(目标)).href;

const 候选 = [process.env.CHROME_PATH,
  'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/snap/bin/chromium'];
const 浏览器 = 候选.find(p => p && existsSync(p));
if (!浏览器) { console.log('没找到 Chrome 或 Edge，请设置环境变量 CHROME_PATH'); process.exit(1); }

const 睡 = ms => new Promise(r => setTimeout(r, ms));

// 在页面里跑的检查：只报线索，好不好看要人判断
function 检查(翻页) {
  const 笔 = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
  const 数 = c => { 笔.clearRect(0, 0, 1, 1); 笔.fillStyle = '#000'; 笔.fillStyle = c; 笔.fillRect(0, 0, 1, 1); const [r, g, b, a] = 笔.getImageData(0, 0, 1, 1).data; return [r, g, b, a / 255]; };      // 任何写法的颜色都转成 sRGB
  const 叠色 = (上, 下) => [0, 1, 2].map(i => 上[i] * 上[3] + 下[i] * (1 - 上[3])).concat(1);
  const 淡 = e => { let v = 1; for (let p = e; p; p = p.parentElement) v *= +getComputedStyle(p).opacity; return v; };
  const 锁 = [document.documentElement, document.body].some(e => /hidden|clip/.test(getComputedStyle(e).overflowX));
  const 屏内 = b => !翻页 || (b.right > 0 && b.left < innerWidth && b.bottom > 0 && b.top < innerHeight);
  const 亮 = ([r, g, b]) => { const f = v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
  const 名 = e => `<${e.tagName.toLowerCase()}> “${(e.innerText || e.textContent).trim().replace(/\s+/g, ' ').slice(0, 14)}”`;
  const 果 = [], 报 = (类, 说) => 果.push(`${类}：${说}`);
  if (!锁 && document.documentElement.scrollWidth > innerWidth + 1) {
    const 宽 = [...document.body.querySelectorAll('*')].find(e => e.getBoundingClientRect().right > innerWidth + 1);
    报('横向溢出', `页面宽 ${document.documentElement.scrollWidth}，窗口宽 ${innerWidth}${宽 ? '，从 ' + 名(宽) + ' 开始' : ''}`);
  }
  const 字 = [...document.body.querySelectorAll('*')].filter(e => {
    if (e.closest('script,style,noscript,svg')) return false;
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return false;
    const s = getComputedStyle(e), b = e.getBoundingClientRect();
    return s.visibility !== 'hidden' && s.display !== 'none' && b.width > 2 && b.height > 2 && 屏内(b) && 淡(e) > .05;
  });
  if (锁) for (const e of [...字, ...document.querySelectorAll('button,a,input')]) { const b = e.getBoundingClientRect(); if (b.width > 2 && b.left < innerWidth && b.right > innerWidth + 2 && 淡(e) > .05) 报('伸出画面', `${名(e)} 右边超出 ${Math.round(b.right - innerWidth)}px，页面锁了滚动，看不到`); }
  const 垫 = [...document.querySelectorAll('img,canvas,video,picture,svg')].map(e => [e, e.getBoundingClientRect()]).filter(([, b]) => b.width > 40 && b.height > 40);
  const 压图 = (e, b) => 垫.some(([i, r]) => !e.contains(i) && b.left < r.right && b.right > r.left && b.top < r.bottom && b.bottom > r.top);
  const 字号 = {}, 框 = [], 族 = new Set(); let 看不清 = 0, 量不了 = 0;
  for (const e of 字) {
    const s = getComputedStyle(e), 外 = e.getBoundingClientRect(), 放 = e.offsetHeight ? 外.height / e.offsetHeight : 1;
    const px = Math.round(parseFloat(s.fontSize) * (放 > .1 && 放 < 10 ? 放 : 1) * 10) / 10; 字号[Math.round(px)] = (字号[Math.round(px)] || 0) + 1; 族.add(s.fontFamily.split(',')[0].replace(/["']/g, ''));
    if (px < 12) 报('字太小', `${名(e)} ${px}px`);
    if (e.scrollWidth > e.clientWidth + 2 && s.overflowX !== 'visible' && s.display !== 'inline') 报('字被裁', 名(e));
    let p = e, 底 = null; const 层 = []; while (p) { const q = getComputedStyle(p); if (q.backgroundImage !== 'none') { 底 = '图'; break; } const c = 数(q.backgroundColor); if (c[3] > .004) 层.push(c); if (c[3] > .98) break; p = p.parentElement; }
    if (底 !== '图') 底 = 层.reverse().reduce((下, 上) => 叠色(上, 下), [255, 255, 255, 1]);
    if (压图(e, 外)) 底 = '图';
    if (底 === '图') 量不了++;
    else { const 对 = [亮(叠色((c => [c[0], c[1], c[2], c[3] * 淡(e)])(数(s.color)), 底)), 亮(底)].sort((a, b) => b - a), 比 = (对[0] + .05) / (对[1] + .05), 大 = px >= 24 || (px >= 18.6 && +s.fontWeight >= 700); if (比 < (大 ? 3 : 4.5)) { 看不清++; if (看不清 <= 6) 报('对比不够', `${名(e)} ${比.toFixed(1)}，要 ${大 ? 3 : 4.5}`); } }
    const r = document.createRange(); for (const n of e.childNodes) if (n.nodeType === 3 && n.textContent.trim()) { r.selectNodeContents(n); for (const b of r.getClientRects()) if (b.width > 4) { const 缩 = Math.max(0, b.height - px * .86) / 2; 框.push([{ left: b.left, right: b.right, top: b.top + 缩, bottom: b.bottom - 缩, height: b.height - 缩 * 2 }, e]); } }
    if (/uppercase/.test(s.textTransform) && parseFloat(s.letterSpacing) > px * .06 && px < 18) 报('模板零件', `${名(e)} 全大写拉开字距的小标签`);
    if (/^0\d$/.test(e.textContent.trim())) 报('模板零件', `${名(e)} 编号，真有先后吗`);
    if (/[→➔↗]\s*$/.test(e.textContent)) 报('模板零件', `${名(e)} 结尾箭头`);
    if (/\p{Extended_Pictographic}/u.test(e.textContent.replace(/[©®™↗]/g, ''))) 报('模板零件', `${名(e)} 用了 emoji`);
    if (/text/.test(s.webkitBackgroundClip) && s.backgroundImage !== 'none') 报('模板零件', `${名(e)} 渐变字`);
  }
  let 叠 = 0; for (let i = 0; i < 框.length && i < 600; i++) for (let j = i + 1; j < 框.length && j < 600; j++) {
    const [a, x] = 框[i], [b, y] = 框[j]; if (x === y || x.contains(y) || y.contains(x)) continue;
    const 横 = Math.min(a.right, b.right) - Math.max(a.left, b.left), 竖 = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (横 > 3 && 竖 > Math.min(a.height, b.height) * .35 && ++叠 <= 5) 报('文字重叠', `${名(x)} 和 ${名(y)}`);
  }
  for (const e of document.body.querySelectorAll('*')) {
    const s = getComputedStyle(e), b = e.getBoundingClientRect(); if (b.width < 60 || b.height < 30) continue;
    const 左 = parseFloat(s.borderLeftWidth); if (左 >= 3 && 左 <= 8 && parseFloat(s.borderRightWidth) < 1 && s.borderLeftStyle === 'solid') 报('模板零件', `${名(e)} 左侧竖条`);
    if (/(99, 102, 241|139, 92, 246|79, 70, 229)/.test(s.backgroundColor + s.backgroundImage)) 报('模板零件', `${名(e)} 默认靛紫`);
  }
  const 坏图 = [...document.images].filter(i => i.complete && !i.naturalWidth).length; if (坏图) 报('图片没加载', `${坏图} 张`);
  if (!字.length) return { 果: ['没有查到任何网页文字：字都在画布、SVG 或图片里，本工具等于没有检查，请直接看图'], 总: '没有网页文字' };
  const 档 = Object.keys(字号).map(Number).sort((a, b) => a - b), 正文 = +(Object.entries(字号).sort((a, b) => b[1] - a[1])[0]?.[0] ?? 0);
  return { 果: [...new Set(果)], 总: `字号 ${档.join('、')} px；最大是最常用的 ${(档.at(-1) / 正文 || 0).toFixed(1)} 倍；字族 ${[...族].join('、') || '无'}${量不了 ? `；${量不了} 处字压在图、SVG 或渐变上，对比度和有没有压到图形都没有查，请截图取色后用 palette.py 算` : ''}${document.querySelector('canvas,video,svg text') ? '；画布、视频和 SVG 里的字没有查，请看图' : ''}` };
}

const 家 = mkdtempSync(join(tmpdir(), 'look-'));
const 进程 = spawn(浏览器, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${家}`, '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--allow-file-access-from-files', '--force-color-profile=srgb', 'about:blank'], { stdio: 'ignore' });
let 口, 码 = 0, 上张 = '';
try {
  const 口文件 = join(家, 'DevToolsActivePort');
  for (let i = 0; i < 100 && !口; i++) { await 睡(100); if (existsSync(口文件)) 口 = readFileSync(口文件, 'utf8').split('\n')[0]; }
  if (!口) throw new Error('浏览器没有启动');
  const 页 = (await (await fetch(`http://127.0.0.1:${口}/json/list`)).json()).find(p => p.type === 'page');
  const 线 = new WebSocket(页.webSocketDebuggerUrl); await new Promise((好, 坏) => { 线.onopen = 好; 线.onerror = 坏; });
  let 号 = 0; const 候 = new Map(), 错 = [];
  线.onmessage = m => {
    const d = JSON.parse(m.data);
    if (d.id) { const [好, 坏] = 候.get(d.id); 候.delete(d.id); d.error ? 坏(new Error(d.error.message)) : 好(d.result); }
    else if (d.method === 'Runtime.exceptionThrown') 错.push(d.params.exceptionDetails.exception?.description?.split('\n')[0] ?? d.params.exceptionDetails.text);
    else if (d.method === 'Runtime.consoleAPICalled' && d.params.type === 'error') 错.push(d.params.args.map(a => a.value ?? a.description).join(' '));
  };
  const 发 = (method, params = {}) => new Promise((好, 坏) => { const id = ++号; 候.set(id, [好, 坏]); 线.send(JSON.stringify({ id, method, params })); });
  const 算 = async 式 => { const r = await 发('Runtime.evaluate', { expression: 式, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text); return r.result.value; };
  await 发('Page.enable'); await 发('Runtime.enable'); mkdirSync(出, { recursive: true });
  for (const [宽, 高] of 尺寸) {
    错.length = 0;
    await 发('Emulation.setDeviceMetricsOverride', { width: 宽, height: 高, deviceScaleFactor: 倍 || (宽 < 600 ? 2 : 1), mobile: 宽 < 600 });
    const 导航 = await 发('Page.navigate', { url: 网址 }); if (导航.errorText) throw new Error('打不开页面：' + 导航.errorText);
    for (let i = 0; i < 100 && await 算('document.readyState') !== 'complete'; i++) await 睡(100);
    await 算('document.fonts.ready.then(() => 1)'); await 睡(等);
    if (全页) { await 算(`(async () => { for (let y = 0; y < document.documentElement.scrollHeight; y += innerHeight * .8) { scrollTo(0, y); await new Promise(r => setTimeout(r, 80)); } scrollTo(0, 0); await new Promise(r => setTimeout(r, 200)); })()`); }
    for (let 页号 = 1; 页号 <= 页数; 页号++) {
    if (页号 > 1) { for (const type of ['keyDown', 'keyUp']) await 发('Input.dispatchKeyEvent', { type, key: 翻页键 === 'Space' ? ' ' : 翻页键, code: 翻页键, ...(翻页键 === 'Space' && type === 'keyDown' ? { text: ' ' } : {}), windowsVirtualKeyCode: { ArrowRight: 39, ArrowDown: 40, PageDown: 34, Space: 32 }[翻页键] ?? 0 }); await 睡(等); }
    const 尾 = 页数 > 1 ? `_第${页号}页` : '';
    for (const t of 时刻) {
      if (t !== null) { if (!await 算('typeof window.seek === "function"')) throw new Error('用 --at 时页面要提供 window.seek(秒)'); await 算(`Promise.resolve(window.seek(${t})).then(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))))`); }
      const 图 = await 发('Page.captureScreenshot', { format: 'png', captureBeyondViewport: 全页, ...(全页 ? { clip: { x: 0, y: 0, width: 宽, height: Math.min(16000, await 算('document.documentElement.scrollHeight')), scale: 1 } } : {}) });
      const 名 = join(出, `${宽}x${高}${t === null ? '' : `_${t}s`}${尾}.png`); writeFileSync(名, Buffer.from(图.data, 'base64')); console.log('截图', 名); if (页号 > 1 && t === 时刻[0] && 图.data === 上张) console.log(`  - 按 ${翻页键} 没有翻动：这一页和上一页一模一样`); if (t === 时刻[0]) 上张 = 图.data;
    }
    const { 果, 总 } = await 算(`(${检查})(${页数 > 1})`);
    console.log(`\n【${宽}x${高}${尾.replace('_', ' ')}】${总}`); for (const x of 果.slice(0, 40)) console.log('  -', x);
    if (果.length > 40) console.log(`  （还有 ${果.length - 40} 条没列出）`); if (!果.length) console.log('  没有查到客观问题'); for (const x of new Set(错)) console.log('  - 控制台报错：', x); console.log();
    }
  }
  线.close();
} catch (e) { console.log('出错：', e.message); 码 = 1; } finally {
  进程.kill(); await 睡(400); try { rmSync(家, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { /* 临时目录被占用就留着 */ }
}
process.exit(码);
