import { reviewDimensions } from './lib/review.mjs';
import { createServer } from 'node:http';
import { createHash, timingSafeEqual } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Worker } from 'node:worker_threads';
import { InputError, MACHINE, PRESETS, editValues, record, requireInput } from './lib/design.mjs';
import { EXAMPLES, TEMPLATES, buildTemplate, interpretTemplate } from './lib/templates.mjs';
import { AI_PROVIDERS, interpretAI, providerAvailable } from './lib/ai.mjs';
import { FILES, openStore } from './lib/store.mjs';
import { FlashPrintProbeAdapter, ManualFlashPrintAdapter } from './lib/slicer.mjs';
import { PrinterAdapter } from './lib/printer.mjs';

const ROOT = dirname(fileURLToPath(import.meta.url));
const idPattern = '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}';
const idMatch = new RegExp('^' + idPattern + '$');
const types = { html: 'text/html; charset=utf-8', css: 'text/css; charset=utf-8', js: 'text/javascript; charset=utf-8' };
const assets = new Set(['local.js', 'app.js', 'viewer.js', 'style.css', 'vendor/three.module.min.js',
  'vendor/three.core.min.js', 'vendor/OrbitControls.js', 'vendor/STLLoader.js']);
const digest = value => createHash('sha256').update(value).digest();
const errorText = error => error instanceof InputError ? error.message : '操作失败，请查看服务日志。';
const own = (obj, key) => typeof key === 'string' && Object.hasOwn(obj, key);

function geometryWorker(data) {
  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL('./lib/cad-worker.mjs', import.meta.url), {
      workerData: data, resourceLimits: { maxOldGenerationSizeMb: 96, stackSizeMb: 4 },
    });
    const timer = setTimeout(() => { worker.terminate(); reject(new InputError('CAD 运算超时。')); }, 12_000);
    worker.once('message', ({ error, geometry }) => {
      clearTimeout(timer);
      if (error) reject(new InputError(error));
      else resolve(geometry);
    });
    worker.once('error', error => { clearTimeout(timer); reject(error); });
    worker.once('exit', () => { clearTimeout(timer); reject(new InputError('CAD 工作进程已退出。')); });
  });
}
async function readJSON(req) {
  requireInput(/^application\/json(?:\s*;|$)/i.test(req.headers['content-type'] || '') &&
    req.headers['x-voxel-studio'] === '1', '请求类型无效。');
  const length = Number(req.headers['content-length']);
  requireInput(Number.isInteger(length) && length > 0 && length <= 24_000, '请求体大小无效。');
  let bytes = 0;
  const chunks = [];
  for await (const chunk of req) {
    bytes += chunk.length;
    requireInput(bytes <= 24_000, '请求体过大。');
    chunks.push(chunk);
  }
  let body;
  try { body = JSON.parse(Buffer.concat(chunks).toString('utf8')); }
  catch { throw new InputError('JSON 格式无效。'); }
  requireInput(record(body), '需要 JSON 对象。');
  return body;
}
function promptText(value) {
  requireInput(typeof value === 'string' && value.trim() && value.length <= 2400, '请输入 1–2400 字的设计描述。');
  return value.trim();
}

export async function createStudio(options = {}) {
  const dataRoot = resolve(options.dataRoot || process.env.VOXEL_DATA || join(ROOT, 'data'));
  const store = await openStore(dataRoot);
  let printer = options.printer || new PrinterAdapter(process.env.VOXEL_PRINTER_IP, process.env.VOXEL_CAMERA === '1');
  const executable = options.slicerExecutable ?? process.env.VOXEL_FFSLICER_PATH;
  const slicer = executable ? new FlashPrintProbeAdapter(executable, join(dataRoot, 'slices')) : new ManualFlashPrintAdapter();
  const remoteHost = process.env.VOXEL_TAILNET_HOST?.toLowerCase();
  const remotePassword = process.env.VOXEL_TAILNET_PASSWORD;
  const remoteDigest = remotePassword && digest('voxel:' + remotePassword);
  const index = await readFile(join(ROOT, 'index.html'));
  const activeSlices = new Map();
  let activeCad = 0;
  const send = (res, status, body, type = 'application/json; charset=utf-8', extra = {}) => {
    const bytes = typeof body === 'string' || ArrayBuffer.isView(body) ? body : JSON.stringify(body);
    res.writeHead(status, {
      'Content-Type': type, 'Content-Length': Buffer.byteLength(bytes), 'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer',
      'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
      ...extra,
    });
    res.end(bytes);
  };
  function authorize(req, res) {
    const host = req.headers.host?.toLowerCase();
    const direct = !req.headers['x-forwarded-host'] && !req.headers['x-forwarded-proto'];
    const local = direct && ['127.0.0.1', 'localhost'].some(name => host === name + ':' + server.address().port);
    const forwardedHost = req.headers['x-forwarded-host']?.toLowerCase();
    const served = req.headers['x-forwarded-proto'] === 'https' && !!req.headers['tailscale-user-login'];
    const remote = !!(remoteHost && remoteDigest && served && (host === remoteHost || forwardedHost === remoteHost)
      && remoteHost.endsWith('.ts.net'));
    if (!local && !remote) { send(res, 403, { error: '主机未经授权。' }); return false; }
    if (remote) {
      const basic = /^Basic ([A-Za-z0-9+/=]{1,512})$/i.exec(req.headers.authorization || '');
      if (!basic || !timingSafeEqual(digest(Buffer.from(basic[1], 'base64')), remoteDigest)) {
        send(res, 401, { error: '请登录私有工作站。' }, undefined, { 'WWW-Authenticate': 'Basic realm="Voxel Studio"' });
        return false;
      }
    }
    const origin = req.headers.origin;
    if (req.headers['sec-fetch-site'] === 'cross-site' || origin && origin !== (remote ? 'https://' + remoteHost : 'http://' + host)) {
      send(res, 403, { error: '请求来源未经授权。' }); return false;
    }
    return true;
  }
  async function createRevision(body, parent) {
    requireInput(activeCad < 2, '工作站正忙，请稍后重试。');
    activeCad++;
    try {
      const preset = body.preset ?? parent?.preset ?? 'standard';
      requireInput(own(PRESETS, preset), '切片预设无效。');
      let kind, plan, dimensions, parameters, method, prompt;
      if (parent?.kind === 'freeform' && body.plan !== undefined) {
        requireInput(record(body.plan), 'CAD 方案应为 JSON 对象。');
        kind = parent.kind;
        plan = body.plan;
        parameters = plan.parameters;
        prompt = parent.prompt;
        method = 'CAD 方案编辑';
      } else if (parent && body.parameters !== undefined) {
        const edited = editValues(parent.parameters, body.parameters);
        kind = parent.kind;
        if (kind === 'freeform') {
          plan = { ...parent.plan, parameters: edited };
          parameters = edited;
        } else ({ plan, dimensions, parameters } = buildTemplate(kind, Object.fromEntries(edited.map(p => [p.id, p.value]))));
        prompt = parent.prompt;
        method = '参数修改';
      } else {
        prompt = promptText(body.prompt);
        const mode = body.mode ?? 'template';
        requireInput(mode === 'template' || own(AI_PROVIDERS, mode), '建模模式无效。');
        if (mode === 'template') {
          ({ kind, plan, dimensions, parameters } = interpretTemplate(prompt, body.kind ?? 'auto'));
          method = '离线模板';
        } else {
          kind = 'freeform';
          plan = await interpretAI(prompt, mode, parent?.plan);
          parameters = plan.parameters;
          method = { local: '本机 Qwen', ollama: '本地 Ollama', cloud: '云端 AI' }[mode];
        }
      }
      const tray = ['tray','enclosure'].includes(kind) ? Object.fromEntries(parameters.map(({id,value})=>[id,value])) : undefined;
      const plate = kind === 'plate' ? Object.fromEntries(parameters.map(({id,value})=>[id,value])) : undefined;
      const geometry = await geometryWorker({ plan, expected: dimensions, template: kind !== 'freeform', plate, tray });
      if (kind === 'freeform') {
        const review = reviewDimensions(prompt, geometry.validation.dimensions_mm, !!parent && (body.plan !== undefined || body.parameters !== undefined));
        geometry.validation.review = review;
        geometry.validation.warnings.push(...review.warnings);
      }
      return await store.save({ title: plan.title, prompt, plan, kind, parameters, preset, method, parent: parent?.id ?? null }, geometry);
    } finally {
      activeCad--;
    }
  }
  async function route(req, res) {
    if (!authorize(req, res)) return;
    const path = req.url.split('?', 1)[0];
    let match;
    if (req.method === 'GET') {
      if (path === '/') return send(res, 200, index, types.html);
      if (path === '/favicon.ico') return send(res, 204, '');
      if (path === '/static/unzip.js') return send(res, 200, await readFile(join(ROOT,'vendor/fflate.mjs')), types.js);
      if (path.startsWith('/static/') && assets.has(path.slice(8))) {
        return send(res, 200, await readFile(join(ROOT, path.slice(1))), types[path.split('.').at(-1)]);
      }
      if (path === '/api/health') return send(res, 200, {
        ready: true, toolbox21:true, localSession:process.env.VOXEL_LOCAL_APP==='1', machine: MACHINE, templates: Object.fromEntries(Object.entries(TEMPLATES).map(([key, value]) => [key, value.name])),
        examples: EXAMPLES, presets: PRESETS, cloud: providerAvailable(AI_PROVIDERS.cloud), slicer: await slicer.status(),
        printerConfigured: !!printer.ip, cameraConfigured: !!printer.cameraEnabled,
      });
      if (path === '/api/history') return send(res, 200, store.list());
      match = new RegExp('^/api/projects/(' + idPattern + ')$').exec(path);
      if (match) return send(res, 200, store.list(match[1]));
      match = new RegExp('^/api/models/(' + idPattern + ')$').exec(path);
      if (match) {
        const entry = store.get(match[1]);
        if (entry) {
          try { return send(res,200,{...entry,slice:await slicer.report?.(entry.id)??null}); }
          catch { return send(res,200,{...entry,slice:null,sliceWarning:'历史预览校验失败，仍可手动导出模型。'}); }
        }
      }
      match = new RegExp('^/files/(' + idPattern + ')/([a-z0-9._-]+)$').exec(path);
      if (match && own(FILES, match[2])) {
        const bytes = await store.file(match[1], match[2]);
        if (bytes) return send(res, 200, bytes, FILES[match[2]]);
      }
      if (path === '/api/printer/status') {
        try { return send(res,200,{...await printer.status(),protocol_verified_on_user_device:false}); }
        catch { return send(res,200,{state:'unavailable',protocol_verified_on_user_device:false}); }
      }
      if (path === '/api/printer/camera') {
        const jpeg = await printer.camera();
        return jpeg ? send(res, 200, jpeg, 'image/jpeg') : send(res, 503, { error: '摄像头未配置、未开启或暂时不可达。' });
      }
    }
    if (req.method === 'POST') {
      if (path === '/api/device-session' && process.env.VOXEL_LOCAL_APP === '1') {
        requireInput(req.headers.origin === 'http://127.0.0.1:'+server.address().port,'请使用本机窗口');
        const cfg=await readJSON(req);
        requireInput(typeof cfg.ip==='string' && cfg.reviewed===true,'请核对设备地址');
        printer=new PrinterAdapter(cfg.ip.trim(),false);
        return send(res,200,{configured:!!printer.ip});
      }
      if (path === '/api/generate') return send(res, 201, await createRevision(await readJSON(req), null));
      match = new RegExp('^/api/models/(' + idPattern + ')/(revise|slice)$').exec(path);
      if (match) {
        const entry = store.get(match[1]);
        if (!entry) return send(res, 404, { error: '版本不存在。' });
        const body = await readJSON(req);
        if (match[2] === 'revise') return send(res, 201, await createRevision(body, entry));
        requireInput(slicer instanceof FlashPrintProbeAdapter, '需要 MP FlashPrint 手动切片。');
        requireInput(body.reviewedModel === entry.id, '请先核对该版本几何并确认仅生成离线预览。');
        const existing = await slicer.report(entry.id);
        if (existing) return send(res, 200, existing);
        if (!activeSlices.has(entry.id)) {
          requireInput(activeSlices.size < 2, '切片引擎正忙，请稍后重试。');
          activeSlices.set(entry.id, slicer.slice(join(dataRoot, 'models', entry.id, 'model.stl'), MACHINE, entry.preset, entry.id)
            .finally(() => activeSlices.delete(entry.id)));
        }
        return send(res, 200, await activeSlices.get(entry.id));
      }
    }
    return send(res, 404, { error: '地址不存在。' });
  }
  const server = createServer((req, res) => {
    route(req, res).catch(error => {
      if (!(error instanceof InputError)) console.error(req.method, error.code || error.message);
      if (!res.headersSent && !res.destroyed) send(res, error instanceof InputError ? 400 : 500, { error: errorText(error) });
    });
  });
  server.on('close', store.close);
  return server;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.VOXEL_PORT || 8765);
  const server = await createStudio();
  if(process.env.VOXEL_LOCAL_APP==='1'){
    let last=Date.now()
    server.on('request',()=>last=Date.now())
    setInterval(()=>{if(Date.now()-last>30*60*1000)server.close()},60000).unref()
  }
  server.listen(port, '127.0.0.1', () => console.log('Voxel Studio · http://127.0.0.1:' + port));
}
