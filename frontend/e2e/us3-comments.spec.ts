import { expect, test, type Page } from '@playwright/test';

import { expectNoA11yViolations } from './a11y';
import { api, signIn } from './support/session';

const MAILPIT = process.env['E2E_MAILPIT_URL'] ?? 'http://localhost:8025';

interface Mail {
  Subject: string;
  To: { Address: string }[];
}

/** The messages Mailpit has for this address whose subject has the text. */
async function mailsTo(page: Page, address: string, subject: string): Promise<Mail[]> {
  const query = encodeURIComponent(`to:${address} subject:"${subject}"`);
  const response = await page.request.get(`${MAILPIT}/api/v1/search?query=${query}`);
  return ((await response.json()).messages ?? []) as Mail[];
}

async function mailText(page: Page, address: string, subject: string): Promise<string> {
  const query = encodeURIComponent(`to:${address} subject:"${subject}"`);
  const found = await page.request.get(`${MAILPIT}/api/v1/search?query=${query}`);
  const [{ ID }] = (await found.json()).messages as { ID: string }[];
  const message = await (await page.request.get(`${MAILPIT}/api/v1/message/${ID}`)).json();
  return `${message.Subject}\n${message.From.Address}\n${message.Text}`;
}

test('discussing an idea: names, replies, e-mails and no sign of authorship @a11y', async ({
  page,
  browser,
}) => {
  const title = `Ideia para discutir ${Date.now()}`;
  await signIn(page, 'servidor1');
  const created = await api(page, 'POST', '/ideas', {
    title,
    description: 'Texto da ideia que será discutida pela comunidade.',
  });
  const id = (await created.json()).id as string;
  await api(page, 'POST', `/ideas/${id}/publish`);

  // servidor2 comments. The author is told, and the e-mail does not name the author.
  const otherContext = await browser.newContext();
  const other = await otherContext.newPage();
  const otherMain = other.getByRole('main');
  await signIn(other, 'servidor2', `/ideias/${id}`);
  await expect(otherMain).toContainText('Ainda não há comentários');
  await expectNoA11yViolations(other);

  await other.getByLabel('Seu comentário').fill('Isto ajudaria muito o atendimento.');
  await other.getByRole('button', { name: 'Comentar' }).click();
  const posted = otherMain.locator('li[data-comment]').first();
  await expect(posted).toContainText('Servidor Dois');
  await expect(posted).toContainText('Isto ajudaria muito o atendimento.');
  await expect(other.locator('[aria-live=polite]')).toHaveText('Comentário publicado.');
  await expectNoA11yViolations(other);

  await expect
    .poll(async () => (await mailsTo(page, 'servidor1@tre-pi.example', title)).length, {
      timeout: 15_000,
    })
    .toBeGreaterThan(0);
  const toAuthor = await mailText(page, 'servidor1@tre-pi.example', title);
  expect(toAuthor).toContain('Servidor Dois');
  expect(toAuthor).not.toContain('Servidor Um');

  // The author replies: no badge, and servidor2 gets the e-mail of the reply.
  await page.goto(`/ideias/${id}`);
  const main = page.getByRole('main');
  await expect(main).toContainText('Isto ajudaria muito o atendimento.');
  await page.getByRole('button', { name: 'Responder a Servidor Dois' }).click();
  await page.getByLabel('Sua resposta a Servidor Dois').fill('Obrigado, vamos considerar.');
  await page.getByRole('button', { name: 'Enviar resposta' }).click();
  const reply = main.locator('li[data-comment] li[data-comment]').first();
  await expect(reply).toContainText('Servidor Um');
  await expect(reply).toContainText('Obrigado, vamos considerar.');
  expect((await reply.innerText()).toLowerCase()).not.toMatch(/autor/);
  await expectNoA11yViolations(page);

  await expect
    .poll(async () => (await mailsTo(page, 'servidor2@tre-pi.example', title)).length, {
      timeout: 15_000,
    })
    .toBeGreaterThan(0);

  // To everyone else, the author's comment looks like any other and the idea shows no author.
  await other.reload();
  await expect(otherMain.locator('li[data-comment]')).toHaveCount(2);
  await expect(otherMain).not.toContainText('Autor:');
  const detail = await (await api(other, 'GET', `/ideas/${id}`)).json();
  expect(detail.author).toBeNull();

  // The author commenting on their own idea gets no e-mail.
  const before = (await mailsTo(page, 'servidor1@tre-pi.example', title)).length;
  await page.getByLabel('Seu comentário').fill('Esclarecendo um ponto.');
  await page.getByRole('button', { name: 'Comentar' }).click();
  await expect(main).toContainText('Esclarecendo um ponto.');
  await page.waitForTimeout(3000);
  expect((await mailsTo(page, 'servidor1@tre-pi.example', title)).length).toBe(before);

  // The Laboratório is reminded, without a click, not to say who the author is (FR-063).
  const labContext = await browser.newContext();
  const lab = await labContext.newPage();
  await signIn(lab, 'lab1', `/ideias/${id}`);
  await expect(lab.getByRole('main')).toContainText('Isto ajudaria muito o atendimento.');
  await expect(lab.getByLabel('Seu comentário')).toHaveAccessibleDescription(
    /não divulgue quem é o autor/i,
  );
  await expectNoA11yViolations(lab);

  await labContext.close();
  await otherContext.close();
});

test('the whole discussion works with the keyboard only', async ({ page }) => {
  await signIn(page, 'servidor1');
  const created = await api(page, 'POST', '/ideas', {
    title: `Ideia só com teclado ${Date.now()}`,
    description: 'Texto da ideia discutida só com o teclado.',
  });
  const id = (await created.json()).id as string;
  await api(page, 'POST', `/ideas/${id}/publish`);
  await page.goto(`/ideias/${id}`);

  const field = page.getByLabel('Seu comentário');
  await field.focus();
  await page.keyboard.type('Comentário escrito sem mouse.');
  await page.keyboard.press('Tab');
  await expect(page.getByRole('button', { name: 'Comentar' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('main')).toContainText('Comentário escrito sem mouse.');
});
