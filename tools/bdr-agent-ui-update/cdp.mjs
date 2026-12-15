// Tiny Chrome DevTools driver for testing the sim (headless Chrome started with --remote-debugging-port=9222).
// node tools/cdp.mjs goto <url> | eval <js> | shot <file.png> [x y w h] | click <x> <y>
const [, , cmd, ...args] = process.argv;
const list = await (await fetch('http://127.0.0.1:9222/json')).json();
const page = list.find(t => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r));
let id = 0; const pend = {};
ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id && pend[m.id]) { pend[m.id](m); delete pend[m.id]; } });
const send = (method, params = {}) => new Promise(r => { const i = ++id; pend[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
const sleep = ms => new Promise(r => setTimeout(r, ms));
if (cmd === 'goto') { await send('Page.navigate', { url: args[0] }); await sleep(+(args[1] || 3000)); }
else if (cmd === 'eval') {
  const r = await send('Runtime.evaluate', { expression: args[0], awaitPromise: true, returnByValue: true });
  console.log(JSON.stringify(r.result.result ? r.result.result.value ?? r.result.result.description : r.result, null, 1));
  if (r.result.exceptionDetails) console.log('EXC', JSON.stringify(r.result.exceptionDetails).slice(0, 800));
}
else if (cmd === 'shot') {
  const p = { format: 'png' };
  if (args[1]) p.clip = { x: +args[1], y: +args[2], width: +args[3], height: +args[4], scale: 1 };
  const r = await send('Page.captureScreenshot', p);
  (await import('node:fs')).writeFileSync(args[0], Buffer.from(r.result.data, 'base64'));
  console.log('saved', args[0]);
}
else if (cmd === 'click') {
  for (const type of ['mousePressed', 'mouseReleased'])
    await send('Input.dispatchMouseEvent', { type, x: +args[0], y: +args[1], button: 'left', clickCount: 1 });
}
ws.close();
