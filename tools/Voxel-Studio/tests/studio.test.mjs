import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { createServer as tcpServer } from 'node:net';
import { createServer as httpServer, get as httpGet } from 'node:http';
import { once } from 'node:events';
import { unzipSync } from '../vendor/fflate.mjs';
import { createStudio } from '../server.mjs';
import { interpretTemplate, EXAMPLES } from '../lib/templates.mjs';
import { generateGeometry, inspectSTL } from '../lib/geometry.mjs';
import { PrinterAdapter } from '../lib/printer.mjs';
import { inspectEngineOutput } from '../lib/slicer.mjs';

const listen = async server => {
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  return server.address().port;
};
const close = server => new Promise(resolve => server.close(resolve));
const httpStatus = (url, headers) => new Promise((resolve, reject) => {
  httpGet(url, { headers }, response => { response.resume(); resolve(response.statusCode); }).on('error', reject);
});
const post = (url, body) => fetch(url, {
  method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Voxel-Studio': '1' }, body: JSON.stringify(body),
});
for (const [kind, prompt] of Object.entries(EXAMPLES)) {
  test('closed binary STL for ' + kind, () => {
    const design = interpretTemplate(prompt);
    const g = generateGeometry({ plan: design.plan, expected: design.dimensions, template: true });
    assert.equal(design.kind, kind);
    assert.deepEqual(inspectSTL(g.mesh).dimensions_mm, design.dimensions);
    assert.ok(g.mesh.length > 84);
    assert.ok(unzipSync(g.threeMF)['3D/3dmodel.model']);
  });
}

test('four holes are cut at the requested diameter and locations', () => {
  const d = interpretTemplate(EXAMPLES.plate);
  const g = generateGeometry({ plan: d.plan, expected: d.dimensions, template: true });
  const coordinates = new Set();
  for (let offset = 96; offset < g.mesh.length; offset += 50) {
    for (let vertex = 0; vertex < 3; vertex++) {
      const at = offset + 12 * vertex;
      coordinates.add(g.mesh.readFloatLE(at) + ',' + g.mesh.readFloatLE(at + 4));
    }
  }
  for (const x of [8, 72]) for (const y of [8, 42]) {
    assert.ok(coordinates.has((x + 2.5) + ',' + y));
    assert.ok(coordinates.has((x - 2.5) + ',' + y));
  }
});

test('unsupported or contradictory template requests are blocked', () => {
  for (const prompt of ['一个 160x50x5 固定板', '做一个带两个孔的底板', '做一个 80x50x5 的底板并加螺纹',
    '做一个超过机器体积的模型', '做一个壁厚1毫米的收纳盒', '做一个收纳盒，底厚3毫米，壁厚4毫米']) {
    assert.throws(() => interpretTemplate(prompt));
  }
});

test('CAD DSL rejects code, unused references, bad topology, and models outside the bed', () => {
  const design = shape => ({ title: 'Test', reason: '', parameters: [], shape });
  const box = size => ({ op: 'box', size });
  assert.throws(() => generateGeometry({ plan: design({ op: 'import', file: 'C:/private' }) }));
  assert.throws(() => generateGeometry({ plan: design(box([10, '$missing', 10])) }));
  assert.throws(() => generateGeometry({ plan: design(box([147, 50, 50])) }), /超过/);
  assert.throws(() => generateGeometry({ plan: design({
    op: 'extrude', points: [[0, 0], [15, 15], [0, 15], [15, 0]], height: 5,
  }) }), /自相交/);
  assert.throws(() => generateGeometry({ plan: design({ op: 'subtract', children: [box([10,10,10]), box([20,20,20])] }) }));
  assert.throws(() => inspectSTL(Buffer.alloc(84)));
});

test('a separate floating shell is reported by the print orientation check', () => {
  const child = { op: 'box', size: [10, 10, 5] };
  const plan = { title: 'Floating shell', parameters: [], reason: '', shape: { op: 'union', children: [
    child, { op: 'translate', by: [0, 0, 8], child },
  ] } };
  const { validation } = generateGeometry({ plan });
  assert.equal(validation.shells, 2);
  assert.equal(validation.shells_without_bed, 1);
  assert.ok(validation.warnings.some(message => message.includes('多个独立壳体')));
});

test('HTTP version history persists, invalid and cross-site requests fail, and paths are constrained', async () => {
  const directory = await mkdtemp(join(tmpdir(), 'voxel-tests-'));
  let server = await createStudio({ dataRoot: directory, slicerExecutable: '' });
  let base = 'http://127.0.0.1:' + await listen(server);
  try {
    assert.equal(server.address().address, '127.0.0.1');
    assert.equal((await fetch(base + '/api/health')).status, 200);
    assert.equal(await httpStatus(base + '/api/health', { host: 'untrusted.example' }), 403);
    assert.equal((await fetch(base + '/api/history', { headers: { origin: 'http://evil.example' } })).status, 403);
    assert.equal((await post(base + '/api/generate', { prompt: 12 })).status, 400);
    assert.equal((await post(base + '/api/generate', { prompt: '一个 160x50x5 固定板' })).status, 400);
    const response = await post(base + '/api/generate', { prompt: EXAMPLES.plate });
    assert.equal(response.status, 201, await response.clone().text());
    const entry = await response.json();
    const stl = await fetch(base + entry.files['model.stl']);
    assert.deepEqual(inspectSTL(Buffer.from(await stl.arrayBuffer())).dimensions_mm, [80, 50, 5]);
    assert.equal((await fetch(base + '/files/' + entry.id + '/..%2F..%2Fserver.mjs')).status, 404);
    assert.equal((await fetch(base + '/data/studio.sqlite')).status, 404);
    assert.equal((await post(base + '/api/printer/start', {})).status, 404);
    assert.equal((await post(base + '/api/models/' + entry.id + '/slice', {})).status, 400);
    const edited = await (await post(base + '/api/models/' + entry.id + '/revise', { parameters: { length: 92 } })).json();
    assert.deepEqual(edited.validation.dimensions_mm, [92, 50, 5]);
    assert.equal(edited.parent, entry.id);
    assert.equal(edited.project, entry.project);
    assert.deepEqual((await (await fetch(base + '/api/projects/' + entry.project)).json()).map(row => row.id), [edited.id, entry.id]);
    await close(server);
    server = await createStudio({ dataRoot: directory, slicerExecutable: '' });
    base = 'http://127.0.0.1:' + await listen(server);
    assert.equal((await (await fetch(base + '/api/history')).json())[0].id, edited.id);
  } finally {
    await close(server);
    await rm(directory, { recursive: true, force: true });
  }
});

test('read-only device commands and camera failure paths using a simulated printer', async () => {
  const seen = [];
  let fault = false;
  const tcp = tcpServer(socket => {
    socket.on('data', buffer => {
      const command = buffer.toString().trim();
      seen.push(command);
      const replies = {
        '~M115': 'Machine Type: MP Voxel\r\nFirmware Version: 1.1.5\r\n',
        '~M105': fault ? 'T0: 301/200 B: 54/55\r\n' : 'T0: 198/200 B: 54/55\r\n',
        '~M119': 'MachineStatus: BUILDING\r\n' + (fault ? 'FilamentStatus: OUT\r\n' : ''),
        '~M27': 'SD printing byte 50/100\r\n',
      };
      socket.end('CMD ' + command + '\r\n' + replies[command] + 'ok\r\n');
    });
  });
  const frame = Buffer.from([0xff, 0xd8, 0xff, 0xd9]);
  let cameraUp = true;
  const http = httpServer((req, res) => {
    if (!cameraUp) { res.writeHead(503).end(); return; }
    assert.equal(req.url, '/?action=stream');
    res.writeHead(200, { 'Content-Type': 'multipart/x-mixed-replace; boundary=frame' });
    res.end(Buffer.concat([Buffer.from('--frame\r\nContent-Type: image/jpeg\r\n\r\n'), frame]));
  });
  const adapter = new PrinterAdapter('127.0.0.1', true, { test: true, port: await listen(tcp), cameraPort: await listen(http) });
  try {
    const status = await adapter.status();
    assert.equal(status.state, 'printing');
    assert.equal(status.nozzle.current, 198);
    assert.equal(status.progress_percent, 50);
    assert.deepEqual(seen, ['~M115','~M105','~M119','~M27']);
    assert.deepEqual(await adapter.camera(), frame);
    fault = true;
    const failure = await adapter.status();
    assert.equal(failure.state, 'fault');
    assert.equal(failure.alerts.length, 2);
    cameraUp = false;
    assert.equal(await adapter.camera(), null);
  } finally { await close(tcp); await close(http); }
  assert.equal((await adapter.status()).state, 'unavailable');
  assert.throws(() => new PrinterAdapter('8.8.8.8', true));
});

test('private proxy requires both Tailscale identity and workstation credentials', async () => {
  const directory = await mkdtemp(join(tmpdir(), 'voxel-proxy-'));
  const keys = ['VOXEL_TAILNET_HOST', 'VOXEL_TAILNET_PASSWORD'];
  const original = keys.map(key => process.env[key]);
  process.env.VOXEL_TAILNET_HOST = 'voxel.example.ts.net';
  process.env.VOXEL_TAILNET_PASSWORD = 'test-password';
  let server;
  try { server = await createStudio({ dataRoot: directory }); }
  finally {
    keys.forEach((key, index) => {
      if (original[index] === undefined) delete process.env[key];
      else process.env[key] = original[index];
    });
  }
  const base = 'http://127.0.0.1:' + await listen(server) + '/api/history';
  const proxy = { 'x-forwarded-host': 'voxel.example.ts.net', 'x-forwarded-proto': 'https' };
  const identity = { ...proxy, 'tailscale-user-login': 'person@example.org' };
  try {
    assert.equal(await httpStatus(base, proxy), 403);
    assert.equal(await httpStatus(base, identity), 401);
    const auth = { ...identity, authorization: 'Basic ' + Buffer.from('voxel:test-password').toString('base64') };
    assert.equal(await httpStatus(base, auth), 200);
    assert.equal(await httpStatus(base, { ...auth, origin: 'https://untrusted.example' }), 403);
  } finally { await close(server); await rm(directory, { recursive: true, force: true }); }
});

test('FlashPrint path parsing rejects bounds and distinguishes repeated layer thickness from Z height', () => {
  const sample = ';generated by ffslicer 1.23.0 today\n;start gcode\nM104 S200 T0\nM140 S50 T0\n;layer:0.2\nG1 Z.2\nG1 X10 E1\n;layer:0.2\nG1 Z.4\nG1 X0 E2\n;end gcode\nM104 S0 T0\nM140 S0 T0\n';
  const report = inspectEngineOutput(sample);
  assert.equal(report.layers, 2);
  assert.equal(report.sample_paths[1][0], 0.4);
  assert.equal(report.extrusion_units, 'unverified');
  assert.throws(() => inspectEngineOutput(sample.replace('X10', 'X76')), /床面/);
  assert.throws(() => inspectEngineOutput(sample.replace('S200', 'S300')), /温度/);
});

test('real vendor CLI offline slicing', { skip: !process.env.VOXEL_FFSLICER_PATH }, async () => {
  const directory = await mkdtemp(join(tmpdir(), 'voxel-slice-'));
  const server = await createStudio({ dataRoot: directory });
  const base = 'http://127.0.0.1:' + await listen(server);
  try {
    const { slicer } = await (await fetch(base + '/api/health')).json();
    assert.equal(slicer.experimental, true);
    const entry = await (await post(base + '/api/generate', { prompt: EXAMPLES.plate })).json();
    assert.equal((await post(base + '/api/models/' + entry.id + '/slice', {})).status, 400);
    assert.equal((await post(base + '/api/models/' + entry.id + '/slice', {reviewedModel:'other'})).status, 400);
    assert.equal(entry.validation.plate_check.holes.length,4);
    const response = await post(base + '/api/models/' + entry.id + '/slice', {reviewedModel:entry.id});
    assert.equal(response.status, 200, await response.clone().text());
    const report = await response.json();
    assert.ok(report.layers >= 20 && report.deposition_moves > 100);
    assert.equal(report.printable, false);
    assert.equal(report.machine_profile, 'unverified');
    const output = await readFile(join(directory, 'slices', entry.id, 'experimental.g'), 'utf8');
    assert.ok(output.includes(';perimeter_shells: 3'));
    assert.equal((await fetch(base + '/files/' + entry.id + '/experimental.g')).status, 404);
  } finally { await close(server); await rm(directory, { recursive: true, force: true }); }
});


import { reviewDimensions } from '../lib/review.mjs';
test('explicit bounding box and independent height', () => {
  assert.deepEqual(reviewDimensions('整体尺寸 40×40×22毫米，总高22毫米',[40,40,22]).requested_mm,[40,40,22]);
  assert.throws(()=>reviewDimensions('整体尺寸40x40x22mm 总高10mm',[40,40,22]),/矛盾/);
  assert.throws(()=>reviewDimensions('总高10mm，总高12mm',[40,40,12]),/多组/);
});
test('stacked base height mismatch blocks generation', () => {
  assert.throws(()=> reviewDimensions('圆柱上方叠放方柱，总高22毫米',[40,40,12]),/不符/);
  assert.ok(reviewDimensions('上面叠一个方柱',[40,40,12]).warnings.some(x=>x.includes('叠放')));
  assert.ok(reviewDimensions('总高 22mm',[40,40,12],true).warnings.some(x=>x.includes('偏离')));
});

test('plate cross-sections at three depths validate position and size',()=>{
  const d=interpretTemplate(EXAMPLES.plate);
  const plate=Object.fromEntries(d.parameters.map(p=>[p.id,p.value]));
  const result=generateGeometry({plan:d.plan,template:true,plate}).validation.plate_check;
  assert.deepEqual(result.holes.map(h=>h.center_mm),[[8,8],[8,42],[72,8],[72,42]]);
  assert.deepEqual(result.holes[0].measured_mm,[5,5,5]);
  for(const wrong of [{hole:4},{inset:9}]) {
    assert.throws(()=>generateGeometry({plan:d.plan,template:true,plate:{...plate,...wrong}}),/截面/);
  }
});
test('two separately grounded parts are reported',()=>{
  const cube={op:'box',size:[12,12,6]};
  const plan={title:'Demo',reason:'',parameters:[],shape:{op:'union',children:[cube,{op:'translate',by:[20,0,0],child:cube}]}};
  const {validation}=generateGeometry({plan});
  assert.equal(validation.shells,2);
  assert.ok(validation.warnings.some(m=>m.includes('独立壳体')));
});

test('explicit length and width checks',()=>{
 assert.deepEqual(reviewDimensions('总长80毫米，总宽50mm，总高度5毫米',[80,50,5]).requested_mm,[80,50,5]);
 assert.throws(()=>reviewDimensions('overall width 17 mm',[12,18,4]),/不符/);
 assert.throws(()=>reviewDimensions('总长18mm 总长19mm',[18,4,2]),/矛盾/);
});

import {buildTemplate} from '../lib/templates.mjs';
test('tray checks volume, floor and eight cavity corners',()=>{
  const tray={length:80,width:60,height:20,wall:2.5};
  const {plan}=buildTemplate('tray',tray);
  const check=generateGeometry({plan,template:true,tray}).validation.tray_check;
  assert.deepEqual(check.cavity_mm,[75,55,17.5]);
  assert.throws(()=>generateGeometry({plan,tray:{...tray,wall:3}}),/体积/);
  assert.throws(()=>generateGeometry({plan,tray:{...tray,width:80,length:60}}),/角点/);
});

test('front hole stays inside the tray after a revision',async()=>{
  const prompt='做一个 90x58x30 的带开孔收纳盒，壁厚3毫米，孔径8毫米';
  const {plan,kind}=interpretTemplate(prompt);
  assert.equal(kind,'enclosure');
  const tray={length:90,width:58,height:30,wall:3,hole:8};
  assert.throws(()=>generateGeometry({plan,tray:{...tray,hole:6}}),/孔位/);
  assert.throws(()=>buildTemplate('enclosure',{length:16,wall:5,hole:8}),/边距/);
  const dir=await mkdtemp(join(tmpdir(),'tray-check-'));
  const server=await createStudio({dataRoot:dir,slicerExecutable:''});
  const base='http://127.0.0.1:'+await listen(server);
  try {
    const res=await post(base+'/api/generate',{prompt});
    assert.equal(res.status,201,await res.clone().text());
    const entry=await res.json();
    assert.deepEqual(entry.validation.front_check.holes[0].center_mm,[45,16.5]);
    const revision=await post(base+'/api/models/'+entry.id+'/revise',{parameters:{length:100,height:40,wall:4,hole:10}});
    assert.equal(revision.status,201,await revision.clone().text());
    const {validation:v}=await revision.json();
    assert.deepEqual(v.front_check.holes[0].center_mm,[50,22]);
    assert.deepEqual(v.tray_check.cavity_mm,[92,50,36]);
    assert.deepEqual(v.front_check.holes[0].measured_mm,[10,10,10]);
    assert.ok(Math.abs(v.volume_mm3-(100*58*40-92*50*36-Math.PI*25*4))<1);
  } finally {
    await close(server);
    await rm(dir,{recursive:true,force:true});
  }
});
