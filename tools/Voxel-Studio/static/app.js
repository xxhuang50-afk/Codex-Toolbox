import { createViewer } from './viewer.js';

const $ = id => document.getElementById(id);
const show = (element, visible) => { element.hidden = !visible; };
const labels = { 'model.stl': 'STL', 'model.scad': 'SCAD', 'model.3mf': '3MF', 'print-package.zip': '任务包 ZIP' };
let settings, current, viewer, busy = false, viewRequest = 0, cameraTimer, cameraActive = false, cameraURL, cameraGeneration = 0;
let layers = new Map();
const status = (message, error = false) => {
  $('status').textContent = message;
  $('status').dataset.error = String(error);
};
const option = (value, label) => new Option(label, value);
async function api(path, payload) {
  const response = await fetch(path, payload === undefined ? {} : {
    method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Voxel-Studio': '1' }, body: JSON.stringify(payload),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || '请求失败。');
  return body;
}
function setMode() {
  const template = $('mode').value === 'template';
  show($('kind-field'), template);
  show($('ai-revise'), !template && !!current);
}
function setBusy(value) {
  busy = value;
  for (const id of ['generate', 'ai-revise', 'save', 'save-source', 'slice', 'projects']) $(id).disabled = value;
  for (const button of $('revisions').querySelectorAll('button')) button.disabled = value;
}
async function act(action, message) {
  if (busy) return;
  setBusy(true);
  status(message);
  try { await action(); }
  catch (error) { status(error.message, true); }
  finally { setBusy(false); }
}

function setMetrics(validation) {
  const metrics = [
    ['外形尺寸', validation.dimensions_mm.join(' × ') + ' mm'],
    ['网格', validation.watertight ? '封闭' : '开放'],
    ['底面接触', validation.bed_contact_mm2 + ' mm²'],
  ];
  $('metrics').replaceChildren(...metrics.map(([key, value]) => {
    const box = document.createElement('div'), label = document.createElement('dt'), text = document.createElement('dd');
    label.textContent = key;
    text.textContent = value;
    box.append(label, text);
    return box;
  }));
  const centers = validation.plate_check?.holes.map(h=>'('+h.center_mm.join(', ')+')').join('、');
  const details = centers ? ['孔心 XY（mm）'+centers+'，孔径 '+validation.plate_check.holes[0].nominal_mm+' mm'] : [];
  if(validation.tray_check)details.push('内腔尺寸 '+validation.tray_check.cavity_mm.join(' × ')+' mm');
  if(validation.front_check){
    const hole=validation.front_check.holes[0];
    details.push('前壁孔心 XZ（mm）'+hole.center_mm.join(', ')+'，三截面孔径 '+hole.measured_mm.join(' / ')+' mm');
  }
  $('checks').textContent = [validation.wall_check,...details, ...validation.warnings].join('。') + '。';
}
function drawLayer() {
  const canvas = $('slice-preview');
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const scale = (canvas.height - 22) / 150;
  ctx.setTransform(scale, 0, 0, -scale, canvas.width / 2, canvas.height / 2);
  ctx.lineWidth = 0.5;
  ctx.strokeStyle = '#58758b';
  ctx.strokeRect(-75, -75, 150, 150);
  ctx.strokeStyle = '#81e2cf';
  ctx.beginPath();
  for (const [, x0, y0, x1, y1] of layers.get($('layer').value) || []) {
    ctx.moveTo(x0, y0);
    ctx.lineTo(x1, y1);
  }
  ctx.stroke();
  ctx.resetTransform();
}
function setSlice(report) {
  $('slice-status').textContent = report
    ? '试切片已生成 ' + report.layers + ' 层 · 喷嘴 ' + report.temperatures_c.nozzle + ' °C · 热床 ' + report.temperatures_c.bed + ' °C。' + report.reason
    : settings.slicer.detail;
  show($('slice'), settings.slicer.experimental && !report);
  show($('slice-preview'), !!report?.sample_paths.length);
  show($('layer-label'), !!report?.sample_paths.length);
  if (!report?.sample_paths.length) return;
  layers = new Map();
  for (const path of report.sample_paths) {
    const key = String(path[0]);
    if (!layers.has(key)) layers.set(key, []);
    layers.get(key).push(path);
  }
  $('layer').replaceChildren(...Array.from(layers.keys(), key => option(key, key + ' mm')));
  drawLayer();
}

async function setModel(model) {
  current = model;
  const request = ++viewRequest;
  $('model-title').textContent = model.title;
  $('method').textContent = model.method;
  $('preset').value = model.preset;
  const source = JSON.stringify(model.plan, null, 2);
  $('source-json').textContent = source;
  $('source-input').value = source;
  show($('source-form'), model.kind === 'freeform');
  show($('source-json'), model.kind !== 'freeform');
  show($('source'), true);
  show($('result'), true);
  setMode();
  setMetrics(model.validation);
  setSlice(model.slice);
  $('downloads').replaceChildren(...Object.entries(labels).map(([file, label]) => {
    const link = document.createElement('a');
    link.className = 'download';
    link.href = model.files[file];
    link.download = file;
    link.textContent = label;
    return link;
  }));
  $('parameters').replaceChildren(...model.parameters.map(param => {
    const group = document.createElement('div'), label = document.createElement('label'), input = document.createElement('input');
    input.type = 'number';
    input.id = 'param-' + param.id;
    input.name = param.id;
    input.step = 'any';
    input.required = true;
    input.value = param.value;
    label.htmlFor = input.id;
    label.textContent = param.label;
    group.append(label, input);
    return group;
  }));
  show($('parameter-form'), model.parameters.length > 0);
  try {
    if (!viewer) throw new Error('浏览器当前无法使用 WebGL 预览。');
    await viewer.show(model.files['model.stl']);
    if (request === viewRequest) show($('viewer-message'), false);
  } catch (error) {
    if (request === viewRequest) {
      $('viewer-message').textContent = error.message;
      show($('viewer-message'), true);
    }
  }
}
const dateFormat = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'short', timeStyle: 'short' });
async function versions(project) {
  const rows = project ? await api('/api/projects/' + project) : [];
  $('revisions').replaceChildren(...rows.map((entry, index) => {
    const button = document.createElement('button'), details = document.createElement('small');
    button.type = 'button';
    button.disabled = busy;
    button.textContent = '版本 ' + (rows.length - index) + ' · ' + entry.dimensions_mm.join(' × ') + ' mm';
    button.setAttribute('aria-current', String(current?.id === entry.id));
    details.textContent = dateFormat.format(new Date(entry.created)) + ' · ' + entry.prompt;
    button.append(details);
    button.onclick = () => act(async () => {
      await setModel(await api('/api/models/' + entry.id));
      await versions(entry.project);
      status('已打开历史版本。');
    }, '正在读取版本…');
    return button;
  }));
}
async function history(project, openLatest = false) {
  const rows = await api('/api/history');
  $('projects').replaceChildren(...(rows.length
    ? rows.map(entry => option(entry.project, entry.title + ' · ' + dateFormat.format(new Date(entry.created))))
    : [option('', '暂无项目')]));
  if (project && rows.some(entry => entry.project === project)) $('projects').value = project;
  if (openLatest && rows.length) await setModel(await api('/api/models/' + rows[0].id));
  await versions($('projects').value);
}
async function saveAndShow(path, body) {
  const model = await api(path, body);
  await setModel(model);
  await history(model.project);
  status(model.kind === 'freeform' ? '模型通过网格检查。请对照原始需求检查尺寸和构造。' : '模型通过模板尺寸和网格检查。');
}
function input() {
  return { prompt: $('prompt').value, mode: $('mode').value, kind: $('kind').value, preset: $('preset').value };
}

const deviceStates = { unconfigured: '未配置打印机 IP', unavailable: '设备不可达或未响应', unrecognized: '无法识别设备',
  idle: '空闲', printing: '打印中', paused: '已暂停', fault: '异常', busy: '设备忙', unknown: '状态未知' };
async function readDevice() {
  $('refresh-device').disabled = true;
  try {
    const result = await api('/api/printer/status');
    const temperatures = [['喷嘴', result.nozzle], ['热床', result.bed]].flatMap(([label, reading]) =>
      reading ? [label + ' ' + reading.current + ' °C' + (reading.target === null ? '' : ' / ' + reading.target + ' °C')] : []);
    $('device-status').textContent = [deviceStates[result.state] || '状态未知', result.model,
      result.firmware && '固件 ' + result.firmware, ...temperatures,
      Number.isInteger(result.progress_percent) && '进度 ' + result.progress_percent + '%',
      ...(result.alerts || [])].filter(Boolean).join(' · ');
  } catch {
    $('device-status').textContent = '状态读取失败。';
  } finally { $('refresh-device').disabled = false; }
}
async function cameraFrame(generation) {
  try {
    const response = await fetch('/api/printer/camera');
    if (!response.ok) throw new Error('摄像头未开启或画面不可达。');
    const image = await response.blob();
    if (!cameraActive || generation !== cameraGeneration) return;
    if (cameraURL) URL.revokeObjectURL(cameraURL);
    cameraURL = URL.createObjectURL(image);
    $('camera-image').src = cameraURL;
    show($('camera-image'), true);
    $('camera-status').textContent = '最近画面 ' + new Date().toLocaleTimeString('zh-CN');
  } catch (error) {
    if (generation !== cameraGeneration) return;
    show($('camera-image'), false);
    $('camera-status').textContent = error.message;
  } finally {
    if (cameraActive && generation === cameraGeneration) cameraTimer = setTimeout(() => cameraFrame(generation), 2000);
  }
}
$('camera-toggle').onclick = () => {
  cameraActive = !cameraActive;
  cameraGeneration++;
  $('camera-toggle').textContent = cameraActive ? '关闭画面' : '查看摄像头';
  if (cameraActive) cameraFrame(cameraGeneration);
  else {
    clearTimeout(cameraTimer);
    if (cameraURL) URL.revokeObjectURL(cameraURL);
    cameraURL = null;
    show($('camera-image'), false);
    $('camera-status').textContent = '';
  }
};

$('mode').onchange = setMode;
$('layer').onchange = drawLayer;
$('refresh-device').onclick = readDevice;
$('reset').onclick = () => viewer?.reset();
$('projects').onchange = () => act(async () => {
  const rows = await api('/api/projects/' + $('projects').value);
  if (rows.length) await setModel(await api('/api/models/' + rows[0].id));
  await versions($('projects').value);
  status('已打开项目。');
}, '正在读取项目…');
$('design-form').onsubmit = event => {
  event.preventDefault();
  act(() => saveAndShow('/api/generate', input()), '正在建模与检查网格…');
};
$('ai-revise').onclick = () => act(() => saveAndShow('/api/models/' + current.id + '/revise', input()), '正在解析修改要求…');
$('parameter-form').onsubmit = event => {
  event.preventDefault();
  const parameters = Object.fromEntries([...new FormData(event.currentTarget)].map(([key, value]) => [key, Number(value)]));
  act(() => saveAndShow('/api/models/' + current.id + '/revise', { parameters, preset: $('preset').value }), '正在重建并保存新版本…');
};
$('source-form').onsubmit = event => {
  event.preventDefault();
  act(async () => {
    let plan;
    try { plan = JSON.parse($('source-input').value); }
    catch { throw new Error('CAD JSON 格式无效。'); }
    await saveAndShow('/api/models/' + current.id + '/revise', { plan, preset: $('preset').value });
  }, '正在校验几何并保存新版本…');
};
$('slice').onclick = () => act(async () => {
  const model = current;
  const dimensions = model.validation.dimensions_mm.join(' × ');
  if (!window.confirm('确认已核对 ' + dimensions + ' mm 的模型及警告？仅生成离线试切片，未验证 MP Voxel 固件兼容性。')) {
    status('已取消试切片。');
    return;
  }
  const report = await api('/api/models/' + model.id + '/slice', {reviewedModel:model.id});
  if (current.id !== model.id) return;
  setSlice(report);
  status('离线试切片完成。正式打印文件需要现场校准和确认。');
}, '正在使用 FlashPrint 引擎试切片…');

async function start() {
  try { viewer = createViewer($('viewer')); }
  catch { $('viewer-message').textContent = '浏览器当前无法使用 WebGL 预览。'; }
  setBusy(true);
  try {
    settings = await api('/api/health');
    for (const [id, name] of Object.entries(settings.templates)) {
      $('kind').add(option(id, name));
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = name;
      button.onclick = () => {
        $('prompt').value = settings.examples[id];
        $('mode').value = 'template';
        $('kind').value = id;
        setMode();
      };
      $('examples').append(button);
    }
    for (const [id, preset] of Object.entries(settings.presets)) {
      $('preset').add(option(id, preset.name + ' · ' + preset.layer_height_mm + ' mm'));
    }
    if (settings.cloud) $('mode').add(option('cloud', '云端 AI'));
    show($('camera-toggle'), settings.cameraConfigured);
    await history(undefined, true);
    status('工作站就绪。');
    await readDevice();
  } catch (error) { status(error.message, true); }
  finally { setBusy(false); }
}
start();
