import { execFile } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, mkdtemp, readFile, rename, rm, stat, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { promisify } from 'node:util';
import { PRESETS, requireInput } from './design.mjs';

const exec = promisify(execFile);
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const engineHash = '171329cd352ff3936a78b81fcae0242138c6a9e8e9a387dc522691cfbe2e4722';
const MAX_OUTPUT = 32 * 1024 * 1024;

function centerOnBed(mesh) {
  const min = [Infinity, Infinity], max = [-Infinity, -Infinity];
  const count = mesh.readUInt32LE(80);
  requireInput(mesh.length === 84 + count * 50 && count > 0, '试切片需要有效的二进制 STL。');
  for (let triangle = 0; triangle < count; triangle++) {
    for (let vertex = 0; vertex < 3; vertex++) {
      const start = 96 + triangle * 50 + vertex * 12;
      for (let axis = 0; axis < 2; axis++) {
        const value = mesh.readFloatLE(start + axis * 4);
        min[axis] = Math.min(min[axis], value);
        max[axis] = Math.max(max[axis], value);
      }
    }
  }
  for (let triangle = 0; triangle < count; triangle++) {
    for (let vertex = 0; vertex < 3; vertex++) {
      const start = 96 + triangle * 50 + vertex * 12;
      for (let axis = 0; axis < 2; axis++) {
        const offset = start + axis * 4;
        mesh.writeFloatLE(mesh.readFloatLE(offset) - (min[axis] + max[axis]) / 2, offset);
      }
    }
  }
  return mesh;
}

export class ManualFlashPrintAdapter {
  async status() {
    return { state: 'manual_flashprint_required', detail: '需要 MP FlashPrint 手动切片。', experimental: false };
  }
}

export class FlashPrintProbeAdapter extends ManualFlashPrintAdapter {
  constructor(executable, root) {
    super();
    this.executable = resolve(executable);
    this.root = root;
  }
  async status() {
    try {
      if (sha256(await readFile(this.executable)) === engineHash) return {
        state: 'experimental_preview', experimental: true, engine: 'MP FlashPrint 4.0.0 / ffslicer 1.23.0',
        detail: '可以用官方包内引擎离线生成路径预览。打印文件需由 MP FlashPrint 选定 MP Voxel 后正式导出。',
      };
    } catch (error) {
      console.error('FlashPrint engine:', error.code);
    }
    return super.status();
  }

  async slice(stlPath, printer, materialId, id) {
    requireInput((await this.status()).experimental, '需要已核验的 MP FlashPrint 4.0.0 切片引擎。');
    requireInput(printer.name === 'Monoprice MP Voxel' && Object.hasOwn(PRESETS, materialId), '切片配置无效。');
    const preset = PRESETS[materialId];
    await mkdir(this.root, { recursive: true });
    const staging = await mkdtemp(join(this.root, '.slice-'));
    try {
      const configPath = join(dirname(this.executable), 'default-fdm.cfg');
      let config = await readFile(configPath, 'utf8');
      config = config.replace(/^layerHeight\s*=.*$/m, 'layerHeight = ' + preset.layer_height_mm)
        .replace(/^count\s*=.*$/m, 'count = ' + preset.perimeters)
        .replace(/^density\s*=.*$/m, 'density = ' + preset.infill_percent / 100);
      await writeFile(join(staging, 'preview.cfg'), config);
      await writeFile(join(staging, 'preview.stl'), centerOnBed(await readFile(stlPath)));
      const args = ['--config', 'preview.cfg', '--maxsize', '150x150x150', '--material-name', 'PLA',
        '--model', 'file:preview.stl*format:stl*extruder:0*type:model', '--gcode', 'experimental.g'];
      const { stdout, stderr } = await exec(this.executable, args, {
        cwd: staging, timeout: 60_000, maxBuffer: 4_000_000, windowsHide: true,
      });
      const file = join(staging, 'experimental.g');
      requireInput((await stat(file)).size <= MAX_OUTPUT, '切片输出文件过大。');
      const output = await readFile(file, 'utf8');
      const preview = inspectEngineOutput(output);
      const report = { ...preview, created: new Date().toISOString(), sha256: sha256(output),
        material: preset.name, engine: 'ffslicer 1.23.0', state: 'experimental_unverified',
        printable: false, reason: '引擎默认起止代码为 Dreamer；MP Voxel 机型、挤出模式和真机固件尚待对照官方 GUI 产物。' };
      await writeFile(join(staging, 'slicer.log'), JSON.stringify({ args, engineHash }) + '\n' + stdout + '\n' + stderr);
      await writeFile(join(staging, 'report.json'), JSON.stringify(report, null, 2));
      await rename(staging, join(this.root, id));
      return report;
    } catch (error) {
      if (error.code === 'EEXIST' || error.code === 'ENOTEMPTY' || error.code === 'EPERM') {
        const existing = await this.report(id);
        if (existing) return existing;
      }
      throw error;
    } finally {
      await rm(staging, { recursive: true, force: true });
    }
  }

  async report(id) {
    try {
      const folder=join(this.root,id);
      const meta=JSON.parse(await readFile(join(folder,'report.json'),'utf8'));
      const file=join(folder,'experimental.g');
      requireInput((await stat(file)).size<=MAX_OUTPUT,'离线预览文件超过上限。');
      const output=await readFile(file);
      requireInput(meta.sha256===sha256(output)&&meta.printable===false&&meta.state==='experimental_unverified',
        '历史预览标记或摘要不一致，不能使用。');
      return {...inspectEngineOutput(output.toString('utf8')),state:'experimental_unverified',printable:false,
        created:meta.created,sha256:meta.sha256,engine:'ffslicer 1.23.0',material:meta.material,
        reason:'仅离线路径预览，正式文件必须在厂商软件中复核。'};
    }
    catch (error) { if (error.code === 'ENOENT') return null; throw error; }
  }
}

export function inspectEngineOutput(output) {
  requireInput(output.startsWith(';generated by ffslicer 1.23.0 ') &&
    output.includes(';start gcode') && output.includes(';end gcode'), '切片输出缺少预期的版本或起止代码。');
  const start = output.indexOf(';start gcode');
  const end = output.indexOf(';end gcode');
  requireInput(start < end && /M104 S0 T0/.test(output.slice(end)) && /M140 S0 T0/.test(output.slice(end)),
    '切片结束段缺少关温命令。');
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  const position = [0, 0, 0];
  const layers = new Set();
  const paths = [];
  const sampled = new Map();
  const temperatures = { nozzle: 0, bed: 0 };
  let layer = 0, extrusion = 0, moves = 0;
  for (const line of output.split(/\r?\n/)) {
    const level = /^;layer:([.\d]+)/.exec(line);
    if (level) {
      const thickness = Number(level[1]);
      requireInput(thickness > 0 && thickness <= 1, '切片层厚超出试验范围。');
      layer++;
    }
    const heat = /^(M104|M109|M140|M190)\s+S([.\d-]+)/.exec(line);
    if (heat) {
      const field = ['M104', 'M109'].includes(heat[1]) ? 'nozzle' : 'bed';
      const value = Number(heat[2]);
      requireInput(value >= 0 && value <= (field === 'nozzle' ? 240 : 80), '切片温度超出试验 PLA 范围。');
      temperatures[field] = Math.max(temperatures[field], value);
    }
    if (!/^G[01]\s/.test(line)) continue;
    const old = position.slice();
    const words = Object.fromEntries([...line.split(';', 1)[0].matchAll(/([XYZE])(-?(?:\d+(?:\.\d*)?|\.\d+))/g)]
      .map(match => [match[1], Number(match[2])]));
    for (const [i, axis] of ['X', 'Y', 'Z'].entries()) {
      if (!Object.hasOwn(words, axis)) continue;
      position[i] = words[axis];
      requireInput(i < 2 ? Math.abs(position[i]) <= 75 : position[i] >= 0 && position[i] <= 150, '切片移动超出名义床面。');
    }
    const extrudes = Object.hasOwn(words, 'E') && words.E > extrusion;
    if (Object.hasOwn(words, 'E')) extrusion = words.E;
    if (!layer || !extrudes || (old[0] === position[0] && old[1] === position[1])) continue;
    layers.add(layer);
    for (const [i, value] of position.entries()) { min[i] = Math.min(min[i], value); max[i] = Math.max(max[i], value); }
    moves++;
    const samples = sampled.get(layer) || 0;
    if (layer <= 6 && samples < 300) {
      paths.push([position[2], old[0], old[1], position[0], position[1]]);
      sampled.set(layer, samples + 1);
    }
  }
  requireInput(layers.size > 0 && moves > 0 && temperatures.nozzle > 0, '切片未生成有效层和挤出路径。');
  return { layers: layers.size, deposition_moves: moves, sample_paths: paths, bounds_mm: { min, max },
    temperatures_c: temperatures, extrusion_units: 'unverified', machine_profile: 'unverified',
    start_end: 'present_unverified' };
}
