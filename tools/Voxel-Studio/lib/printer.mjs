import { createConnection, isIPv4 } from 'node:net';
import { get } from 'node:http';
import { requireInput } from './design.mjs';

export function isPrivateIPv4(ip) {
  if (!isIPv4(ip)) return false;
  const [a, b] = ip.split('.').map(Number);
  return a === 10 || a === 172 && b >= 16 && b <= 31 || a === 192 && b === 168;
}
const commands = ['M115', 'M105', 'M119', 'M27'];
function query(ip, port, command) {
  return new Promise((resolve, reject) => {
    const socket = createConnection({ host: ip, port });
    const timer = setTimeout(() => socket.destroy(new Error('timeout')), 2200);
    let response = '';
    socket.setEncoding('ascii');
    socket.on('connect', () => socket.write('~' + command + '\r\n'));
    socket.on('data', chunk => {
      response += chunk;
      if (response.length > 8192) return socket.destroy(new Error('oversized reply'));
      if (/(?:^|\n)\s*ok\s*(?:\r?\n|$)/i.test(response) && /\n[^\r\n]+/.test(response.trim())) {
        socket.destroy();
        resolve(response);
      }
    });
    socket.on('error', reject);
    socket.on('close', () => { clearTimeout(timer); reject(new Error('incomplete reply')); });
  });
}

export function printerIdentity(text) {
  return {
    model: /(?:Machine Type|Machine Name|Printer Name):\s*([^\r\n]+)/i.exec(text)?.[1]?.trim() || null,
    firmware: /Firmware(?: Version)?:\s*([^\r\n]+)/i.exec(text)?.[1]?.trim() || null,
  };
}
export function parsePrinterStatus(temperature, machine, progress) {
  const temp = label => {
    const match = new RegExp('(?:^|\\s)(?:' + label + '):\\s*(-?\\d+(?:\\.\\d+)?)\\s*(?:/\\s*(\\d+(?:\\.\\d+)?))?', 'i').exec(temperature);
    return match ? { current: Number(match[1]), target: match[2] ? Number(match[2]) : null } : null;
  };
  const rawState = /MachineStatus:\s*([A-Z_-]+)/i.exec(machine)?.[1]?.toUpperCase() || null;
  const state = { READY: 'idle', IDLE: 'idle', BUILDING: 'printing', PRINTING: 'printing',
    PAUSED: 'paused', PAUSE: 'paused', ERROR: 'fault', BUSY: 'busy' }[rawState] || 'unknown';
  const match = /(?:SD printing byte|Print progress):?\s*(\d+)\s*\/\s*(\d+)/i.exec(progress);
  const fraction = match && +match[2] > 0 && +match[1] <= +match[2] && ['printing', 'paused'].includes(state)
    ? Math.round(100 * Number(match[1]) / Number(match[2])) : null;
  const nozzle = temp('T0|T'), bed = temp('B');
  const alerts = [];
  if ([nozzle, bed].some(value => value && (value.current < 0 || value.current > 280 || value.target > 280)) ||
      bed && (bed.current > 120 || bed.target > 120)) alerts.push('温度读数异常，请到设备旁检查。');
  if (/filament(?:status)?\s*:\s*(?:out|empty|runout|missing)/i.test(machine)) alerts.push('设备报告缺料，请现场检查。');
  if (state === 'fault') alerts.push('设备报告故障，请现场检查。');
  return { state: alerts.length ? 'fault' : state, nozzle, bed, progress_percent: fraction, alerts };
}

function readCamera(ip, port) {
  return new Promise((resolve, reject) => {
    const request = get({ host: ip, port, path: '/?action=stream', signal: AbortSignal.timeout(3500) }, response => {
      if (response.statusCode !== 200 || !/^(?:image\/jpeg|multipart\/x-mixed-replace)/i.test(response.headers['content-type'] || '')) {
        response.destroy(); reject(new Error('camera format')); return;
      }
      const chunks = [];
      let bytes = 0;
      response.on('data', chunk => {
        chunks.push(chunk);
        bytes += chunk.length;
        if (bytes > 2_000_000) return request.destroy(new Error('oversized frame'));
        const raw = Buffer.concat(chunks, bytes);
        const start = raw.indexOf(Buffer.from([255, 216]));
        const end = start === -1 ? -1 : raw.indexOf(Buffer.from([255, 217]), start + 2);
        if (end >= 0) { resolve(raw.subarray(start, end + 2)); request.destroy(); }
      });
      response.on('end', () => reject(new Error('no JPEG')));
      response.on('error', reject);
    });
    request.on('error', reject);
  });
}

export class PrinterAdapter {
  constructor(ip, camera, options = {}) {
    requireInput(!ip || isPrivateIPv4(ip) || options.test === true && ip === '127.0.0.1', '设备 IP 必须是局域网 IPv4。');
    this.ip = ip;
    this.cameraEnabled = camera;
    this.port = options.port || 8899;
    this.cameraPort = options.cameraPort || 8080;
  }
  async discover() {
    if (!this.ip) return { state: 'unconfigured' };
    try {
      const identity = printerIdentity(await query(this.ip, this.port, commands[0]));
      if (!identity.model || !/voxel|adventurer\s*(?:iii|3)/i.test(identity.model)) return { state: 'unrecognized' };
      return { state: 'reachable', ...identity };
    } catch (error) {
      console.info('Printer identity unavailable:', error.message);
      return { state: 'unavailable' };
    }
  }
  async status() {
    const identity = await this.discover();
    const observed = new Date().toISOString();
    if (identity.state !== 'reachable') return { ...identity, observed };
    const responses = [];
    for (const command of commands.slice(1)) {
      try { responses.push(await query(this.ip, this.port, command)); }
      catch (error) { console.info('Printer query unavailable:', command, error.message); responses.push(''); }
    }
    return { ...identity, ...parsePrinterStatus(...responses), observed, protocol_verified_on_user_device: false };
  }
  async camera() {
    if (!this.ip || !this.cameraEnabled) return null;
    try { return await readCamera(this.ip, this.cameraPort); }
    catch (error) { console.info('Camera frame unavailable:', error.message); return null; }
  }
}
