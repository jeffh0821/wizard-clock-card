// Run a real Chromium page and wait for an explicit completion signal,
// rather than dumping the DOM at an arbitrary virtual time.
const {spawn} = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const {setTimeout: sleep} = require('node:timers/promises');
const http = require('node:http');

const root = path.join(__dirname, '..');

async function withBrowserPage(url, run) {
  const profile = fs.mkdtempSync(path.join(root, '.browser-'));
  const temp = fs.mkdtempSync(path.join(root, '.t-'));
  const chrome = spawn('chromium', ['--headless', '--disable-gpu', '--no-sandbox',
    '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=0',
    `--user-data-dir=${profile}`, 'about:blank'], {
    env: {...process.env, TMPDIR: temp, HOME: profile, XDG_CONFIG_HOME: profile, XDG_CACHE_HOME: profile},
    stdio: ['ignore', 'ignore', 'pipe'], detached: true
  });
  let stderr = '';
  chrome.stderr.on('data', chunk => { stderr += chunk.toString(); });
  let ws;
  try {
    const portFile = path.join(profile, 'DevToolsActivePort');
    const deadline = Date.now() + 20000;
    while (!fs.existsSync(portFile)) {
      if (chrome.exitCode !== null || chrome.signalCode !== null) throw new Error(`Chromium exited: ${stderr}`);
      if (Date.now() > deadline) throw new Error(`Chromium DevTools did not start: ${stderr}`);
      await sleep(25);
    }
    const port = Number(fs.readFileSync(portFile, 'utf8').split('\n')[0]);
    const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    const target = targets.find(item => item.type === 'page');
    if (!target) throw new Error('Chromium did not create a page');
    ws = new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((resolve, reject) => {
      ws.addEventListener('open', resolve, {once: true});
      ws.addEventListener('error', reject, {once: true});
    });
    let nextId = 0;
    const requests = new Map();
    const events = new Map();
    ws.addEventListener('message', event => {
      const message = JSON.parse(event.data);
      if (message.id) {
        const request = requests.get(message.id);
        if (!request) return;
        requests.delete(message.id);
        if (message.error) request.reject(new Error(JSON.stringify(message.error)));
        else request.resolve(message.result);
      } else if (events.has(message.method)) {
        for (const resolve of events.get(message.method)) resolve(message.params);
        events.delete(message.method);
      }
    });
    const send = (method, params = {}) => new Promise((resolve, reject) => {
      const id = ++nextId;
      requests.set(id, {resolve, reject});
      ws.send(JSON.stringify({id, method, params}));
    });
    const event = method => new Promise(resolve => events.set(method, [...(events.get(method) || []), resolve]));
    await send('Page.enable');
    await send('Emulation.setDeviceMetricsOverride', {width: 1200, height: 900, deviceScaleFactor: 1, mobile: false});
    const loaded = event('Page.loadEventFired');
    const navigation = await send('Page.navigate', {url});
    if (navigation.errorText) throw new Error(`Navigation failed: ${navigation.errorText}`);
    await Promise.race([loaded, sleep(20000, undefined, {ref: false}).then(() => { throw new Error('Page load timed out'); })]);
    const evaluate = async expression => {
      const response = await Promise.race([
        send('Runtime.evaluate', {expression, returnByValue: true, awaitPromise: true}),
        sleep(30000, undefined, {ref: false}).then(() => { throw new Error('Page result timed out'); })
      ]);
      if (response.exceptionDetails) throw new Error(JSON.stringify(response.exceptionDetails));
      return response.result.value;
    };
    return await run({evaluate, send});
  } finally {
    if (ws) ws.close();
    const signalGroup = signal => {
      try { process.kill(-chrome.pid, signal); }
      catch (error) { if (error.code !== 'ESRCH') throw error; }
    };
    if (chrome.exitCode === null && chrome.signalCode === null) {
      const exited = new Promise(resolve => chrome.once('exit', resolve));
      signalGroup('SIGTERM');
      await Promise.race([exited, sleep(3000, undefined, {ref: false})]);
      if (chrome.exitCode === null && chrome.signalCode === null) { signalGroup('SIGKILL'); await exited; }
    }
    signalGroup('SIGKILL');
    await sleep(50);
    try { fs.rmSync(profile, {recursive: true, force: true, maxRetries: 10, retryDelay: 100}); }
    finally { fs.rmSync(temp, {recursive: true, force: true, maxRetries: 10, retryDelay: 100}); }
  }
}

// Serve the repo over HTTP so relative asset and module paths behave exactly
// as they do in Home Assistant.
async function withLocalServer(run) {
  const server = http.createServer((request, response) => {
    try {
      const pathname = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
      const file = path.resolve(root, `.${pathname}`);
      if (!file.startsWith(root + path.sep)) { response.writeHead(403).end(); return; }
      const content = fs.readFileSync(file);
      const type = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
        '.svg': 'image/svg+xml', '.png': 'image/png'}[path.extname(file)] || 'application/octet-stream';
      response.writeHead(200, {'Content-Type': type, 'Cache-Control': 'no-store'}).end(content);
    } catch (_) { response.writeHead(404).end(); }
  });
  await new Promise((resolve, reject) => { server.once('error', reject); server.listen(0, '127.0.0.1', resolve); });
  try { return await run(`http://127.0.0.1:${server.address().port}`); }
  finally { await new Promise(resolve => server.close(resolve)); }
}

module.exports = {withBrowserPage, withLocalServer};
