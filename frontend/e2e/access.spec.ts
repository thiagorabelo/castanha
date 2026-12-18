import { expect, test } from '@playwright/test';

import { expectNoA11yViolations } from './a11y';
import { api, fillKeycloak, signIn } from './support/session';

test('an outside account is refused and can switch accounts @a11y', async ({ page }) => {
  await page.goto('/');
  await fillKeycloak(page, 'externo1');

  await expect(page).toHaveURL('/acesso-recusado?motivo=dominio');
  await expect(page.getByRole('main')).toContainText('tentativa foi registrada');
  await expect(page.getByRole('main').getByRole('link', { name: /privacidade/i })).toBeVisible();
  await expectNoA11yViolations(page);
  expect((await page.request.get('/api/v1/me')).status()).toBe(401);

  await page.getByRole('link', { name: 'Entrar com outra conta' }).click();
  await page.locator('#reset-login').click(); // Keycloak proposes the previous account first
  await fillKeycloak(page, 'servidor1');
  await expect(page).toHaveURL('/');
  const me = await (await api(page, 'GET', '/me')).json();
  expect(me).toMatchObject({ email: 'servidor1@tre-pi.example', is_lab: false });
  await expectNoA11yViolations(page);
});

test('leaving closes only the catalog @a11y', async ({ page }) => {
  await signIn(page, 'servidor2');
  await page.getByRole('button', { name: 'Sair' }).click();
  await expect(page).toHaveURL('/saida');
  await expect(page.getByRole('main')).toContainText('continua aberta neste navegador');
  await expectNoA11yViolations(page);
  expect((await page.request.get('/api/v1/me')).status()).toBe(401);

  await page
    .getByRole('main')
    .getByRole('link', { name: /^Entrar/ })
    .click();
  await expect(page).toHaveURL('/'); // without asking for the password
  await expect(page.getByRole('button', { name: 'Sair' })).toBeVisible();
});

test('the login returns to the requested address', async ({ page }) => {
  await signIn(page, 'servidor1', '/minhas-ideias');
  await expect(page).toHaveURL('/minhas-ideias');
});
