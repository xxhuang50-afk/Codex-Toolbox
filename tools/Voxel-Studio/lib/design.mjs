export const MAX_BUILD = [146, 146, 148];
export const MACHINE = {
  name: 'Monoprice MP Voxel', volume_mm: [150, 150, 150], available_mm: MAX_BUILD,
  nozzle_mm: 0.4, filament_mm: 1.75, slicer: 'MP FlashPrint',
};
export const PRESETS = {
  standard: { name: 'PLA 标准', layer_height_mm: 0.2, perimeters: 3, infill_percent: 20 },
  fine: { name: 'PLA 精细', layer_height_mm: 0.12, perimeters: 3, infill_percent: 15 },
  strong: { name: 'PLA 结实', layer_height_mm: 0.2, perimeters: 4, infill_percent: 35 },
};

export class InputError extends Error {}
export function requireInput(condition, message) {
  if (!condition) throw new InputError(message);
}
export function record(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}
export function number(value, name, min, max) {
  requireInput(typeof value === 'number' && Number.isFinite(value) && value >= min && value <= max,
    `${name} 必须为 ${min}–${max} 之间的数字。`);
  return value;
}

const tuple = (length) => ({ type: 'array', minItems: length, maxItems: length, items: { $ref: '#/$defs/scalar' } });
const op = (name, fields) => ({
  type: 'object', additionalProperties: false, required: ['op', ...Object.keys(fields)],
  properties: { op: { const: name }, ...fields },
});
const shapeRef = { $ref: '#/$defs/shape' };
const scalarRef = { $ref: '#/$defs/scalar' };
const children = { type: 'array', minItems: 2, maxItems: 16, items: shapeRef };
export const operations = {
  box: { size: tuple(3) },
  cylinder: { height: scalarRef, diameter: scalarRef },
  cone: { height: scalarRef, bottom: scalarRef, top: scalarRef },
  sphere: { diameter: scalarRef },
  extrude: { points: { type: 'array', minItems: 3, maxItems: 48, items: tuple(2) }, height: scalarRef },
  translate: { by: tuple(3), child: shapeRef },
  rotate: { by: tuple(3), child: shapeRef },
  union: { children },
  subtract: { children },
  intersect: { children },
  hull: { children },
};
export const AI_SCHEMA = {
  type: 'object', additionalProperties: false, required: ['title', 'reason', 'parameters', 'shape'],
  properties: {
    title: { type: 'string', maxLength: 60 }, reason: { type: 'string', maxLength: 240 },
    parameters: {
      type: 'array', maxItems: 24, items: {
        type: 'object', additionalProperties: false, required: ['id', 'label', 'value'],
        properties: { id: { type: 'string', pattern: '^[a-z][a-z0-9_]{0,23}$' },
          label: { type: 'string', maxLength: 40 }, value: { type: 'number' } },
      },
    },
    shape: { anyOf: [{ type: 'null' }, shapeRef] },
  },
  $defs: {
    scalar: { anyOf: [{ type: 'number' }, { type: 'string', pattern: '^\\$[a-z][a-z0-9_]{0,23}$' }] },
    shape: { anyOf: Object.entries(operations).map(([name, fields]) => op(name, fields)) },
  },
};
function exact(value, keys, context) {
  requireInput(record(value) && Object.keys(value).length === keys.length &&
    keys.every(key => Object.hasOwn(value, key)), `${context} 的字段无效。`);
}

export function validateDesign(plan) {
  exact(plan, ['title', 'reason', 'parameters', 'shape'], 'CAD 方案');
  requireInput(typeof plan.reason === 'string' && plan.reason.length <= 240, 'CAD 说明无效。');
  requireInput(plan.shape !== null, plan.reason || '当前无法表达此设计，请补充尺寸和几何结构。');
  requireInput(typeof plan.title === 'string' && plan.title.trim() && plan.title.length <= 60, '模型名称无效。');
  requireInput(Array.isArray(plan.parameters) && plan.parameters.length <= 24, '参数数量无效。');
  const params = new Map();
  for (const param of plan.parameters) {
    exact(param, ['id', 'label', 'value'], '参数');
    requireInput(typeof param.id === 'string' && /^[a-z][a-z0-9_]{0,23}$/.test(param.id) && !params.has(param.id), '参数名无效或重复。');
    requireInput(typeof param.label === 'string' && param.label.trim() && param.label.length <= 40, '参数标签无效。');
    params.set(param.id, number(param.value, param.label, -360, 360));
  }
  const used = new Set();
  const scalar = (value, context, min, max) => {
    if (typeof value === 'string' && /^\$[a-z][a-z0-9_]{0,23}$/.test(value)) {
      used.add(value.slice(1));
      return number(params.get(value.slice(1)), context, min, max);
    }
    return number(value, context, min, max);
  };
  const vector = (items, length, context, min, max) => {
    requireInput(Array.isArray(items) && items.length === length, `${context} 需要 ${length} 个数字。`);
    return items.map(item => scalar(item, context, min, max));
  };
  let count = 0;
  function visit(node, depth = 0, cutter = false) {
    requireInput(++count <= 80 && depth <= 12, 'CAD 几何超出复杂度限制。');
    requireInput(record(node) && Object.hasOwn(operations, node.op), 'CAD 操作不在允许范围内。');
    exact(node, ['op', ...Object.keys(operations[node.op])], node.op);
    const min = cutter ? 0.2 : 2;
    switch (node.op) {
      case 'box':
        return { ...node, size: vector(node.size, 3, '长方体尺寸', min, 300) };
      case 'sphere':
        return { ...node, diameter: scalar(node.diameter, '球体直径', min, 300) };
      case 'cylinder':
        return { ...node, diameter: scalar(node.diameter, '圆柱直径', min, 300),
          height: scalar(node.height, '高度', min, 300) };
      case 'cone': {
        const bottom = scalar(node.bottom, '底部直径', 0, 300);
        const top = scalar(node.top, '顶部直径', 0, 300);
        requireInput(Math.max(bottom, top) >= min, '圆锥直径太小。');
        return { ...node, bottom, top, height: scalar(node.height, '高度', min, 300) };
      }
      case 'extrude':
        requireInput(Array.isArray(node.points) && node.points.length >= 3 && node.points.length <= 48, '拉伸轮廓需要 3–48 个点。');
        return { ...node, points: node.points.map(point => vector(point, 2, '轮廓坐标', -300, 300)),
          height: scalar(node.height, '拉伸高度', min, 300) };
      case 'translate':
      case 'rotate': {
        const limit = node.op === 'rotate' ? 360 : 300;
        return { ...node, by: vector(node.by, 3, '变换', -limit, limit), child: visit(node.child, depth + 1, cutter) };
      }
      default:
        requireInput(Array.isArray(node.children) && node.children.length >= 2 && node.children.length <= 16,
          '布尔运算需要 2–16 个子形状。');
        return { ...node, children: node.children.map((child, index) =>
          visit(child, depth + 1, cutter || (node.op === 'subtract' && index > 0))) };
    }
  }
  const resolved = visit(plan.shape);
  requireInput(used.size === params.size, '有参数未用于几何，请删除它或在几何中引用。');
  return resolved;
}

export function editValues(parameters, edits) {
  requireInput(record(edits) && Object.keys(edits).length <= parameters.length, '参数修改无效。');
  const keys = new Set(parameters.map(({ id }) => id));
  for (const key of Object.keys(edits)) requireInput(keys.has(key), '参数修改包含未知字段。');
  return parameters.map(param => ({
    ...param, value: Object.hasOwn(edits, param.id) ? number(edits[param.id], param.label, -360, 360) : param.value,
  }));
}
