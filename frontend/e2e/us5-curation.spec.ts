import { expect, test, type Browser, type Page } from '@playwright/test';

import { expectNoA11yViolations } from './a11y';
import { api, signIn, type Username } from './support/session';

// Quickstart, scenario 5 (US5). lab1 is the only member of the Laboratório in the development
// realm (LAB_INITIAL_MEMBERS); these tests never add anyone else to it.

const MAILPIT = process.env['E2E_MAILPIT_URL'] ?? 'http://localhost:8025';

/** Subjects of the messages Mailpit has for this address about this idea. */
async function subjectsTo(page: Page, address: string, title: string): Promise<string[]> {
  const query = encodeURIComponent(`to:${address} subject:"${title}"`);
  const response = await page.request.get(`${MAILPIT}/api/v1/search?query=${query}`);
  return (((await response.json()).messages ?? []) as { Subject: string }[]).map(
    (message) => message.Subject,
  );
}

async function expectMail(page: Page, address: string, title: string, prefix: string) {
  await expect
    .poll(
      async () =>
        (await subjectsTo(page, address, title)).some((subject) => subject.startsWith(prefix)),
      { timeout: 15_000 },
    )
    .toBe(true);
}

async function as(browser: Browser, username: Username, path: string): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await signIn(page, username, path);
  return page;
}

/** An idea of servidor1, already in review. */
async function publishedIdea(page: Page, title: string): Promise<string> {
  await signIn(page, 'servidor1');
  const created = await api(page, 'POST', '/ideas', {
    title,
    description: 'Texto da ideia que o Laboratório vai acompanhar.',
  });
  const id = (await created.json()).id as string;
  await api(page, 'POST', `/ideas/${id}/publish`);
  return id;
}

test('the Laboratório closes, reverts and moderates, with confirmation @a11y', async ({
  page,
  browser,
}) => {
  const title = `Ideia para curadoria ${Date.now()}`;
  const id = await publishedIdea(page, title);

  // servidor2 comments and servidor1 (the author) replies.
  const other = await as(browser, 'servidor2', `/ideias/${id}`);
  await other.getByLabel('Seu comentário').fill('Comentário fora do tema.');
  await other.getByRole('button', { name: 'Comentar' }).click();
  await expect(other.getByRole('main')).toContainText('Comentário fora do tema.');
  await page.goto(`/ideias/${id}`);
  await page.getByRole('button', { name: 'Responder a Servidor Dois' }).click();
  await page.getByLabel('Sua resposta a Servidor Dois').fill('Resposta que deve continuar.');
  await page.getByRole('button', { name: 'Enviar resposta' }).click();
  await expect(page.getByRole('main')).toContainText('Resposta que deve continuar.');

  // 1. The Laboratório sees the author.
  const lab = await as(browser, 'lab1', `/ideias/${id}`);
  const main = lab.getByRole('main');
  await expect(main).toContainText('Autor: Servidor Um');
  await expect(lab.getByRole('heading', { name: 'Curadoria', exact: true })).toBeVisible();
  await expectNoA11yViolations(lab);

  // 2. Close the review, after a confirmation that can be cancelled.
  await lab.getByRole('button', { name: 'Encerrar a avaliação' }).click();
  const closing = lab.getByRole('dialog', { name: 'Encerrar a avaliação?' });
  await expect(closing).toContainText('o autor passará a ser exibido a todos');
  await expectNoA11yViolations(lab);
  await closing.getByRole('button', { name: 'Cancelar' }).click();
  await expect(closing).toHaveCount(0);
  await expect(main).toContainText('Em avaliação');

  await lab.getByRole('button', { name: 'Encerrar a avaliação' }).click();
  await lab.getByRole('dialog').getByRole('button', { name: 'Confirmar' }).click();
  await expect(lab.getByRole('dialog')).toHaveCount(0);
  await expect(main).toContainText('Avaliação encerrada');
  await expect(lab.locator('[data-history]')).toContainText('Em avaliação → Avaliação encerrada');
  await expectMail(page, 'servidor1@tre-pi.example', title, 'Mudança de status');

  await other.reload();
  await expect(other.getByRole('main')).toContainText('Autor: Servidor Um');

  // 3. Revert: the justification is required; the vote reopens and the author stays visible.
  await lab.getByRole('button', { name: 'Desfazer a última mudança' }).click();
  const reverting = lab.getByRole('dialog', { name: 'Desfazer a última mudança?' });
  await reverting.getByRole('button', { name: 'Confirmar' }).click();
  await expect(reverting).toContainText('Informe a justificativa.');
  await expectNoA11yViolations(lab);
  await reverting.getByLabel('Justificativa (obrigatória)').fill('Encerrada por engano.');
  await reverting.getByRole('button', { name: 'Confirmar' }).click();
  await expect(reverting).toHaveCount(0);
  await expect(lab.locator('[data-history]')).toContainText('Encerrada por engano.');

  const reopened = await (await api(other, 'GET', `/ideas/${id}`)).json();
  expect(reopened.voting_open).toBe(true);
  expect(reopened.author.name).toBe('Servidor Um');

  // 4. Only the publication is left: nothing to revert.
  await expect(lab.getByRole('button', { name: 'Desfazer a última mudança' })).toHaveCount(0);

  // 5. Hide the comment: refused without a justification, then hidden; the reply stays.
  await lab.getByRole('button', { name: 'Ocultar comentário de Servidor Dois' }).click();
  const hiding = lab.getByRole('dialog', { name: 'Ocultar o comentário?' });
  await expect(hiding.getByLabel('Justificativa (obrigatória)')).toHaveAccessibleDescription(
    /não divulgue quem é o autor/i,
  );
  await hiding.getByRole('button', { name: 'Ocultar' }).click();
  await expect(hiding).toContainText('Informe a justificativa.');
  await hiding.getByLabel('Justificativa (obrigatória)').fill('Fora do tema da ideia.');
  await hiding.getByRole('button', { name: 'Ocultar' }).click();
  await expect(hiding).toHaveCount(0);
  await expect(lab.getByRole('button', { name: /Restaurar comentário/ })).toBeVisible();

  await other.reload();
  const discussion = other.getByRole('main');
  await expect(discussion).toContainText('Comentário ocultado pela moderação');
  await expect(discussion).not.toContainText('Comentário fora do tema.');
  await expect(discussion).toContainText('Resposta que deve continuar.');
  await expectMail(page, 'servidor2@tre-pi.example', title, 'Conteúdo ocultado');

  // 7. A hidden idea does not change status until it is restored.
  await lab.getByRole('button', { name: 'Ocultar a ideia' }).click();
  const hidingIdea = lab.getByRole('dialog', { name: 'Ocultar a ideia?' });
  await hidingIdea.getByLabel('Justificativa (obrigatória)').fill('Dados pessoais na descrição.');
  await hidingIdea.getByRole('button', { name: 'Ocultar' }).click();
  await expect(main).toContainText('Restaure a ideia antes de mudar o status');
  await expect(lab.getByRole('button', { name: 'Encerrar a avaliação' })).toHaveCount(0);
  const token = (await lab.context().cookies()).find((c) => c.name === 'csrftoken')?.value ?? '';
  const refused = await lab.request.post(`/api/v1/ideas/${id}/transitions`, {
    data: { to_status: 'REVIEW_CLOSED' },
    headers: { 'X-CSRFToken': token, Origin: new URL(lab.url()).origin },
  });
  expect(refused.status()).toBe(409);
  expect((await refused.json()).code).toBe('idea_hidden');
  expect((await other.request.get(`/api/v1/ideas/${id}`)).status()).toBe(404);

  // The Laboratório finds it again in the catalog, where nobody else sees the option (FR-050).
  await other.goto('/ideias');
  await expect(other.getByRole('searchbox', { name: 'Buscar' })).toBeVisible();
  await expect(other.getByLabel('Mostrar também as ocultadas')).toHaveCount(0);
  await lab.goto(`/ideias?q=${encodeURIComponent(title)}`);
  await expect(main).toContainText('Nenhuma ideia encontrada');
  await lab.getByLabel('Mostrar também as ocultadas').check();
  await expect(main).toContainText('Ocultada pela moderação');
  await expectNoA11yViolations(lab);
  await lab.getByRole('link', { name: title }).click();

  await lab.getByRole('button', { name: 'Restaurar a ideia' }).click();
  await lab.getByRole('dialog').getByRole('button', { name: 'Restaurar' }).click();
  await expect(lab.getByRole('button', { name: 'Encerrar a avaliação' })).toBeVisible();

  for (const opened of [lab, other]) {
    await opened.context().close();
  }
});

test('the Laboratório grants Management and cannot remove its last member @a11y', async ({
  page,
  browser,
}) => {
  // gestor1 must have signed in once to be found (research R2).
  const manager = await as(browser, 'gestor1', '/ideias');
  await manager.context().close();

  await signIn(page, 'lab1', '/perfis');
  const found = await (await api(page, 'GET', '/users?q=gestor1')).json();
  const gestor = found.items.find(
    (item: { email: string }) => item.email === 'gestor1@tre-pi.example',
  );
  if (gestor.is_management) {
    await api(page, 'DELETE', `/roles/management/${gestor.id}`);
    await page.reload();
  }
  const members = (await (await api(page, 'GET', '/roles/lab')).json()) as { is_active: boolean }[];
  expect(
    members.filter((member) => member.is_active),
    'lab1 must be alone',
  ).toHaveLength(1);

  const main = page.getByRole('main');
  await expect(main).toContainText('já entraram no catálogo ao menos uma vez');
  await expectNoA11yViolations(page);

  await page.getByLabel('Buscar servidor por nome ou login').fill('gestor1');
  await page.getByRole('button', { name: 'Buscar' }).click();
  const row = page.locator('[data-results] li', { hasText: 'gestor1@tre-pi.example' });
  await row.getByRole('button', { name: 'Conceder o perfil Gestão a Gestor Um' }).click();
  const granting = page.getByRole('dialog', { name: 'Conceder o perfil Gestão?' });
  await expectNoA11yViolations(page);
  await granting.getByRole('button', { name: 'Confirmar' }).click();
  await expect(granting).toHaveCount(0);
  const management = page.getByRole('region', { name: 'Gestão' });
  await expect(management).toContainText('gestor1@tre-pi.example');
  await expect(page.locator('[aria-live=polite]').last()).toContainText('Gestor Um');

  const lab = page.getByRole('region', { name: 'Laboratório de Inovação' });
  await lab.getByRole('button', { name: 'Remover Lab Um' }).click();
  const leaving = page.getByRole('dialog', { name: 'Remover do Laboratório de Inovação?' });
  await leaving.getByRole('button', { name: 'Confirmar' }).click();
  await expect(leaving).toContainText('pelo menos um membro ativo');
  await leaving.getByRole('button', { name: 'Cancelar' }).click();
  await expect(lab).toContainText('lab1@tre-pi.example');
});

test('curation works with the keyboard only', async ({ page, browser }) => {
  const id = await publishedIdea(page, `Ideia com teclado ${Date.now()}`);
  const lab = await as(browser, 'lab1', `/ideias/${id}`);

  const close = lab.getByRole('button', { name: 'Encerrar a avaliação' });
  await close.focus();
  await lab.keyboard.press('Enter');
  const dialog = lab.getByRole('dialog');
  await expect(dialog.getByRole('button', { name: 'Confirmar' })).toBeFocused();
  await lab.keyboard.press('Escape');
  await expect(dialog).toHaveCount(0);
  await expect(close).toBeFocused();

  await lab.keyboard.press('Enter');
  await expect(dialog.getByRole('button', { name: 'Confirmar' })).toBeFocused();
  await lab.keyboard.press('Tab');
  await expect(dialog.getByRole('button', { name: 'Cancelar' })).toBeFocused();
  await lab.keyboard.press('Tab');
  await expect(dialog.getByRole('button', { name: 'Confirmar' })).toBeFocused();
  await lab.keyboard.press('Enter');
  await expect(dialog).toHaveCount(0);
  await expect(lab.getByRole('main')).toContainText('Avaliação encerrada');
  await lab.context().close();
});
