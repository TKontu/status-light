// End-to-end test of flows.json:  cd node-red && npm install && npm test
// Starts a local MQTT broker and a real Node-RED with the flow, drives it and checks what a light would receive.
const { Aedes } = require('aedes'), net = require('net'), mqtt = require('mqtt'), { spawn } = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const PORT = 18830, ud = fs.mkdtempSync(path.join(os.tmpdir(), 'statuslight-nr-'));

(async () => {
  const b = await Aedes.createBroker(); const srv = net.createServer(b.handle);
  await new Promise(r => srv.listen(PORT, '127.0.0.1', r));
  let f = JSON.parse(fs.readFileSync(path.join(__dirname, 'flows.json')));
  const br = f.find(n => n.type == 'mqtt-broker'); br.port = String(PORT); br.broker = '127.0.0.1';
  // test hooks: drive the schedule with fake times over MQTT, shorten the health limit
  f.push({ id: 'h1', type: 'mqtt in', z: 'sl_tab', topic: 'test/sched', qos: '1', datatype: 'json', broker: 'sl_broker', rap: true, rh: 0, inputs: 0, x: 1, y: 1, wires: [['h1f']] },
         { id: 'h1f', type: 'function', z: 'sl_tab', func: 'return msg.payload;', outputs: 1, libs: [], x: 1, y: 1, wires: [['sl_sched']] });
  f = f.filter(n => n.id != 'sl_tick');
  const h = f.find(n => n.id == 'sl_health'); h.func = h.func.replace('5 * 60 * 1000', '1500');
  fs.writeFileSync(path.join(ud, 'flows.json'), JSON.stringify(f));
  const red = require.resolve('node-red/red.js');
  const start = () => { const p = spawn(process.execPath, [red, '-u', ud, '-p', '18880', path.join(ud, 'flows.json')]); p.log = '';
    p.stdout.on('data', d => p.log += d); p.stderr.on('data', d => p.log += d); return p; };
  const up = async p => { for (let i = 0; i < 120 && !/Connected to broker/.test(p.log); i++) await sleep(500); await sleep(1000); };
  let nr = start(); await up(nr);
  const c = mqtt.connect(`mqtt://127.0.0.1:${PORT}`); await new Promise(r => c.on('connect', r));
  let got = []; c.on('message', (t, m, p) => got.push([t, m.toString(), p.retain]));
  await c.subscribeAsync('statuslight/+/light/ring/command');
  let fails = 0; const check = (n, ok, x) => { console.log(ok ? 'PASS' : 'FAIL', n, ok ? '' : JSON.stringify(x)); if (!ok) fails++; };
  const last = () => got.length ? JSON.parse(got[got.length - 1][1]) : null;
  const sched = async o => { got = []; c.publish('test/sched', JSON.stringify(o)); await sleep(400); return last(); };
  const at = hm => '2026-12-07T' + hm + ':00';   // a Monday
  let r;
  r = await sched({ payload: 'tick', now: at('06:59') }); check('06:59 sleep, amber, 3 LEDs', r && r.effect == 'three' && r.color.r == 255, got);
  r = await sched({ payload: 'tick', now: at('06:59') }); check('no repeat', r === null, got);
  r = await sched({ payload: 'tick', now: at('07:00') }); check('07:00 wake, green', r && r.color.g == 255 && r.effect == 'None', got);
  r = await sched({ payload: 'tick', now: at('08:00') }); check('08:00 off', r && r.state == 'OFF', got);
  r = await sched({ payload: 'sleep', now: at('13:00') }); check('manual nap', r && r.effect == 'three', got);
  r = await sched({ payload: 'tick', now: at('13:30') }); check('manual holds', r === null, got);
  r = await sched({ payload: 'auto', now: at('14:00') }); check('back to schedule: off', r && r.state == 'OFF', got);
  r = await sched({ payload: 'tick', now: at('19:30') }); check('19:30 sleep', r && r.effect == 'three', got);
  got = []; c.publish('home/chores/dishwasher', 'pending', { retain: true, qos: 1 }); await sleep(1000); check('chore on', last() && last().state == 'ON', got);
  got = []; c.publish('home/chores/trash', 'pending', { retain: true, qos: 1 }); await sleep(1000); check('second chore, no repeat', !got.length, got);
  c.publish('home/chores/dishwasher', 'done', { retain: true, qos: 1 }); await sleep(1000); check('one left, stays on', !got.length, got);
  nr.kill(); await sleep(1500); got = []; nr = start(); await up(nr); await sleep(1000);
  check('restart: chore light never flashes off', !got.some(g => /chores/.test(g[0]) && /OFF/.test(g[1])), got);
  got = []; c.publish('home/chores/trash', 'done', { retain: true, qos: 1 }); await sleep(1000); check('all done: off', last() && last().state == 'OFF', got);
  const d = mqtt.connect(`mqtt://127.0.0.1:${PORT}`); let dg = []; d.on('message', (t, m, p) => dg.push([t, p.retain]));
  await d.subscribeAsync('statuslight/nightlight/light/ring/command'); await sleep(400);
  check('light connecting late gets the retained command', dg.length == 1 && dg[0][1], dg);
  c.publish('statuslight/nightlight/status', 'offline', { retain: true }); await sleep(700);
  c.publish('statuslight/nightlight/status', 'online', { retain: true }); await sleep(1500); check('short drop: no alert', !/is offline/.test(nr.log));
  c.publish('statuslight/nightlight/status', 'offline', { retain: true }); await sleep(2200); check('long drop: alert', /is offline/.test(nr.log));
  c.publish('statuslight/nightlight/status', 'online', { retain: true }); await sleep(500); check('back online: message', /back online/.test(nr.log));
  check('no Node-RED errors', !/\[error\]/.test(nr.log), nr.log.slice(-1500));
  nr.kill(); fs.rmSync(ud, { recursive: true, force: true });
  if (fails) console.log(nr.log.slice(0, 3000));
  console.log(fails ? `${fails} FAILED` : 'all passed'); process.exit(fails ? 1 : 0);
})();
