import { expect, type APIResponse, type Page } from '@playwright/test';

/** Development users of infra/keycloak/tre-pi-realm.json; the password is the user name. */
export type Username = 'lab1' | 'gestor1' | 'servidor1' | 'servidor2' | 'ti1' | 'externo1';

/** Fills the Keycloak form, which must already be open. */
export async function fillKeycloak(page: Page, username: Username): Promise<void> {
  await page.locator('#username').fill(username);
  await page.locator('#password').fill(username);
  await page.locator('#kc-login').click();
}

export async function signIn(page: Page, username: Username, path = '/ideias'): Promise<void> {
  await page.goto(path);
  await fillKeycloak(page, username);
  await expect(page.getByRole('link', { name: 'Sair', exact: true })).toBeVisible();
}

/** Prepares data through the API as the person signed in on this page, with the CSRF header. */
export async function api(
  page: Page,
  method: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE',
  path: string,
  data?: unknown,
): Promise<APIResponse> {
  const cookies = await page.context().cookies();
  const token = cookies.find((cookie) => cookie.name === 'csrftoken')?.value ?? '';
  const response = await page.request.fetch(`/api/v1${path}`, {
    method,
    data,
    headers: { 'X-CSRFToken': token, Origin: new URL(page.url()).origin },
  });
  expect(response.ok(), `${method} ${path}: ${response.status()}`).toBe(true);
  return response;
}
