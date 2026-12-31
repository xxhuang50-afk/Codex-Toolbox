import { parentPort, workerData } from 'node:worker_threads';
import { generateGeometry } from './geometry.mjs';
import { InputError } from './design.mjs';

try {
  parentPort.postMessage({ geometry: generateGeometry(workerData) });
} catch (error) {
  parentPort.postMessage({ error: error instanceof InputError ? error.message : 'CAD 内核无法完成此几何。' });
}
