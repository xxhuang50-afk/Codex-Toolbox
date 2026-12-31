import { MAX_BUILD, number, requireInput } from './design.mjs';

const box = (x, y, z) => ({ op: 'box', size: [x, y, z] });
const cylinder = (diameter, height) => ({ op: 'cylinder', diameter, height });
const move = (x, y, z, child) => ({ op: 'translate', by: [x, y, z], child });
const rotate = (x, y, z, child) => ({ op: 'rotate', by: [x, y, z], child });
const group = (op, ...children) => ({ op, children });
const labels = {
  length: '长度', width: '宽度', height: '高度', wall: '壁厚', hole: '孔径',
  inset: '孔中心距外缘', outer: '外径', inner: '内径', gap: '开口宽度',
};
const holes = (l, w, h, d, m) => {
  requireInput(m - d / 2 >= 2 && Math.min(l, w) - 2 * m - d >= 2, '孔与边缘或孔与孔之间至少要保留 2 mm。');
  return [m, l - m].flatMap(x => [m, w - m].map(y => move(x, y, -1, cylinder(d, h + 2))));
};
const tray = ({ length: l, width: w, height: h, wall: t }) => {
  requireInput(Math.min(l, w) >= 2 * t + 2 && h >= t + 2, '壁厚与底厚使内部空间不足。');
  return group('subtract', box(l, w, h), move(t, t, t, box(l - 2 * t, w - 2 * t, h - t + 1)));
};

export const TEMPLATES = {
  plate: { name: '四孔固定板', pattern: '固定板|底板|平板|plate', values: { length: 80, width: 50, height: 5, hole: 5, inset: 8 },
    shape: ({ length: l, width: w, height: h, hole: d, inset: m }) => group('subtract', box(l, w, h), ...holes(l, w, h, d, m)) },
  bracket: { name: 'L 型角码', pattern: '支架|角码|角铁|bracket', values: { length: 80, width: 50, height: 40, wall: 5, hole: 5, inset: 8 },
    shape: ({ length: l, width: w, height: h, wall: t, hole: d, inset: m }) => {
      requireInput(h - t >= 2 * m && l / 4 - d / 2 >= 2 && h - (h + t) / 2 - d / 2 >= 2, '角码立面孔的边距不足。');
      return group('subtract', group('union', box(l, w, t), move(0, w - t, 0, box(l, t, h))),
        ...holes(l, w - t, t, d, m),
        ...[l / 4, 3 * l / 4].map(x => move(x, w + 1, (h + t) / 2, rotate(90, 0, 0, cylinder(d, t + 2)))));
    } },
  tray: { name: '开口收纳盒', pattern: '收纳盒|托盘|开口盒|盒子|tray|box', values: { length: 100, width: 70, height: 30, wall: 3 }, shape: tray },
  spacer: { name: '圆形轴套', pattern: '套筒|轴套|垫圈|间隔套|间隔柱|spacer|bushing|washer', values: { outer: 30, inner: 10, height: 12 },
    shape: ({ outer, inner, height }) => {
      requireInput(outer - inner >= 4, '轴套径向壁厚至少 2 mm。');
      return group('subtract', cylinder(outer, height), move(0, 0, -1, cylinder(inner, height + 2)));
    } },
  clip: { name: 'U 形卡扣', pattern: '卡扣|弹簧夹|clip', values: { length: 24, width: 20, height: 15, wall: 3, gap: 12 },
    shape: ({ length: l, width: w, height: h, wall: t, gap }) => {
      requireInput(l - gap >= 4 && h - t >= 2, '卡扣侧壁至少 2 mm，内部深度至少 2 mm。');
      return group('subtract', box(l, w, h), move((l - gap) / 2, -1, t, box(gap, w + 2, h - t + 1)));
    } },
  cable: { name: '圆孔线夹', pattern: '线夹|电缆夹|cable\s*clamp', values: { length: 24, width: 12, height: 20, hole: 8, gap: 5 },
    shape: ({ length: l, width: w, height: h, hole: d, gap }) => {
      requireInput(Math.min(l, h) - d >= 4 && gap < d, '圆孔周围至少要有 2 mm 壁厚，入口应小于孔径。');
      return group('subtract', box(l, w, h), move(l / 2, w + 1, h / 2, rotate(90, 0, 0, cylinder(d, w + 2))),
        move((l - gap) / 2, -1, h / 2, box(gap, w + 2, h / 2 + 1)));
    } },
  stand: { name: '斜面支座', pattern: '斜面支座|支座|斜楔|wedge', values: { length: 50, width: 30, height: 20 },
    shape: ({ length: l, width: w, height: h }) => move(0, w, 0, rotate(90, 0, 0,
      { op: 'extrude', points: [[0, 0], [l, 0], [0, h]], height: w })) },
  enclosure: { name: '电子外壳 / 单孔收纳盒', pattern: '电子外壳|电路外壳|enclosure', values: { length: 90, width: 58, height: 30, wall: 3, hole: 8 },
    shape: values => {
      const { length: l, height: h, wall: t, hole: d } = values;
      requireInput(Math.min(l / 2 - t, (h - t) / 2) - d / 2 >= 2, '出线孔边距至少 2 mm。');
      return group('subtract', tray(values), move(l / 2, t + 1, (h + t) / 2, rotate(90, 0, 0, cylinder(d, t + 2))));
    } },
};
export function buildTemplate(kind, edits = {}) {
  requireInput(Object.hasOwn(TEMPLATES, kind), '模板不受支持。');
  const template = TEMPLATES[kind];
  for (const id of Object.keys(edits)) requireInput(Object.hasOwn(template.values, id), '模板参数无效。');
  const values = Object.fromEntries(Object.entries({ ...template.values, ...edits })
    .map(([id, value]) => [id, number(value, labels[id], ['hole', 'inner'].includes(id) ? 0.5 : 2, 150)]));
  const dimensions = [values.length ?? values.outer, values.width ?? values.outer, values.height];
  requireInput(dimensions.every((value, i) => value <= MAX_BUILD[i]), '模型超过 MP Voxel 的可用空间 146 × 146 × 148 mm。');
  const parameters = Object.entries(values).map(([id, value]) => ({
    id, value, label: kind === 'plate' && id === 'height' ? '板厚' : labels[id],
  }));
  return { plan: { title: template.name, reason: '', parameters: [], shape: template.shape(values) }, parameters, dimensions };
}

export const EXAMPLES = {
  plate: '做一个 80x50x5 毫米的四孔固定板，孔径5毫米',
  tray: '做一个 100x70x30 的收纳盒，壁厚3毫米',
  bracket: '做一个 L 型角码，长80mm，宽50mm，高40mm，壁厚5mm，孔径5mm',
  spacer: '做一个轴套，外径30mm，内径10mm，高12mm',
  clip: '做一个卡扣，尺寸24x20x15mm，壁厚3mm，开口12mm',
  cable: '做一个线夹，尺寸24x12x20mm，孔径8mm，开口5mm',
  stand: '做一个斜面支座，尺寸50x30x20mm',
  enclosure: '做一个电子外壳，尺寸90x58x30mm，壁厚3mm，孔径8mm',
};
const unsupported = '离线模板无法完整表达这个要求。请选择 AI 建模，或补充模板和尺寸。';
export function interpretTemplate(input, selected = 'auto') {
  // A tray with a single front hole already has the enclosure geometry.
  const source = input.normalize('NFKC').replace(/(?:带(?:单个|一个)?(?:开孔|圆孔)|(?:单孔|开孔))(?:的)?(?:收纳盒|托盘)/g, '电子外壳');
  requireInput(!/超过.*(?:空间|体积|机器|打印)|(?:厘米|英寸|英尺|\bcm\b|\binch(?:es)?\b)/i.test(source),
    '请提供毫米尺寸，并保持在 MP Voxel 可用空间 146 × 146 × 148 mm 内。');
  const matched = Object.entries(TEMPLATES).filter(([, item]) => new RegExp(item.pattern, 'i').test(source));
  requireInput(matched.length <= 1, unsupported);
  const kind = selected === 'auto' ? matched[0]?.[0] : selected;
  requireInput(Object.hasOwn(TEMPLATES, kind) && (!matched.length || matched[0][0] === kind), unsupported);
  let remaining = source;
  const values = {};
  const val = '([+-]?\\d+(?:\\.\\d+)?)\\s*(?:mm|毫米)?';
  const dimensions = new RegExp(val + '\\s*[x×*]\\s*' + val + '(?:\\s*[x×*]\\s*' + val + ')?', 'i');
  remaining = remaining.replace(dimensions, (_, l, w, h) => {
    requireInput(kind !== 'spacer', '轴套请用外径、内径和高度描述。');
    Object.assign(values, { length: Number(l), width: Number(w) });
    if (h !== undefined) values.height = Number(h);
    return '';
  });
  const aliases = {
    length: '长度|长|length', width: '宽度|宽|width', height: '高度|高|height',
    wall: '壁厚|底厚|板厚|厚度|厚|wall', hole: '孔的直径|孔直径|孔径|hole diameter',
    inset: '孔中心距外缘|孔边距', outer: '外直径|外径|outer diameter',
    inner: '内直径|内径|inner diameter', gap: '开口宽度|开口|gap',
  };
  if (kind === 'plate') { aliases.height += '|' + aliases.wall; delete aliases.wall; }
  for (const [id, pattern] of Object.entries(aliases)) {
    const re = new RegExp('(?:' + pattern + ')\\s*(?:为|是|:|=)?\\s*' + val, 'gi');
    remaining = remaining.replace(re, (_, value) => {
      const n = Number(value);
      requireInput(values[id] === undefined || values[id] === n, '同一参数出现了不同的尺寸。');
      values[id] = n;
      return '';
    });
  }
  remaining = remaining.replace(new RegExp(TEMPLATES[kind].pattern, 'gi'), '')
    .replace(/帮我|请|设计|制作|做|生成|创建|一个|个|小型|小|尺寸|毫米|mm|的|带有|有|L\s*型|L\s*形|圆形|四孔|4孔|开口|简单|圆柱形|形状/gi, '')
    .replace(/[\s,，。:：;；、.!！?？-]/g, '');
  requireInput(!remaining && (matched.length || Object.keys(values).length > 0), unsupported);
  return { kind, ...buildTemplate(kind, values) };
}
