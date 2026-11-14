import { test, expect } from '@playwright/test';

const entry = '/v3/index.html';
test('v3 filters and turn links expose original inputs and signed reference values', async ({
  page,
}) => {
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto(entry + '#V3-INT-001?turn=t2');
  await expect(page.locator('#count')).toHaveText('300 / 300题');
  await expect(page.getByRole('button', { name: 't2', exact: true })).toHaveAttribute(
    'aria-pressed',
    'true',
  );
  await expect(page.locator('.scene-canvas canvas')).toBeVisible();
  await expect(page.locator('.v3-reference')).toContainText('-0.');
  await page.getByText('前轮公开资料', { exact: false }).click();
  await page.getByRole('button', { name: 't1 / nodes.csv', exact: true }).click();
  await expect(page.locator('.preview pre')).toContainText('node,x_m,y_m,z_m');
  await page.reload();
  await expect(page.getByRole('button', { name: 't2', exact: true })).toHaveAttribute(
    'aria-pressed',
    'true',
  );
  await page.locator('#family').selectOption('MM');
  await page.locator('#level').selectOption('L4');
  await page.locator('#engine').selectOption('OpenSees');
  await page.locator('#analysis').selectOption('project');
  await page.locator('#inputMode').selectOption('engineering-grid-raster');
  await expect(page.locator('#count')).toHaveText('30 / 300题');
  await page.locator('#search').fill('V3-MM-100');
  await expect(page.locator('#cases .case')).toHaveCount(1);
  await page.locator('#cases .case').click();
  await expect(page.locator('.preview img')).toBeVisible();
  await expect(page.locator('.v3-reference')).toContainText('全部设计组合');
  expect(errors).toEqual([]);
});

test('v3 scenario, modal, transient and rigid design views reuse the model and keep optional checks private', async ({
  page,
}) => {
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  for (const [id, kind] of [
    ['V3-INT-031', 'modal'],
    ['V3-INT-035', 'transient'],
    ['V3-STD-037', 'scenario'],
  ]) {
    await page.goto(entry + '#' + id);
    await expect(page.locator('.scene-canvas canvas')).toBeVisible();
    if (kind === 'scenario') {
      const select = page.getByRole('combobox', { name: '场景', exact: true });
      await expect(select).toBeVisible();
      const count = await select.locator('option').count();
      if (count > 1) await select.selectOption({ index: count - 1 });
    } else {
      await page.getByText('分析参数、振型/质量与参考核验说明', { exact: true }).click();
      await expect(page.locator('.v3-reference')).toContainText(
        kind === 'modal' ? 'modalTruth' : 'timeStep',
      );
    }
  }
  await page.goto(entry + '#V3-INT-086');
  await expect(page.getByRole('combobox', { name: '方案', exact: true })).toBeVisible();
  await expect(
    page.getByRole('combobox', { name: '方案', exact: true }).locator('option'),
  ).toHaveCount(27);
  await page.getByRole('combobox', { name: '方案', exact: true }).selectOption('A-A-A');
  await page.getByRole('combobox', { name: '模型', exact: true }).selectOption('2');
  await expect(page.locator('.v3-reference h4')).toContainText(['刚接组合 · A-A-A']);
  await expect(page.locator('.scene-canvas canvas')).toBeVisible();
  await expect(page.getByText('标准答案正例核查（外部可选叠加）', { exact: true })).toHaveCount(0);
  await page.getByRole('button', { name: '维护者模式', exact: true }).click();
  await expect(page.getByText('标准答案正例核查（外部可选叠加）', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: '维护者模式', exact: true }).click();
  await expect(page.getByText('标准答案正例核查（外部可选叠加）', { exact: true })).toHaveCount(0);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  );
  expect(errors).toEqual([]);
});
