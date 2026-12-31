import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { DatabaseSync } from 'node:sqlite';
import { join } from 'node:path';
import { randomUUID } from 'node:crypto';
import { MACHINE, PRESETS, requireInput } from './design.mjs';
import { zip } from './geometry.mjs';

export const FILES = {
  'model.stl': 'application/octet-stream',
  'model.scad': 'text/plain; charset=utf-8',
  'model.3mf': 'application/vnd.ms-package.3dmanufacturing-3dmodel+xml',
  'design.json': 'application/json; charset=utf-8',
  'print_profile.json': 'application/json; charset=utf-8',
  'validation.json': 'application/json; charset=utf-8',
  'print-package.zip': 'application/zip',
};
const json = obj => JSON.stringify(obj, null, 2);
const instruction = '在 MP FlashPrint 选择 MP Voxel，导入 STL。使用已校准材料参数，预览路径和支撑，再保存 .gx 或 .g。打印前到机器旁检查平台、耗材及机型，现场启动并看护。';
export async function openStore(root) {
  const modelRoot = join(root, 'models');
  await mkdir(modelRoot, { recursive: true });
  const db = new DatabaseSync(join(root, 'studio.sqlite'));
  db.exec('PRAGMA foreign_keys=ON; PRAGMA journal_mode=WAL; PRAGMA busy_timeout=4000;');
  db.exec('CREATE TABLE IF NOT EXISTS revisions (id TEXT PRIMARY KEY, project TEXT NOT NULL, parent TEXT REFERENCES revisions(id), created TEXT NOT NULL, data TEXT NOT NULL); CREATE INDEX IF NOT EXISTS by_project ON revisions(project, created DESC);');
  const get = id => {
    const row = db.prepare('SELECT data FROM revisions WHERE id=?').get(id);
    return row ? JSON.parse(row.data) : null;
  };
  function list(project) {
    const rows = project ? db.prepare('SELECT data FROM revisions WHERE project=? ORDER BY rowid DESC LIMIT 200').all(project)
      : db.prepare('SELECT r.data FROM revisions r JOIN (SELECT MAX(rowid) AS latest FROM revisions GROUP BY project) p ON r.rowid=p.latest ORDER BY r.rowid DESC LIMIT 100').all();
    return rows.map(({ data }) => {
      const { id, project, parent, title, validation, created, prompt } = JSON.parse(data);
      return { id, project, parent, title, dimensions_mm: validation.dimensions_mm, created, prompt };
    });
  }
  async function save(details, geometry) {
    const id = randomUUID();
    const parent = details.parent ? get(details.parent) : null;
    requireInput(!details.parent || parent, '找不到要修改的版本。');
    const project = parent?.project ?? id;
    const created = new Date().toISOString();
    const entry = { ...details, id, project, created, validation: geometry.validation,
      files: Object.fromEntries(Object.keys(FILES).map(name => [name, '/files/' + id + '/' + name])),
    };
    const files = {
      'model.stl': geometry.mesh, 'model.scad': geometry.scad, 'model.3mf': geometry.threeMF,
      'design.json': json({ schema_version: 1, kind: entry.kind, parameters: entry.parameters,
        plan: entry.plan, prompt: entry.prompt, project, id, parent: entry.parent }),
      'print_profile.json': json({ printer: MACHINE, material: PRESETS[entry.preset], calibrated: false,
        state: 'manual_flashprint_required', instruction }),
      'validation.json': json(geometry.validation),
    };
    const packageFile = zip({ ...files, 'README.txt': instruction });
    const staging = join(modelRoot, id + '.pending');
    const path = join(modelRoot, id);
    await mkdir(staging);
    let published = false;
    try {
      for (const [name, content] of Object.entries({ ...files, 'print-package.zip': packageFile })) {
        await writeFile(join(staging, name), content);
      }
      await rename(staging, path);
      published = true;
      db.prepare('INSERT INTO revisions(id, project, parent, created, data) VALUES(?, ?, ?, ?, ?)')
        .run(id, project, details.parent, created, json(entry));
    } catch (error) {
      await rm(published ? path : staging, { recursive: true, force: true });
      throw error;
    }
    return entry;
  }
  async function file(id, name) {
    if (!Object.hasOwn(FILES, name) || !get(id)) return null;
    return readFile(join(modelRoot, id, name));
  }
  return { save, get, list, file, close: () => db.close() };
}
