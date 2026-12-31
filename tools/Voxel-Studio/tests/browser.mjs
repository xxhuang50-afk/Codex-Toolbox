import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const playwright = process.env.VOXEL_PLAYWRIGHT || '.runtime/playwright/package/index.mjs';
const chrome = process.env.VOXEL_CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const base = process.env.VOXEL_TEST_URL || 'http://127.0.0.1:8765';
const { chromium } = await import(pathToFileURL(resolve(playwright)));
const browser = await chromium.launch({
  executablePath: chrome, headless: true, args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader'],
});
const evidence = resolve(process.env.VOXEL_EVIDENCE_DIR || '.runtime/evidence');
await mkdir(evidence, { recursive: true });
const page = await browser.newPage({ viewport: { width: 1320, height: 950 }, acceptDownloads: true });
const errors = [];
page.on('pageerror', error => errors.push(error.message));
try {
  await page.goto(base);
  await page.getByRole('button', { name: '四孔固定板' }).click();
  await page.getByRole('button', { name: '生成模型', exact: true }).click();
  await page.getByText('80 × 50 × 5 mm', { exact: true }).waitFor();
  const canvas = page.locator('#viewer canvas');
  await canvas.waitFor();
  await page.waitForFunction(() => document.getElementById('viewer-message').hidden);
  const bounds = await canvas.boundingBox();
  const initial = await canvas.screenshot();
  await page.mouse.move(bounds.x + bounds.width / 2, bounds.y + bounds.height / 2);
  await page.mouse.down();
  await page.mouse.move(bounds.x + bounds.width / 2 + 110, bounds.y + bounds.height / 2 + 34, { steps: 8 });
  await page.mouse.up();
  const rotated = await canvas.screenshot();
  assert.notDeepEqual(initial, rotated, 'orbit should change the canvas');
  await page.mouse.wheel(0, -260);
  await page.waitForTimeout(200);
  assert.notDeepEqual(rotated, await canvas.screenshot(), 'zoom should change the canvas');
  await page.getByRole('button', { name: '重置视角' }).click();
  const download = page.waitForEvent('download');
  await page.getByRole('link', { name: '任务包 ZIP' }).click();
  assert.equal((await download).suggestedFilename(), 'print-package.zip');
  await page.getByLabel('长度', { exact: true }).fill('92');
  await page.getByRole('button', { name: '保存为新版本' }).click();
  await page.getByText('92 × 50 × 5 mm', { exact: true }).waitFor();
  await page.getByRole('button', { name: /版本 1 · 80 × 50 × 5/ }).click();
  await page.getByText('80 × 50 × 5 mm', { exact: true }).waitFor();
  if (await page.getByRole('button', { name: '离线试切片' }).isVisible()) {
    const preview = page.getByRole('button', { name: '离线试切片' });
    // Verify cancel is respected, then approve only this isolated offline fixture.
    page.once('dialog', dialog => dialog.dismiss());
    await preview.click();
    await page.getByText('已取消试切片。', {exact:true}).waitFor();
    assert.equal(await page.locator('#slice-preview').isVisible(),false);
    page.once('dialog', async dialog => {
      if(dialog.type()!=='confirm'||!dialog.message().includes('80 × 50 × 5 mm')||
         !dialog.message().includes('仅生成离线试切片')){
        await dialog.dismiss();
        throw Error('Unrecognized local preview confirmation');
      }
      await dialog.accept();
    });
    await preview.click();
    await page.locator('#slice-preview').waitFor();
    const layerOptions = await page.locator('#layer option').count();
    assert.ok(layerOptions >= 2);
  }
  await page.screenshot({ path: resolve(evidence, 'workstation-desktop.png'), fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await page.getByText('92 × 50 × 5 mm', { exact: true }).waitFor();
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  await page.waitForFunction(() => document.getElementById('viewer-message').hidden);
  await page.screenshot({ path: resolve(evidence, 'workstation-mobile.png'), fullPage: true });
  await page.getByRole('button', { name: '读取状态' }).click();
  await page.getByText('未配置打印机 IP', { exact: true }).waitFor();
  assert.deepEqual(errors, []);
  console.log('Chrome: actual STL rotate/zoom, download, parameter revision, history reload, slice preview, mobile layout and unconfigured device.');
} finally { await browser.close(); }
