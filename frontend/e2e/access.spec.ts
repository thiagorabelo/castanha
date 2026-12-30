import { expect, test, type Page } from '@playwright/test';

import { expectNoA11yViolations } from './a11y';
import { api, fillKeycloak, signIn } from './support/session';

async function confirmLogout(page: Page): Promise<void> {
  await page.getByRole('button', { name: 'Confirmar' }).click();
}

test('an outside account is refused and can switch accounts @a11y', async ({ page }) => {
  await page.goto('/ideias');
  await fillKeycloak(page, 'externo1');

  await expect(page).toHaveURL('/acesso-recusado?motivo=dominio');
  await expect(page.getByRole('main')).toContainText('tentativa foi registrada');
  await expect(page.getByRole('main').getByRole('link', { name: /privacidade/i })).toBeVisible();
  await expectNoA11yViolations(page);
  expect((await page.request.get('/api/v1/me')).status()).toBe(401);

  await page.getByRole('link', { name: 'Entrar com outra conta' }).click();
  await page.locator('#reset-login').click(); // Keycloak proposes the previous account first
  await fillKeycloak(page, 'servidor1');
  await expect(page).toHaveURL('/ideias');
  const me = await (await api(page, 'GET', '/me')).json();
  expect(me).toMatchObject({ email: 'servidor1@tre-pi.example', is_lab: false });
  await expectNoA11yViolations(page);
});

test('leaving also closes the institutional account, after a confirmation @a11y', async ({
  page,
}) => {
  await signIn(page, 'servidor2', '/minhas-ideias');
  const leave = page.getByRole('link', { name: 'Sair', exact: true });
  await leave.click();
  await expect(page).toHaveURL('/sair');
  await expect(page.getByRole('main')).toContainText('outros sistemas');
  await expectNoA11yViolations(page);

  await page.getByRole('button', { name: 'Cancelar' }).click();
  await expect(page).toHaveURL('/minhas-ideias');
  expect((await page.request.get('/api/v1/me')).status()).toBe(200);

  await leave.click();
  await confirmLogout(page);
  await expect(page).toHaveURL('/?saiu=1'); // without any page of the Keycloak
  await expect(page.getByRole('main')).toContainText('Você saiu');
  await expectNoA11yViolations(page);
  expect((await page.request.get('/api/v1/me')).status()).toBe(401);

  await page
    .getByRole('main')
    .getByRole('link', { name: /^Entrar/ })
    .click();
  await fillKeycloak(page, 'servidor2'); // the password is asked again
  await expect(page).toHaveURL('/ideias');
});

test('the admin refuses IT without the Laboratório role', async ({ page }) => {
  await signIn(page, 'ti1');
  const response = await page.goto('/admin/');
  expect(response?.status()).toBe(403);
});

test('the admin leaves through the same confirmation', async ({ page }) => {
  await signIn(page, 'lab1');
  await page.goto('/admin/');
  await page.getByRole('button', { name: 'Sair' }).click();
  await expect(page).toHaveURL('/sair');
  await page.getByRole('button', { name: 'Cancelar' }).click();
  await expect(page).toHaveURL('/admin/');
  await expect(page.locator('#content')).toBeVisible();

  await page.getByRole('button', { name: 'Sair' }).click();
  await confirmLogout(page);
  await expect(page.getByRole('main')).toContainText('Você saiu');
  await page.goto('/admin/');
  await expect(page.locator('#password')).toBeVisible();
});

test('with the session expired, the Keycloak asks for its own confirmation', async ({ page }) => {
  await signIn(page, 'servidor2');
  await page.context().clearCookies({ name: 'sessionid' });
  await page.goto('/sair');
  await confirmLogout(page);
  await page.locator('#kc-logout').click();
  await expect(page).toHaveURL('/?saiu=1');
  await expect(page.getByRole('main')).toContainText('Você saiu');

  // Nothing left open anywhere: straight back.
  await page.goto('/sair');
  await confirmLogout(page);
  await expect(page).toHaveURL('/?saiu=1');
});

test('the login returns to the requested address', async ({ page }) => {
  await signIn(page, 'servidor1', '/minhas-ideias');
  await expect(page).toHaveURL('/minhas-ideias');
});
