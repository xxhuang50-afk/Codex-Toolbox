import { AI_SCHEMA, operations, requireInput, validateDesign } from './design.mjs';

export const AI_PROVIDERS = {
  ollama: { model: process.env.VOXEL_OLLAMA_MODEL || 'qwen2.5:7b',
    url: process.env.VOXEL_OLLAMA_URL || 'http://127.0.0.1:11434/api/generate' },
  local: { model: 'local', url: 'http://127.0.0.1:18767/v1/chat/completions' },
  cloud: { model: process.env.VOXEL_CLOUD_MODEL, url: process.env.VOXEL_CLOUD_URL,
    key: process.env.VOXEL_CLOUD_KEY },
};
const example = {
  title: '圆柱底座和方形柱', reason: '', parameters: [{ id: 'diameter', label: '底座直径', value: 40 }],
  shape: { op: 'union', children: [
    { op: 'cylinder', diameter: '$diameter', height: 6 },
    { op: 'translate', by: [-6, -6, 5], child: { op: 'box', size: [12, 12, 19] } },
  ] },
};
const instructions = [
  'You are a mechanical CAD planner. Return a single JSON object. Units mm. Preserve requested dimensions and features.',
  'Use ONLY the following op/fields: ' + Object.entries(operations).map(([name, fields]) =>
    name + '(' + Object.keys(fields).join(', ') + ')').join(', ') + '.',
  'box starts at [0,0,0]; cylinder, cone and sphere centered in XY. Extrude a simple polygon along +Z. Rotate [x,y,z] in degrees.',
  'For subtract: first child is body, remaining children are cuts. Give intersecting primitives enough overlap. Wall thickness target 2mm.',
  'Use "$id" to bind editable values. Use short English ids and Chinese labels. Never use a parameter without a shape reference.',
  'No expressions, scripts, external files, or guessed replacements. For impossible/unsupported requests return shape:null, reason in Chinese, parameters:[], title:"".',
  'Here is one valid example (not the user design): ' + JSON.stringify(example),
].join('\n');

export function providerAvailable(provider) {
  return !!(provider?.url && provider.model && (provider !== AI_PROVIDERS.cloud || provider.key));
}
export async function interpretAI(prompt, mode, previous) {
  const provider = AI_PROVIDERS[mode];
  requireInput(providerAvailable(provider), '请先在本机配置 AI 提供方。');
  const url = new URL(provider.url);
  requireInput(mode === 'cloud' ? url.protocol === 'https:' :
    url.protocol === 'http:' && ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname),
  'AI 服务地址与所选提供方不匹配。');
  const user = previous ? 'Existing CAD plan: ' + JSON.stringify(previous) + '\nRequested edit: ' + prompt : prompt;
  const ollama = mode === 'ollama';
  const payload = ollama ? {
    model: provider.model, system: instructions, prompt: user, stream: false,
    format: AI_SCHEMA, options: { temperature: 0, num_predict: 2400 },
  } : {
    model: provider.model, messages: [{ role: 'system', content: instructions }, { role: 'user', content: user }],
    temperature: 0, max_tokens: 2400, stream: false,
    response_format: { type: 'json_schema', json_schema: { name: 'cad_plan', schema: AI_SCHEMA } },
  };
  const headers = { 'Content-Type': 'application/json' };
  if (provider.key) headers.Authorization = 'Bearer ' + provider.key;
  let result;
  try {
    const response = await fetch(url, {
      method: 'POST', headers, body: JSON.stringify(payload), redirect: 'error', signal: AbortSignal.timeout(120_000),
    });
    if (!response.ok) throw new Error('HTTP ' + response.status);
    const reader = response.body.getReader();
    const chunks = [];
    let size = 0;
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      size += value.length;
      if (size > 128_000) {
        await reader.cancel();
        throw new Error('oversized response');
      }
      chunks.push(Buffer.from(value));
    }
    const data = JSON.parse(Buffer.concat(chunks).toString('utf8'));
    result = JSON.parse(ollama ? data.response : data.choices[0].message.content);
  } catch (error) {
    console.error('AI provider:', mode, error.name, error.message.startsWith('HTTP ') ? error.message : '');
    requireInput(false, 'AI 服务不可用、响应超时或未返回有效 CAD JSON。请检查模型或修改描述。');
  }
  validateDesign(result);
  return result;
}
