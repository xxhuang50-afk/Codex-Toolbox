import initialize from '../vendor/manifold/manifold.js';
import { zipSync, strToU8 } from '../vendor/fflate.mjs';
import { MAX_BUILD, requireInput, validateDesign } from './design.mjs';

const wasm = await initialize();
wasm.setup();
const { Manifold, CrossSection } = wasm;
const FACETS = 64;
const MAX_TRIANGLES = 60_000;
const subtract = (a, b) => a.map((v, i) => v - b[i]);
const cross = ([x, y, z], [a, b, c]) => [y*c-z*b, z*a-x*c, x*b-y*a];
const dot = (a, b) => a.reduce((sum, v, i) => sum + v*b[i], 0);
const round = n => Math.round(n * 1000) / 1000;

function polygon(points) {
  const orientation = (a, b, c) => (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]);
  const on = (a, b, c) => c.every((value, axis) =>
    value >= Math.min(a[axis], b[axis]) && value <= Math.max(a[axis], b[axis]));
  function crosses(a, b, c, d) {
    const [p, q, r, s] = [orientation(a,b,c), orientation(a,b,d), orientation(c,d,a), orientation(c,d,b)];
    return p*q < 0 && r*s < 0 || p === 0 && on(a,b,c) || q === 0 && on(a,b,d) ||
      r === 0 && on(c,d,a) || s === 0 && on(c,d,b);
  }
  const size = points.length;
  requireInput(new Set(points.map(point => point.join(','))).size === size, '轮廓包含重复的点。');
  for (let i = 0; i < size; i++) {
    for (let j = i + 2; j < size; j++) {
      if (i === 0 && j === size - 1) continue;
      requireInput(!crosses(points[i], points[(i+1)%size], points[j], points[(j+1)%size]), '拉伸轮廓自相交。');
    }
  }
}

function solid(shape) {
  const allocations = [];
  const track = value => { allocations.push(value); return value; };
  function compile(node) {
    const { op, height, diameter } = node;
    let result;
    switch (op) {
      case 'box': result = Manifold.cube(node.size); break;
      case 'sphere': result = Manifold.sphere(diameter / 2, FACETS); break;
      case 'cylinder': result = Manifold.cylinder(height, diameter / 2, diameter / 2, FACETS); break;
      case 'cone': result = Manifold.cylinder(height, node.bottom / 2, node.top / 2, FACETS); break;
      case 'extrude': {
        polygon(node.points);
        const section = track(new CrossSection([node.points], 'EvenOdd'));
        result = section.extrude(height);
        break;
      }
      case 'translate': result = compile(node.child).translate(node.by); break;
      case 'rotate': result = compile(node.child).rotate(node.by); break;
      case 'union': result = Manifold.union(node.children.map(compile)); break;
      case 'subtract': result = Manifold.difference(node.children.map(compile)); break;
      case 'intersect': result = Manifold.intersection(node.children.map(compile)); break;
      case 'hull': result = Manifold.hull(node.children.map(compile)); break;
    }
    track(result);
    requireInput(result.status() === 'NoError' && result.numTri() <= MAX_TRIANGLES, '布尔几何无效或网格过于复杂。');
    return result;
  }
  try {
    const shape3d = compile(shape);
    requireInput(!shape3d.isEmpty(), '模型为空。请调整几何或参数。');
    const { min, max } = shape3d.boundingBox();
    const dimensions = subtract(max, min);
    requireInput(dimensions.every((value, axis) => value <= MAX_BUILD[axis] + 0.0001),
      '模型超过 MP Voxel 的可用空间 146 × 146 × 148 mm。');
    const offset = min.map(value => -value);
    const placed = track(shape3d.translate(offset));
    const mesh = placed.getMesh();
    const vertices = [];
    for (let i = 0; i < mesh.vertProperties.length; i += mesh.numProp) {
      vertices.push(Array.from(mesh.vertProperties.slice(i, i+3)));
    }
    return { vertices, indices: Array.from(mesh.triVerts), offset, dimensions };
  } finally {
    for (const object of allocations.reverse()) object.delete();
  }
}

export function inspectSTL(buffer) {
  requireInput(buffer.length >= 84, 'STL 文件为空或损坏。');
  const triangles = buffer.readUInt32LE(80);
  requireInput(triangles > 0 && triangles <= MAX_TRIANGLES && buffer.length === 84 + triangles * 50, 'STL 三角形数据不完整。');
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  const edges = new Map();
  const links = new Map();
  const vertexMap = new Map();
  const bedVertices = new Set();
  const vertex = point => {
    const key = point.map(v => Math.round(v * 100000)).join(',');
    if (!vertexMap.has(key)) vertexMap.set(key, vertexMap.size);
    return vertexMap.get(key);
  };
  let volume = 0, bed = 0, overhang = 0;
  for (let i = 0; i < triangles; i++) {
    const start = 96 + 50 * i;
    const points = Array.from({ length: 3 }, (_, p) =>
      Array.from({ length: 3 }, (_, a) => buffer.readFloatLE(start + 12*p + 4*a)));
    requireInput(points.flat().every(Number.isFinite), '网格包含非有限坐标。');
    for (const point of points) point.forEach((value, axis) => {
      min[axis] = Math.min(min[axis], value);
      max[axis] = Math.max(max[axis], value);
    });
    const [a, b, c] = points;
    const normal = cross(subtract(b,a), subtract(c,a));
    const twiceArea = Math.hypot(...normal);
    const ids = points.map(vertex);
    requireInput(twiceArea > 1e-9 && new Set(ids).size === 3, '网格包含退化三角形。');
    for (let j = 0; j < 3; j++) {
      const from = ids[j], to = ids[(j+1)%3], next = ids[(j+2)%3];
      const key = from < to ? from + ':' + to : to + ':' + from;
      const entry = edges.get(key) || [0, 0];
      entry[0]++; entry[1] += from < to ? 1 : -1;
      edges.set(key, entry);
      const link = links.get(from) || new Map();
      link.set(to, next);
      links.set(from, link);
    }
    volume += dot(a, cross(b,c)) / 6;
    if (points.every(point => Math.abs(point[2]) < 0.001) && normal[2] < 0) {
      bed += twiceArea / 2;
      for (const id of ids) bedVertices.add(id);
    }
    else if (normal[2] / twiceArea < -Math.SQRT1_2) overhang += twiceArea / 2;
  }
  requireInput([...edges.values()].every(([count, direction]) => count === 2 && direction === 0), '网格不封闭或三角面方向不一致。');
  for (const link of links.values()) {
    const first = link.keys().next().value;
    let next = first, count = 0;
    do { next = link.get(next); count++; } while (next !== first && next !== undefined && count <= link.size);
    requireInput(next === first && count === link.size, '网格含有只在一点接触的壳体。');
  }
  requireInput(volume > 1, '网格净体积过小或方向无效。');
  const seen = new Set();
  let shells = 0, shellsWithoutBed = 0;
  for (const id of links.keys()) {
    if (seen.has(id)) continue;
    const pending = [id];
    seen.add(id);
    let touchesBed = false;
    while (pending.length) {
      const current = pending.pop();
      if (bedVertices.has(current)) touchesBed = true;
      for (const neighbor of links.get(current).keys()) {
        if (seen.has(neighbor)) continue;
        seen.add(neighbor);
        pending.push(neighbor);
      }
    }
    shells++;
    if (!touchesBed) shellsWithoutBed++;
  }
  const dimensions = subtract(max, min);
  requireInput(dimensions.every((value, axis) => value >= 2 - 0.001 && value <= MAX_BUILD[axis] + 0.001),
    '模型尺寸须至少 2 mm，且必须在 MP Voxel 的可用空间内。');
  return { dimensions_mm: dimensions.map(round), triangles, watertight: true, volume_mm3: round(volume),
    bed_contact_mm2: round(bed), steep_overhang_mm2: round(overhang), shells, shells_without_bed: shellsWithoutBed };
}

function stl({ vertices, indices }) {
  const buffer = Buffer.alloc(84 + indices.length / 3 * 50);
  buffer.write('Voxel Studio | binary STL | mm');
  buffer.writeUInt32LE(indices.length / 3, 80);
  for (let i = 0; i < indices.length; i += 3) {
    const points = indices.slice(i, i+3).map(index => vertices[index]);
    const [a,b,c] = points;
    const normal = cross(subtract(b,a), subtract(c,a));
    const size = Math.hypot(...normal);
    [...normal.map(value => value / size), ...points.flat()].forEach((value, j) =>
      buffer.writeFloatLE(value, 84 + (i/3)*50 + 4*j));
  }
  return buffer;
}

function threeMF({ vertices, indices }) {
  const points = vertices.map(([x,y,z]) => '<vertex x="'+x+'" y="'+y+'" z="'+z+'"/>').join('');
  const faces = [];
  for (let i = 0; i < indices.length; i += 3) {
    faces.push('<triangle v1="'+indices[i]+'" v2="'+indices[i+1]+'" v3="'+indices[i+2]+'"/>');
  }
  return zip({
    '[Content_Types].xml': '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
    '_rels/.rels': '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
    '3D/3dmodel.model': '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" unit="millimeter" xml:lang="zh-CN"><resources><object id="1" type="model"><mesh><vertices>'+points+'</vertices><triangles>'+faces.join('')+'</triangles></mesh></object></resources><build><item objectid="1"/></build></model>',
  });
}

function scad(plan, offset) {
  const value = item => typeof item === 'string' ? 'p_' + item.slice(1) : String(item);
  const vec = array => '[' + array.map(item => Array.isArray(item) ? vec(item) : value(item)).join(', ') + ']';
  function emit(node, depth) {
    const indent = '  '.repeat(depth);
    switch (node.op) {
      case 'box': return indent + 'cube(' + vec(node.size) + ');';
      case 'sphere': return indent + 'sphere(d=' + value(node.diameter) + ');';
      case 'cylinder': return indent + 'cylinder(h=' + value(node.height) + ', d=' + value(node.diameter) + ');';
      case 'cone': return indent + 'cylinder(h=' + value(node.height) + ', d1=' + value(node.bottom) + ', d2=' + value(node.top) + ');';
      case 'extrude': return indent + 'linear_extrude(height=' + value(node.height) + ') polygon(' + vec(node.points) + ');';
      case 'translate':
      case 'rotate': return indent + node.op + '(' + vec(node.by) + ')\n' + emit(node.child, depth + 1);
      default: {
        const op = { subtract: 'difference', intersect: 'intersection' }[node.op] || node.op;
        return indent + op + '() {\n' + node.children.map(child => emit(child, depth+1)).join('\n') + '\n' + indent + '}';
      }
    }
  }
  const vars = plan.parameters.map(p => 'p_' + p.id + ' = ' + p.value + ';');
  return ['// Voxel Studio | mm', '$fn = ' + FACETS + ';', ...vars, 'translate(' + vec(offset) + ')', emit(plan.shape, 1), ''].join('\n');
}

export function zip(files) {
  return zipSync(Object.fromEntries(Object.entries(files).map(([name, value]) =>
    [name, typeof value === 'string' ? strToU8(value) : value])), { level: 5 });
}

// Inspect the actual triangulation at three depths. Only applies to the plate
// template whose four vertical holes have known axes.
export function inspectPlate({vertices,indices}, {length,width,height,hole,inset}) {
  const axes=[inset,length-inset].flatMap(x=>[inset,width-inset].map(y=>[x,y]));
  return inspectHoles({vertices,indices},axes,height,hole,'固定板');
}

function inspectHoles({vertices,indices},axes,height,hole,label) {
  const levels=[0.1,0.5,0.9].map(k=>height*k);
  const report=axes.map(center=>({center_mm:center,nominal_mm:hole,measured_mm:[]}));
  for (const z of levels) {
    const sections=axes.map(()=>[]);
    for(let i=0;i<indices.length;i+=3) {
      const tri=indices.slice(i,i+3).map(id=>vertices[id]);
      for(let j=0;j<3;j++) {
        const a=tri[j],b=tri[(j+1)%3];
        if ((a[2]<z)===(b[2]<z)) continue;
        const t=(z-a[2])/(b[2]-a[2]);
        const x=a[0]+t*(b[0]-a[0]), y=a[1]+t*(b[1]-a[1]);
        axes.forEach(([cx,cy],k)=>{
          if (Math.hypot(x-cx,y-cy)<=hole/2+0.1) sections[k].push([x-cx,y-cy]);
        });
      }
    }
    sections.forEach((points,k)=>{
      const angles=new Set(points.map(([x,y])=>Math.round(Math.atan2(y,x)*16/Math.PI)));
      const tolerance=Math.max(0.01,hole*0.001);
      requireInput(angles.size>=32 && points.every(([x,y])=>Math.abs(Math.hypot(x,y)-hole/2)<tolerance),
        label+'第 '+(k+1)+' 孔截面与孔位或孔径要求不符。');
      const diameter=2*Math.max(...points.map(([x,y])=>Math.hypot(x,y)));
      report[k].measured_mm.push(round(diameter));
    });
  }
  return {depths_mm:levels.map(round),holes:report};
}

export function generateGeometry({ plan, expected, template, plate, tray }) {
  const resolved = validateDesign(plan);
  const geometry = solid(resolved);
  const mesh = stl(geometry);
  const validation = inspectSTL(mesh);
  if (expected) requireInput(geometry.dimensions.every((size, axis) => Math.abs(size - expected[axis]) < 0.02),
    '导出模型尺寸与模板参数不一致。');
  validation.wall_check = template ? '模板壁厚与孔边距参数已校验' : '自由几何局部壁厚需在切片预览中确认';
  validation.warnings = [];
  if (tray) {
    const {length:l,width:w,height:h,wall:t}=tray;
    const cavity=[l-2*t,w-2*t,h-t];
    // A cylinder is exported as a regular FACETS-gon, not a perfect circle.
    let removed=0;
    if (tray.hole !== undefined) {
      const d=tray.hole;
      const xz={vertices:geometry.vertices.map(([x,y,z])=>[x,z,y]), indices:geometry.indices};
      validation.front_check=inspectHoles(xz,[[l/2,(h+t)/2]],t,d,'前壁');
      removed=FACETS*d*d/8*Math.sin(2*Math.PI/FACETS)*t;
      validation.wall_check+='，前壁孔位和孔径已核对三个截面';
    }
    const volume=l*w*h-cavity.reduce((a,b)=>a*b,1)-removed;
    requireInput(cavity.every(n=>n>0) && Math.abs(volume-validation.volume_mm3)<Math.max(.05,volume*.00002),
      '收纳盒网格体积与壁厚、底厚不一致。');
    for (const x of [t,l-t]) for (const y of [t,w-t]) for (const z of [t,h]) {
      requireInput(geometry.vertices.some(([a,b,c])=>Math.hypot(a-x,b-y,c-z)<.02),
        '收纳盒内腔角点与参数不一致。');
    }
    validation.tray_check={cavity_mm:cavity.map(round),wall_mm:t,floor_mm:t,verified_corners:8};
    validation.wall_check+='，收纳盒内腔八角与净体积已核对';
  }
  if (plate) {
    validation.plate_check=inspectPlate(geometry,plate);
    validation.wall_check+='，四孔上中下三截面的孔位及孔径已核对';
  }
  if (validation.shells>1 && !validation.shells_without_bed)
    validation.warnings.push('存在多个独立壳体，请核实是否需要合并以及装配间隙');
  if (validation.bed_contact_mm2 < 4) validation.warnings.push('底面接触较小，切片前请检查方向和附着。');
  if (validation.shells > 1 && validation.shells_without_bed) {
    validation.warnings.push('模型有多个独立壳体，部分壳体没有平面接触热床。');
  }
  if (validation.steep_overhang_mm2 > 1) validation.warnings.push('检测到向下的陡峭表面，请检查支撑或桥接。');
  return { mesh, scad: scad(plan, geometry.offset), threeMF: threeMF(geometry), validation };
}
