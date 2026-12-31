import { requireInput } from './design.mjs';

// Only compare explicit overall dimensions in millimetres. Individual component
// dimensions are ambiguous in free-form descriptions.
export function reviewDimensions(prompt, actual, edited = false) {
  const text = prompt.normalize('NFKC');
  const candidates = [...text.matchAll(/(?:整体尺寸|总尺寸|外形尺寸|外廓|overall(?: dimensions)?)\s*[:：为]?\s*(\d+(?:\.\d+)?)\s*[x×*]\s*(\d+(?:\.\d+)?)\s*[x×*]\s*(\d+(?:\.\d+)?)\s*(?:毫米|mm)/gi)];
  const heights = [...text.matchAll(/(?:总高(?:度)?|整体高度|overall height)\s*[:：为]?\s*(\d+(?:\.\d+)?)\s*(?:毫米|mm)/gi)];
  const requested = candidates.length === 1 ? candidates[0].slice(1,4).map(Number) : [null,null,null];
  const warnings = [];
  if (heights.length === 1) {
    const height = Number(heights[0][1]);
    requireInput(edited || requested[2] === null || requested[2] === height, '总高与外形尺寸矛盾，请核对。');
    requested[2] = height;
  }
  for (const [axis,pattern] of [
    [0,/(?:总长(?:度)?|整体长度|overall length)\s*[:：为]?\s*(\d+(?:\.\d+)?)\s*(?:毫米|mm)/gi],
    [1,/(?:总宽(?:度)?|整体宽度|overall width)\s*[:：为]?\s*(\d+(?:\.\d+)?)\s*(?:毫米|mm)/gi]]) {
    for (const match of text.matchAll(pattern)) {
      const value=Number(match[1]);
      requireInput(edited || requested[axis]===null || requested[axis]===value,'单轴尺寸要求矛盾，请核对。');
      requested[axis]=value;
    }
  }
  const uncertain = candidates.length > 1 || heights.length > 1;
  const mismatch = requested.some((n,i)=> n !== null && Math.abs(n-actual[i]) > 0.05);
  if (!edited) {
    requireInput(!uncertain, '存在多组外形尺寸或总高，请先明确唯一目标。');
    requireInput(!mismatch, '网格外形尺寸与明确要求不符，实际为 ' + actual.join(' × ') + ' mm。请修正方案。');
  }
  if (edited && (uncertain || mismatch)) warnings.push('当前编辑已偏离原始外形要求，请对照新参数检查');
  if (requested.includes(null)) warnings.push('未能从要求提取完整外形尺寸，需逐轴核对');
  if (/叠|上方|上面|顶部|stack|on top/i.test(text)) warnings.push('叠放结构请人工核对连接位置和总高');
  warnings.push('网格检查不能确认孔位、装配公差和设计意图');
  return {requested_mm: requested, actual_mm:actual, edited, warnings};
}
