import { expect, test, type Locator, type Page } from '@playwright/test';

import { expectNoA11yViolations } from './a11y';
import { api, signIn } from './support/session';

/** Reaches the element by Tab alone, as someone without a mouse does. */
async function tabTo(page: Page, target: Locator): Promise<void> {
  await expect(target).toBeAttached();
  for (let step = 0; step < 80; step++) {
    if (await target.evaluate((element) => element === document.activeElement)) {
      return;
    }
    await page.keyboard.press('Tab');
  }
  throw new Error('not reachable with the keyboard');
}

async function publish(page: Page, title: string, description: string): Promise<string> {
  const created = await api(page, 'POST', '/ideas', { title, description });
  const id = (await created.json()).id as string;
  await api(page, 'POST', `/ideas/${id}/publish`);
  return id;
}

test('searching, ordering and filtering the catalog with the keyboard only @a11y', async ({
  page,
}) => {
  const tag = `zq${Date.now()}`; // words that no other test has used
  await signIn(page, 'servidor1');
  await publish(page, `Inovação no atendimento ${tag}`, 'Melhora a espera.');
  await publish(page, `INOVAÇÕES digitais ${tag}`, 'Outras ideias.');
  await publish(page, `Gestão de filas ${tag}`, 'Organiza a fila.');

  await page.goto('/ideias');
  const main = page.getByRole('main');
  await expectNoA11yViolations(page);

  const search = page.getByRole('searchbox', { name: 'Buscar' });
  await tabTo(page, search);

  // Without accents, singular and plural alike.
  await page.keyboard.type(`inovacao ${tag}`);
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/q=inovacao/);
  await expect(main.getByRole('listitem')).toHaveCount(2);
  await expect(main).toContainText('Inovação no atendimento');
  await expect(main).toContainText('INOVAÇÕES digitais');
  await expect(main).toContainText('Sem avaliações');
  await expectNoA11yViolations(page);

  // A prefix, and every word must be there.
  await search.fill(`INOVA ${tag}`);
  await page.keyboard.press('Enter');
  await expect(main.getByRole('listitem')).toHaveCount(2);
  await search.fill(`filas ${tag}`);
  await page.keyboard.press('Enter');
  await expect(main.getByRole('listitem')).toHaveCount(1);

  // The author's name finds nothing, and the screen says so.
  await search.fill('Servidor Um');
  await page.keyboard.press('Enter');
  await expect(main).toContainText('Nenhuma ideia encontrada');
  await expect(page.getByRole('status')).toContainText('Nenhuma ideia encontrada');
  await expectNoA11yViolations(page);

  // Order and filter, chosen with the keyboard, are kept in the URL and survive a reload.
  await search.fill(tag);
  await page.keyboard.press('Enter');
  await expect(main.getByRole('listitem')).toHaveCount(3);
  const order = page.getByRole('combobox', { name: 'Ordenar por' });
  await tabTo(page, order);
  await page.keyboard.press('ArrowDown');
  await expect(page).toHaveURL(/sort=rating/);
  const status = page.getByRole('combobox', { name: 'Status' });
  await tabTo(page, status);
  await status.selectOption('PRIORITIZED');
  await expect(page).toHaveURL(/status=PRIORITIZED/);
  await expect(main).toContainText('Nenhuma ideia encontrada');

  await page.reload();
  await expect(search).toHaveValue(tag);
  await expect(order).toHaveValue('rating');
  await expect(status).toHaveValue('PRIORITIZED');
});

test('the author of an idea under evaluation is not found by name @a11y', async ({
  page,
  browser,
}) => {
  const title = `Ideia anônima ${Date.now()}`;
  await signIn(page, 'servidor1');
  await publish(page, title, 'Texto qualquer da ideia.');

  const context = await browser.newContext();
  const other = await context.newPage();
  await signIn(other, 'servidor2', '/ideias?q=Servidor+Um');
  await expect(other.getByRole('main')).toContainText('Nenhuma ideia encontrada');
  await other.goto(`/ideias?q=${encodeURIComponent(title)}`);
  await expect(other.getByRole('main')).toContainText(title);
  await expect(other.getByRole('main')).not.toContainText('Autor');
  await expectNoA11yViolations(other);
  await context.close();
});
