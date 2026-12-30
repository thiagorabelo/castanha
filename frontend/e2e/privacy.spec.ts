import { expect, test } from '@playwright/test';

import { expectNoA11yViolations } from './a11y';

test('the footer leads to the privacy page, without login @a11y', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('contentinfo').getByRole('link', { name: 'Privacidade' }).click();
  await expect(page).toHaveURL('/privacidade');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Privacidade');

  const main = page.getByRole('main');
  for (const text of [
    'login único do TRE-PI', // login service (FR-108)
    'nome, e-mail institucional', // data and purpose
    'O nome de quem vota e de quem comenta é visível a todos',
    'A nota que cada pessoa deu não é exibida',
    'Há uma só exceção: o Laboratório de Inovação', // who sees the author (spec 003, FR-311)
    'no admin',
    'apagados 90 dias', // e-mails
    'apagado 90 dias depois da tentativa', // refusals (FR-107)
    'enquanto o Castanha existir',
    'provedor externo ao TRE-PI', // AI
    'estilo do texto', // anonymity is not absolute
    'encarregado de dados', // FR-102
  ]) {
    await expect(main).toContainText(text);
  }
  await expectNoA11yViolations(page);
  expect((await page.request.get('/api/v1/me')).status()).toBe(401);
});

test('no other public page mentions the admin (FR-310)', async ({ page }) => {
  for (const url of [
    '/',
    '/sair',
    ...['dominio', 'cadastro', 'desativado', 'falha'].map(
      (reason) => `/acesso-recusado?motivo=${reason}`,
    ),
  ]) {
    await page.goto(url);
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await expect(page.locator('body')).not.toContainText(/\badmin\b|painel de emergência/i);
  }
});

test('the keyboard reaches the content through the skip link @a11y', async ({ page }) => {
  await page.goto('/privacidade');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await page.keyboard.press('Tab');
  const skip = page.getByRole('link', { name: 'Pular para o conteúdo' });
  await expect(skip).toBeFocused();
  await expect(skip).toBeInViewport();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('main')).toBeFocused();
  await expect(page).toHaveURL(/\/privacidade(#conteudo)?$/);
});
