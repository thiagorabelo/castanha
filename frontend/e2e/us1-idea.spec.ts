import { expect, test, type Locator, type Page } from '@playwright/test';

import { expectNoA11yViolations } from './a11y';
import { api, signIn } from './support/session';

// A small valid PDF is enough here; the cleaning itself is covered by the backend tests.
function pdf(): Buffer {
  const parts = [
    '%PDF-1.4\n',
    '1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n',
    '2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n',
    '3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 99 99]>>endobj\n',
    '4 0 obj<</Author(Servidor Um)>>endobj\n',
    'trailer<</Root 1 0 R/Info 4 0 R/Size 5>>\n%%EOF',
  ];
  return Buffer.from(parts.join(''));
}

/** Reaches the element by Tab alone, as someone without a mouse does. */
async function tabTo(page: Page, target: Locator): Promise<void> {
  await expect(target).toBeVisible();
  for (let step = 0; step < 60; step++) {
    if (await target.evaluate((element) => element === document.activeElement)) {
      return;
    }
    await page.keyboard.press('Tab');
  }
  throw new Error('not reachable with the keyboard');
}

test('from the draft to the publication, with the keyboard only @a11y', async ({
  page,
  browser,
}) => {
  const title = `Painel de filas ${Date.now()}`;
  const main = page.getByRole('main');

  await signIn(page, 'servidor1');
  await expectNoA11yViolations(page);
  await tabTo(page, main.getByRole('link', { name: 'Cadastrar ideia' }));
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL('/ideias/nova');
  await expect(main).toContainText(/não inclua seu nome/i);
  await expect(main).toContainText('provedor externo');
  await expectNoA11yViolations(page);

  await tabTo(page, page.getByLabel('Título'));
  await page.keyboard.type(title);
  await page.keyboard.press('Tab');
  await page.keyboard.type('Mostra a espera no atendimento.');
  // The system file window is outside the page; the field itself must be reachable.
  const files = page.locator('input[type=file]');
  await tabTo(page, files);
  await files.setInputFiles({
    name: 'teste.png',
    mimeType: 'image/png',
    buffer: Buffer.from('<html><script>alert(1)</script></html>'),
  });
  await expect(page.getByRole('checkbox', { name: /Pedir avaliação da IA/ })).toBeChecked();
  await tabTo(page, page.getByRole('button', { name: 'Salvar rascunho' }));
  await page.keyboard.press('Enter');

  // A disguised file is refused, and the draft stays.
  await expect(page.getByRole('alert')).toContainText('O rascunho foi salvo');
  await expect(page.getByRole('alert')).toContainText('PDF, imagem (JPEG, PNG ou WebP)');
  await expectNoA11yViolations(page);
  await tabTo(page, page.getByRole('button', { name: 'Retirar teste.png' }));
  await page.keyboard.press('Enter');
  await files.setInputFiles({
    name: 'proposta_servidor1.pdf',
    mimeType: 'application/pdf',
    buffer: pdf(),
  });
  await tabTo(page, page.getByRole('button', { name: 'Salvar rascunho' }));
  await page.keyboard.press('Enter');

  await expect(page).toHaveURL(/\/ideias\/[0-9a-f-]{36}$/);
  const id = page.url().split('/').pop()!;
  await expect(main).toContainText('Rascunho');
  await expect(main).toContainText('proposta_servidor1.pdf');
  // With the AI on or off, the request is registered and nothing is blocked (SC-003).
  await expect(main).toContainText(/Avaliação pedida|apenas uma orientação/);
  await expectNoA11yViolations(page);

  await tabTo(page, page.getByRole('button', { name: 'Publicar' }));
  await page.keyboard.press('Enter');
  const dialog = page.getByRole('dialog', { name: 'Publicar a ideia?' });
  await tabTo(page, dialog.getByRole('button', { name: 'Publicar' }));
  await page.keyboard.press('Enter');
  await expect(dialog).toHaveCount(0);
  await expect(main).toContainText('Em avaliação');
  await expect(page.getByRole('link', { name: 'Editar' })).toHaveCount(0);

  await page.getByRole('link', { name: 'Minhas ideias' }).click();
  await expect(main.getByRole('link', { name: title })).toBeVisible();
  await expectNoA11yViolations(page);

  // Someone else finds it in the simple list, without the author nor the evaluation.
  const context = await browser.newContext();
  const other = await context.newPage();
  await signIn(other, 'servidor2');
  await other.getByRole('link', { name: title }).click();
  await expect(other.getByRole('main')).toContainText('Mostra a espera no atendimento.');
  const body = await (await api(other, 'GET', `/ideas/${id}`)).json();
  expect(body.author).toBeNull();
  expect(body.attachments[0].name).toMatch(/^anexo-[0-9a-f]{8}\.pdf$/);
  await expect(other.getByRole('main')).not.toContainText('Avaliação da IA');
  const download = other.waitForEvent('download');
  await other.getByRole('link', { name: /^Baixar anexo-/ }).click();
  expect((await download).suggestedFilename()).toBe(body.attachments[0].name);
  await expectNoA11yViolations(other);
  await context.close();
});

test('a draft is edited and deleted', async ({ page }) => {
  await signIn(page, 'servidor2');
  const title = `Rascunho ${Date.now()}`;
  const idea = await (
    await api(page, 'POST', '/ideas', { title, description: 'Primeira versão.' })
  ).json();

  await page.goto(`/ideias/${idea.id}`);
  await expect(page.getByRole('main')).toContainText('ainda não foi avaliada');
  await page.getByRole('link', { name: 'Editar' }).click();
  await page.getByLabel('Descrição').fill('Segunda versão.');
  await page.getByRole('checkbox').uncheck();
  await page.getByRole('button', { name: 'Salvar rascunho' }).click();
  await expect(page).toHaveURL(`/ideias/${idea.id}`);
  await expect(page.getByRole('main')).toContainText('Segunda versão.');
  await expect(page.getByRole('main')).toContainText('ainda não foi avaliada');

  await page.getByRole('button', { name: 'Excluir rascunho' }).click();
  await page
    .getByRole('dialog', { name: 'Excluir o rascunho?' })
    .getByRole('button', { name: 'Excluir' })
    .click();
  await expect(page).toHaveURL('/minhas-ideias');
  await expect(page.getByRole('link', { name: title })).toHaveCount(0);
});
