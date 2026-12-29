import { expect, test, type Browser, type Page } from '@playwright/test';

import { expectNoA11yViolations } from './a11y';
import { api, signIn, type Username } from './support/session';

// Quickstart, scenario 6 (US6). lab1 grants Management to gestor1 through the API, as the
// roles screen does (US5), and takes it away again to check the revocation.

const MAILPIT = process.env['E2E_MAILPIT_URL'] ?? 'http://localhost:8025';

async function expectMail(page: Page, address: string, title: string, prefix: string) {
  const query = encodeURIComponent(`to:${address} subject:"${title}"`);
  await expect
    .poll(
      async () => {
        const response = await page.request.get(`${MAILPIT}/api/v1/search?query=${query}`);
        const messages = ((await response.json()).messages ?? []) as { Subject: string }[];
        return messages.some((message) => message.Subject.startsWith(prefix));
      },
      { timeout: 15_000 },
    )
    .toBe(true);
}

async function as(browser: Browser, username: Username, path: string): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await signIn(page, username, path);
  return page;
}

async function gestorId(lab: Page): Promise<{ id: string; is_management: boolean }> {
  const found = await (await api(lab, 'GET', '/users?q=gestor1')).json();
  return found.items.find((item: { email: string }) => item.email === 'gestor1@tre-pi.example');
}

/** Makes sure gestor1 has (or has not) the Management role. */
async function setManagement(lab: Page, wanted: boolean): Promise<void> {
  const gestor = await gestorId(lab);
  if (gestor.is_management && !wanted) {
    await api(lab, 'DELETE', `/roles/management/${gestor.id}`);
  }
  if (!gestor.is_management && wanted) {
    await api(lab, 'POST', '/roles/management', { user_id: gestor.id });
  }
}

/** An idea in review, by the given person. */
async function publishedIdea(page: Page, title: string): Promise<string> {
  const created = await api(page, 'POST', '/ideas', {
    title,
    description: 'Ideia que a Gestão acompanha pelo painel.',
  });
  const id = (await created.json()).id as string;
  await api(page, 'POST', `/ideas/${id}/publish`);
  return id;
}

test('Management reads the dashboard and prioritizes, anonymously @a11y', async ({
  page,
  browser,
}) => {
  // gestor1 must have signed in once to be found (research R2).
  const manager = await as(browser, 'gestor1', '/ideias');
  const lab = await as(browser, 'lab1', '/ideias');
  await setManagement(lab, true);

  await signIn(page, 'servidor1');
  const title = `Ideia para o painel ${Date.now()}`;
  const id = await publishedIdea(page, title);
  // Two 5-star votes put it near the top: ties go to more votes, then to the newest.
  const voter = await as(browser, 'servidor2', '/ideias');
  await api(voter, 'PUT', `/ideas/${id}/vote`, { stars: 5 });
  await api(manager, 'PUT', `/ideas/${id}/vote`, { stars: 5 });

  // 1. Ranking, counts, participation and the AI notice.
  await manager.goto('/painel');
  await expect(manager.getByRole('heading', { name: 'Painel da Gestão', level: 1 })).toBeVisible();
  await expect(manager.getByRole('heading', { name: 'Participação no período' })).toBeVisible();
  await expect(manager.getByLabel('De', { exact: true })).toHaveValue(
    `${new Date().getFullYear()}-01-01`,
  );
  await expect(manager.getByRole('heading', { name: 'Ideias por status' })).toBeVisible();
  const ranking = manager.getByRole('region', { name: 'Ranking das ideias' });
  await expect(ranking).toContainText('Avaliação gerada automaticamente por IA');
  const row = ranking.getByRole('listitem').filter({ hasText: title });
  await expect(row).toContainText('5,0');
  await expect(row).toContainText('Sem avaliação da IA');

  // 2. The author is not shown to Management while the idea is in review.
  await expect(row).toContainText('não revelado');
  await expect(row).not.toContainText('Servidor Um');
  await expectNoA11yViolations(manager);

  // 3. Prioritize from the dashboard, after a confirmation.
  await row.getByRole('button', { name: `Priorizar ${title}` }).click();
  const dialog = manager.getByRole('dialog', { name: 'Priorizar a ideia?' });
  await expect(dialog).toContainText('A votação será encerrada');
  await expectNoA11yViolations(manager);
  await dialog.getByRole('button', { name: 'Priorizar' }).click();
  await expect(dialog).toHaveCount(0);
  await expect(row).toContainText('Priorizada');
  await expect(row).toContainText('Servidor Um');
  await expect(row.getByRole('button', { name: /Priorizar/ })).toHaveCount(0);
  await expectMail(page, 'servidor1@tre-pi.example', title, 'Mudança de status');
  await expectMail(page, 'lab1@tre-pi.example', title, `A ideia "${title}" foi priorizada`);

  // The Laboratório sees in the history that Management did it.
  await lab.goto(`/ideias/${id}`);
  await expect(lab.locator('[data-history]')).toContainText('por Gestor Um (Gestão)');

  // 4. servidor2 has no access to the dashboard.
  await voter.goto('/painel');
  await expect(voter.getByRole('heading', { name: 'Página restrita' })).toBeVisible();
  const refused = await voter.request.get('/api/v1/dashboard/ranking');
  expect(refused.status()).toBe(403);

  // 5. Revoked with the dashboard open: the next action is refused.
  await manager.goto('/painel');
  await expect(ranking).toBeVisible();
  await setManagement(lab, false);
  await manager.getByRole('button', { name: 'Ver período' }).click();
  await expect(manager.getByRole('main')).toContainText(
    'O painel é só para a Gestão e o Laboratório.',
  );

  // 6. Granted again, gestor1 prioritizes an idea of their own from its page.
  await setManagement(lab, true);
  const ownTitle = `Ideia do gestor ${Date.now()}`;
  const own = await publishedIdea(manager, ownTitle);
  await manager.goto(`/ideias/${own}`);
  await manager.getByRole('button', { name: 'Priorizar' }).click();
  await manager
    .getByRole('dialog', { name: 'Priorizar a ideia?' })
    .getByRole('button', { name: 'Priorizar' })
    .click();
  await expect(manager.getByRole('main')).toContainText('Priorizada');
  await lab.goto(`/ideias/${own}`);
  await expect(lab.locator('[data-history]')).toContainText('(Gestão, autor da ideia)');
});
