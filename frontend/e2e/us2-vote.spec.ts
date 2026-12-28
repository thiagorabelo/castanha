import { expect, test, type Locator, type Page } from '@playwright/test';

import { expectNoA11yViolations } from './a11y';
import { api, signIn } from './support/session';

/** Reaches the element by Tab alone, as someone without a mouse does. */
async function tabTo(page: Page, target: Locator): Promise<void> {
  await expect(target).toBeAttached();
  for (let step = 0; step < 60; step++) {
    if (await target.evaluate((element) => element === document.activeElement)) {
      return;
    }
    await page.keyboard.press('Tab');
  }
  throw new Error('not reachable with the keyboard');
}

test('voting with the keyboard only, in 1 s, with names but no stars @a11y', async ({
  page,
  browser,
}) => {
  await signIn(page, 'servidor1');
  const created = await api(page, 'POST', '/ideas', {
    title: `Ideia para avaliar ${Date.now()}`,
    description: 'Texto da ideia a ser avaliada pela comunidade.',
  });
  const id = (await created.json()).id as string;
  await api(page, 'POST', `/ideas/${id}/publish`);

  // The author sees the area but cannot vote, and is told why.
  await page.goto(`/ideias/${id}`);
  await expect(page.getByRole('main')).toContainText('Você é o autor desta ideia');
  await expect(page.getByRole('radio')).toHaveCount(0);

  const context = await browser.newContext();
  const other = await context.newPage();
  const main = other.getByRole('main');
  await signIn(other, 'servidor2', `/ideias/${id}`);
  await expect(main).toContainText('Sem avaliações');
  await expect(main).toContainText('nome de quem avalia é visível a todos');
  await expectNoA11yViolations(other);

  // Tab to the group, arrows to the third star: one gesture, no confirmation.
  const group = other.getByRole('radiogroup', { name: 'Sua nota' });
  await expect(group.getByRole('radio')).toHaveCount(5);
  await tabTo(other, group.getByRole('radio').first());
  const started = Date.now();
  await other.keyboard.press('ArrowRight');
  await other.keyboard.press('ArrowRight');
  await expect(main).toContainText('Sua nota: 3 de 5', { timeout: 1000 });
  await expect(main).toContainText('3,0 de 5');
  await expect(main).toContainText(/1 voto(?!s)/);
  expect(Date.now() - started).toBeLessThan(1500);
  await expect(group.getByRole('radio', { name: '3 estrelas' })).toBeChecked();
  await expect(main).toContainText('Servidor Dois');
  await expectNoA11yViolations(other);

  // Changing the vote does not count twice, and the stars never reach other people.
  await other.keyboard.press('ArrowRight');
  await expect(main).toContainText('Sua nota: 4 de 5');
  await expect(main).toContainText('4,0 de 5');
  await expect(main).toContainText(/1 voto(?!s)/);
  const voters = await (await api(other, 'GET', `/ideas/${id}/voters`)).json();
  expect(voters.items).toEqual([expect.objectContaining({ name: 'Servidor Dois' })]);
  expect(JSON.stringify(voters)).not.toContain('stars');

  // The Laboratório sees the names and the average, not the stars, and cannot vote.
  const labContext = await browser.newContext();
  const lab = await labContext.newPage();
  await signIn(lab, 'lab1', `/ideias/${id}`);
  await expect(lab.getByRole('main')).toContainText('Servidor Dois');
  await expect(lab.getByRole('main')).toContainText('4,0 de 5');
  await expect(lab.getByRole('main')).toContainText(/1 voto(?!s)/);
  await expect(lab.getByRole('main')).toContainText('Quem integra o Laboratório');
  await expect(lab.getByRole('radio')).toHaveCount(0);
  const detail = await (await api(lab, 'GET', `/ideas/${id}`)).json();
  expect(detail.my_vote).toBeNull();

  await labContext.close();
  await context.close();
});
