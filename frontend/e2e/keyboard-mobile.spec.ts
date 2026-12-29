import { expect, test, type Locator, type Page } from '@playwright/test';

import { api, attachImage, signIn } from './support/session';

// The journeys with the keyboard only, at the width of a phone (spec 002, SC-204).

const PHONE = { width: 320, height: 720 };

/** Goes on with Tab alone until the element, which must be ahead. */
async function tabTo(page: Page, target: Locator): Promise<void> {
  for (let step = 0; step < 10; step++) {
    await page.keyboard.press('Tab');
    if (await target.evaluate((element) => element === document.activeElement)) {
      return expectFocus(page, target);
    }
  }
  throw new Error('not reachable with the keyboard');
}

/** The focus must be on the element, inside the window and with the ring drawn (FR-221). */
async function expectFocus(page: Page, target: Locator): Promise<void> {
  await expect(target).toBeFocused();
  await expect(target).toBeInViewport({ ratio: 1 });
  const ring = await target.evaluate((element) => {
    const { outlineStyle, outlineWidth, boxShadow } = getComputedStyle(element);
    return { outlineStyle, outlineWidth, shadow: boxShadow !== 'none' };
  });
  expect(ring).toEqual({ outlineStyle: 'solid', outlineWidth: '3px', shadow: true });
}

test('the top is used with the keyboard only', async ({ page }) => {
  // On the phone "Sair" is inside the menu, and signIn waits for it to be in sight.
  await signIn(page, 'servidor1');
  await page.setViewportSize(PHONE);
  await page.goto('/ideias');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Catálogo de ideias');
  await page.waitForLoadState('networkidle');

  // The shortcut is the first stop, and leads past the header.
  const main = page.getByRole('main');
  const skip = page.getByRole('link', { name: 'Pular para o conteúdo' });
  await page.keyboard.press('Tab');
  await expectFocus(page, skip);
  await page.keyboard.press('Enter');
  await expect(main).toBeFocused();
  await page.keyboard.press('Tab');
  await expectFocus(page, main.getByRole('link', { name: 'Início' }));

  // Back to the header, against the order: the menu is closed, so its items are not stops.
  const button = page.getByRole('button', { name: 'Menu' });
  const menu = page.getByRole('navigation', { name: 'Principal' });
  await page.keyboard.press('Shift+Tab');
  await expectFocus(page, button);
  await expect(button).toHaveAttribute('aria-expanded', 'false');

  await page.keyboard.press('Enter');
  await expect(button).toHaveAttribute('aria-expanded', 'true');
  await expect(menu).toBeVisible();
  for (const name of ['Catálogo', 'Minhas ideias']) {
    await page.keyboard.press('Tab');
    await expectFocus(page, menu.getByRole('link', { name }));
  }
  await page.keyboard.press('Tab');
  await expectFocus(page, page.getByRole('link', { name: 'Sair', exact: true }));

  await page.keyboard.press('Escape');
  await expect(menu).toBeHidden();
  await expectFocus(page, button);

  // Opens again, now with the space bar, and goes to another screen.
  await page.keyboard.press('Space');
  await expect(menu).toBeVisible();
  await page.keyboard.press('Tab');
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL('/minhas-ideias');
  await expect(main).toBeFocused();
  await expect(menu).toBeHidden();
  await expect(page.getByRole('banner')).toBeInViewport();
});

test('the home page leads to the login with the keyboard only', async ({ page }) => {
  await page.setViewportSize(PHONE);
  await page.goto('/');
  const main = page.getByRole('main');
  await expect(main.getByRole('heading', { level: 1 })).toHaveText(
    'Toda ideia nasce de uma semente',
  );
  await page.waitForLoadState('networkidle');

  const banner = page.getByRole('banner');
  const login = main.getByRole('link', { name: 'Entrar com a conta institucional' });
  for (const target of [
    page.getByRole('link', { name: 'Pular para o conteúdo' }),
    banner.getByRole('link', { name: 'Castanha' }),
    banner.getByRole('link', { name: 'Entrar', exact: true }),
    login,
  ]) {
    await page.keyboard.press('Tab');
    await expectFocus(page, target);
  }

  // The login is a full page navigation to the Keycloak.
  await page.keyboard.press('Enter');
  await expect(page.locator('#kc-login')).toBeVisible();
});

test('the catalog is searched, filtered and opened with the keyboard only', async ({ page }) => {
  const tag = `zk${Date.now()}`; // a word that no other test has used
  await signIn(page, 'servidor1');
  for (const name of ['Primeira', 'Segunda']) {
    const data = { title: `${name} ideia ${tag}`, description: 'Texto.' };
    const { id } = await (await api(page, 'POST', '/ideas', data)).json();
    await api(page, 'POST', `/ideas/${id}/publish`);
  }
  await page.setViewportSize(PHONE);
  await page.goto('/ideias');
  const main = page.getByRole('main');
  await expect(main.getByRole('listitem').first()).toBeVisible();
  await page.waitForLoadState('networkidle');

  // The order of the stops is the one on the screen.
  const search = main.getByRole('searchbox', { name: 'Buscar' });
  const status = main.getByRole('combobox', { name: 'Status' });
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter'); // "Pular para o conteúdo"
  await expect(main).toBeFocused();
  for (const target of [
    main.getByRole('link', { name: 'Início' }),
    main.getByRole('link', { name: 'Cadastrar ideia' }),
    search,
  ]) {
    await page.keyboard.press('Tab');
    await expectFocus(page, target);
  }

  await page.keyboard.type(tag);
  await page.keyboard.press('Tab');
  await expectFocus(page, main.getByRole('button', { name: 'Buscar' }));
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(new RegExp(`q=${tag}`));
  await expect(main.getByRole('listitem')).toHaveCount(2);

  // Each new list takes the focus to the content. "Em avaliação" is the first one after "Todos".
  await expect(main).toBeFocused();
  await tabTo(page, status);
  await page.keyboard.press('ArrowDown');
  await expect(page).toHaveURL(/status=IN_REVIEW/);
  await expect(main.getByRole('listitem')).toHaveCount(2);

  await expect(main).toBeFocused();
  await tabTo(page, main.getByRole('combobox', { name: 'Ordenar por' }));
  // Each card is a single stop, named by the title.
  for (const name of [`Segunda ideia ${tag}`, `Primeira ideia ${tag}`]) {
    await page.keyboard.press('Tab');
    await expectFocus(page, main.getByRole('link', { name, exact: true }));
  }
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(`Primeira ideia ${tag}`);
});

test('an idea is voted, seen and commented with the keyboard only', async ({ page, browser }) => {
  const author = await (await browser.newContext()).newPage();
  await signIn(author, 'servidor1');
  const data = { title: `Ideia pelo teclado ${Date.now()}`, description: 'Texto da ideia.' };
  const { id } = await (await api(author, 'POST', '/ideas', data)).json();
  await attachImage(author, id, 'planta.png');
  await api(author, 'POST', `/ideas/${id}/publish`);
  await author.context().close();

  await signIn(page, 'servidor2');
  await page.setViewportSize(PHONE);
  await page.goto(`/ideias/${id}`);
  const main = page.getByRole('main');
  await expect(main.getByRole('radio')).toHaveCount(5);
  await page.waitForLoadState('networkidle');

  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter'); // "Pular para o conteúdo"
  await expect(main).toBeFocused();
  for (const name of ['Início', 'Catálogo']) {
    await page.keyboard.press('Tab');
    await expectFocus(page, main.getByRole('link', { name }));
  }

  // The radio is visually hidden: the ring is drawn on the star, its label.
  await page.keyboard.press('Tab');
  await expect(main.getByRole('radio').first()).toBeFocused();
  await page.keyboard.press('ArrowRight');
  await expect(main).toContainText('Sua nota: 2 de 5');
  const star = main.locator('[role=radiogroup] label', { hasText: '2 estrelas' });
  await expect(star.getByRole('radio')).toBeFocused();
  await expect(star).toBeInViewport({ ratio: 1 });
  await expect(star).toHaveCSS('outline-style', 'solid');

  // The names open and close with the native control.
  const voters = main.locator('summary', { hasText: 'Quem avaliou' });
  const name = main.getByText('Servidor Dois', { exact: true });
  await expect(voters).toBeVisible();
  await expect(name).toBeHidden();
  await page.keyboard.press('Tab');
  await expectFocus(page, voters);
  await page.keyboard.press('Enter');
  await expect(name).toBeVisible();
  await page.keyboard.press('Space');
  await expect(name).toBeHidden();

  const square = main.getByRole('button', { name: /^Abrir a imagem/ });
  await page.keyboard.press('Tab');
  await expectFocus(page, square);
  await page.keyboard.press('Enter');
  const dialog = page.getByRole('dialog');
  const close = dialog.getByRole('button', { name: 'Fechar' });
  const download = dialog.getByRole('link', { name: /^Baixar/ });
  await expectFocus(page, close);
  await page.keyboard.press('Tab');
  await expectFocus(page, download);
  await page.keyboard.press('Tab');
  await expectFocus(page, close);
  await page.keyboard.press('Escape');
  await expect(dialog).toHaveCount(0);
  await expectFocus(page, square);

  await page.keyboard.press('Tab');
  await expectFocus(page, main.getByRole('link', { name: /^Baixar/ }));
  await page.keyboard.press('Tab');
  await expect(main.getByLabel('Seu comentário')).toBeFocused();
  await page.keyboard.type('Comentário pelo celular, sem mouse.');
  await page.keyboard.press('Tab');
  await expectFocus(page, main.getByRole('button', { name: 'Comentar' }));
  await page.keyboard.press('Enter');
  await expect(main.locator('li[data-comment]')).toContainText('Comentário pelo celular');
});

test('an idea is registered with the keyboard only', async ({ page }) => {
  const title = `Cadastro pelo teclado ${Date.now()}`;
  await signIn(page, 'servidor1');
  await page.setViewportSize(PHONE);
  await page.goto('/ideias/nova');
  const main = page.getByRole('main');
  await expect(main).toContainText('Antes de escrever');
  await page.waitForLoadState('networkidle');

  // The notices come first and are only read: the order of the stops is the one on the screen.
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter'); // "Pular para o conteúdo"
  await expect(main).toBeFocused();
  const field = main.getByLabel('Título');
  const save = main.getByRole('button', { name: 'Salvar rascunho' });
  const cancel = main.getByRole('button', { name: 'Cancelar' });
  for (const target of [
    main.getByRole('link', { name: 'Início' }),
    main.getByRole('link', { name: 'Minhas ideias' }),
    field,
    main.getByLabel('Descrição'),
    main.locator('input[type=file]'),
    main.getByRole('checkbox', { name: /Pedir avaliação da IA/ }),
    save,
    cancel,
  ]) {
    await page.keyboard.press('Tab');
    await expectFocus(page, target);
  }

  // The missing title is pointed out in its own field.
  await page.keyboard.press('Shift+Tab');
  await page.keyboard.press('Enter');
  await expect(main).toContainText('Informe o título.');
  await expectFocus(page, field);
  await page.keyboard.type(title);
  await page.keyboard.press('Tab');
  await page.keyboard.type('Texto da ideia.');

  // Escape gives up leaving: the text and the focus stay.
  await tabTo(page, cancel);
  await page.keyboard.press('Enter');
  const dialog = page.getByRole('dialog', { name: 'Descartar o que não foi salvo?' });
  const discard = dialog.getByRole('button', { name: 'Descartar' });
  await expectFocus(page, discard);
  await page.keyboard.press('Tab');
  await expectFocus(page, dialog.getByRole('button', { name: 'Continuar editando' }));
  await page.keyboard.press('Tab');
  await expectFocus(page, discard);
  await page.keyboard.press('Escape');
  await expect(dialog).toHaveCount(0);
  await expectFocus(page, cancel);
  await expect(field).toHaveValue(title);

  await page.keyboard.press('Shift+Tab');
  await expectFocus(page, save);
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/\/ideias\/[0-9a-f-]{36}$/);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(title);

  // Nothing to lose: "Cancelar" leaves without asking.
  await page.goto(`${page.url()}/editar`);
  await expect(field).toHaveValue(title);
  await cancel.focus();
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL('/minhas-ideias');
});

test('a draft is published with the keyboard only', async ({ page }) => {
  await signIn(page, 'servidor1');
  const data = { title: `Rascunho pelo teclado ${Date.now()}`, description: 'Texto da ideia.' };
  const { id } = await (await api(page, 'POST', '/ideas', data)).json();
  await page.setViewportSize(PHONE);
  await page.goto(`/ideias/${id}`);
  const main = page.getByRole('main');
  await expect(main).toContainText('ainda não foi avaliada');
  await page.waitForLoadState('networkidle');

  // "Próximo passo" comes right after the description, before the AI (D-37).
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter'); // "Pular para o conteúdo"
  await expect(main).toBeFocused();
  const publish = main.getByRole('button', { name: 'Publicar' });
  for (const target of [
    main.getByRole('link', { name: 'Início' }),
    main.getByRole('link', { name: 'Minhas ideias' }),
    publish,
    main.getByRole('link', { name: 'Editar' }),
    main.getByRole('button', { name: 'Excluir rascunho' }),
    main.getByRole('button', { name: 'Enviar para a IA' }),
  ]) {
    await page.keyboard.press('Tab');
    await expectFocus(page, target);
  }

  // Giving up with Escape sends nothing and goes back to the button.
  for (let step = 0; step < 3; step++) {
    await page.keyboard.press('Shift+Tab');
  }
  await expectFocus(page, publish);
  await page.keyboard.press('Enter');
  const dialog = page.getByRole('dialog', { name: 'Publicar a ideia?' });
  const confirm = dialog.getByRole('button', { name: 'Publicar' });
  await expectFocus(page, confirm);
  await page.keyboard.press('Escape');
  await expect(dialog).toHaveCount(0);
  await expectFocus(page, publish);

  await page.keyboard.press('Enter');
  await expectFocus(page, confirm);
  await page.keyboard.press('Tab');
  await expectFocus(page, dialog.getByRole('button', { name: 'Cancelar' }));
  await page.keyboard.press('Tab');
  await expectFocus(page, confirm);
  await page.keyboard.press('Enter');
  await expect(main).toContainText('Em avaliação');
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
});

test('a draft is found and edited with the keyboard only', async ({ page }) => {
  await signIn(page, 'servidor1');
  const data = { title: `Rascunho a continuar ${Date.now()}`, description: 'Texto da ideia.' };
  await api(page, 'POST', '/ideas', data);
  await page.setViewportSize(PHONE);
  await page.goto('/minhas-ideias');
  const main = page.getByRole('main');
  const title = main.getByRole('link', { name: data.title, exact: true });
  await expect(title).toBeVisible();
  await page.waitForLoadState('networkidle');

  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter'); // "Pular para o conteúdo"
  await expect(main).toBeFocused();
  for (const name of ['Início', 'Cadastrar ideia']) {
    await page.keyboard.press('Tab');
    await expectFocus(page, main.getByRole('link', { name }));
  }

  // The title comes before the button that goes straight to the form (D-66).
  await tabTo(page, title);
  await page.keyboard.press('Tab');
  // The browser puts a space before the part of the name that only the screen reader hears.
  const goOn = main.getByRole('link', {
    name: new RegExp(`^Continuar editando ?: ${data.title}$`),
  });
  await expectFocus(page, goOn);
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/\/ideias\/[0-9a-f-]{36}\/editar$/);
  await expect(main.getByLabel('Título')).toHaveValue(data.title);
});

test('the status of an idea is changed with the keyboard only', async ({ page, browser }) => {
  const author = await (await browser.newContext()).newPage();
  await signIn(author, 'servidor1');
  const data = { title: `Curadoria pelo teclado ${Date.now()}`, description: 'Texto da ideia.' };
  const { id } = await (await api(author, 'POST', '/ideas', data)).json();
  await api(author, 'POST', `/ideas/${id}/publish`);
  await author.context().close();

  await signIn(page, 'lab1');
  await page.setViewportSize(PHONE);
  await page.goto(`/ideias/${id}`);
  const main = page.getByRole('main');
  const history = main.locator('[data-history]');
  await expect(history).toContainText('Rascunho → Em avaliação');
  await page.waitForLoadState('networkidle');

  // The order of the stops is the one on the screen, and hiding is the last (D-63).
  const action = (name: string) => main.getByRole('button', { name, exact: true });
  const close = action('Encerrar a avaliação');
  await tabTo(page, close);
  for (const name of ['Levar à gestão', 'Ocultar a ideia']) {
    await page.keyboard.press('Tab');
    await expectFocus(page, action(name));
  }
  await page.keyboard.press('Shift+Tab');
  await page.keyboard.press('Shift+Tab');
  await expectFocus(page, close);

  // Giving up with Escape changes nothing and goes back to the button.
  await page.keyboard.press('Enter');
  const closing = page.getByRole('dialog', { name: 'Encerrar a avaliação?' });
  const confirm = closing.getByRole('button', { name: 'Confirmar' });
  await expectFocus(page, confirm);
  await page.keyboard.press('Escape');
  await expect(closing).toHaveCount(0);
  await expectFocus(page, close);
  await expect(history.getByRole('listitem')).toHaveCount(1);

  await page.keyboard.press('Enter');
  await expectFocus(page, confirm);
  await page.keyboard.press('Tab');
  await expectFocus(page, closing.getByRole('button', { name: 'Cancelar' }));
  await page.keyboard.press('Tab');
  await expectFocus(page, confirm);
  await page.keyboard.press('Enter');
  await expect(history).toContainText('Em avaliação → Avaliação encerrada');

  // The button is gone: the focus goes to the title of the panel, before the new actions.
  await expectFocus(page, main.getByRole('heading', { name: 'Curadoria', exact: true }));
  const undo = action('Desfazer a última mudança');
  for (const target of [action('Levar à gestão'), action('Arquivar'), undo]) {
    await page.keyboard.press('Tab');
    await expectFocus(page, target);
  }

  // The justification that is missing is pointed out in its field.
  await page.keyboard.press('Enter');
  const undoing = page.getByRole('dialog', { name: 'Desfazer a última mudança?' });
  const reason = undoing.getByLabel('Justificativa (obrigatória)');
  await expectFocus(page, reason);
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  await expect(undoing).toContainText('Informe a justificativa.');
  await expectFocus(page, reason);
  await page.keyboard.type('Encerrada por engano.');
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  await expect(undoing).toHaveCount(0);
  await expect(history).toContainText('Encerrada por engano.');
  await expect(close).toBeVisible();
});

test('the dashboard is read with the keyboard only', async ({ page, browser }) => {
  const author = await (await browser.newContext()).newPage();
  await signIn(author, 'servidor1');
  const data = { title: `Painel pelo teclado ${Date.now()}`, description: 'Texto da ideia.' };
  const { id } = await (await api(author, 'POST', '/ideas', data)).json();
  await api(author, 'POST', `/ideas/${id}/publish`);
  await author.context().close();

  // The Laboratório only reads: the dialog of Management is checked in us6-dashboard.spec.ts.
  await signIn(page, 'lab1');
  await page.setViewportSize(PHONE);
  await page.goto('/painel');
  const main = page.getByRole('main');
  const ranking = main.getByRole('region', { name: 'Ranking das ideias' });
  const titles = ranking.getByRole('listitem').getByRole('link');
  await expect(titles.first()).toBeVisible();
  await page.waitForLoadState('networkidle');

  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter'); // "Pular para o conteúdo"
  await expect(main).toBeFocused();
  await page.keyboard.press('Tab');
  await expectFocus(page, main.getByRole('link', { name: 'Início' }));

  // A date field has a stop for the day, the month, the year and the calendar.
  const start = main.getByLabel('De', { exact: true });
  const end = main.getByLabel('Até', { exact: true });
  const see = main.getByRole('button', { name: 'Ver período' });
  const year = new Date().getFullYear();
  await tabTo(page, start);
  await page.keyboard.type(`0101${year + 1}`);
  await expect(start).toHaveValue(`${year + 1}-01-01`);
  await tabTo(page, end);
  await tabTo(page, see);
  await page.keyboard.press('Enter');
  await expect(main).toContainText('A data final deve ser igual ou posterior à data inicial.');
  await expectFocus(page, see);

  // Back to the first part of the date, which is put right.
  for (let step = 0; step < 10; step++) {
    await page.keyboard.press('Shift+Tab');
    if (await start.evaluate((element) => element === document.activeElement)) {
      break;
    }
  }
  await start.press('ArrowLeft');
  await start.press('ArrowLeft');
  await start.press('ArrowLeft');
  await page.keyboard.type(`0101${year}`);
  await expect(start).toHaveValue(`${year}-01-01`);
  await tabTo(page, end);
  await tabTo(page, see);
  await page.keyboard.press('Enter');
  await expect(main).not.toContainText('A data final deve ser igual');

  // In the ranking, each idea is a single stop, in the order of the list.
  for (let index = 0; index < (await titles.count()); index++) {
    await page.keyboard.press('Tab');
    await expectFocus(page, titles.nth(index));
  }
  await expect(ranking.getByRole('button', { name: /Priorizar/ })).toHaveCount(0);

  const next = ranking.getByRole('button', { name: 'Próxima' });
  if (await next.count()) {
    await page.keyboard.press('Tab');
    await expectFocus(page, next);
    await page.keyboard.press('Enter');
    await expect(ranking).toContainText('Página 2 de');
    await expectFocus(page, ranking.getByRole('heading', { name: 'Ranking das ideias' }));
    await page.keyboard.press('Tab');
    await expectFocus(page, titles.first());
  }
});

test('a person is found in the roles with the keyboard only', async ({ page, browser }) => {
  // servidor2 must have signed in once to be found. Nobody's roles change here.
  const other = await (await browser.newContext()).newPage();
  await signIn(other, 'servidor2');
  await other.context().close();

  await signIn(page, 'lab1');
  await page.setViewportSize(PHONE);
  await page.goto('/perfis');
  const main = page.getByRole('main');
  const lab = main.getByRole('region', { name: 'Laboratório de Inovação' });
  await expect(lab).toContainText('lab1@tre-pi.example');
  await page.waitForLoadState('networkidle');

  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter'); // "Pular para o conteúdo"
  await expect(main).toBeFocused();
  await page.keyboard.press('Tab');
  await expectFocus(page, main.getByRole('link', { name: 'Início' }));

  // The search comes first (D-54), and its results before the members.
  const field = main.getByLabel('Buscar servidor por nome ou login');
  const search = main.getByRole('button', { name: 'Buscar' });
  await page.keyboard.press('Tab');
  await expectFocus(page, field);
  await page.keyboard.type('servidor2');
  await page.keyboard.press('Tab');
  await expectFocus(page, search);
  await page.keyboard.press('Enter');
  const row = main.locator('[data-results] li', { hasText: 'servidor2@tre-pi.example' });
  await expect(row).toHaveCount(1);
  await expectFocus(page, search);

  const include = row.getByRole('button', { name: 'Incluir Servidor Dois no Laboratório' });
  const grant = row.getByRole('button', { name: 'Conceder Gestão a Servidor Dois' });
  await tabTo(page, include);
  await page.keyboard.press('Tab');
  await expectFocus(page, grant);

  // Giving up, with Escape or with the button, changes nothing and goes back to the action.
  const dialog = page.getByRole('dialog', { name: 'Conceder o perfil Gestão?' });
  await page.keyboard.press('Enter');
  await expectFocus(page, dialog.getByRole('button', { name: 'Confirmar' }));
  await page.keyboard.press('Escape');
  await expect(dialog).toHaveCount(0);
  await expectFocus(page, grant);
  await page.keyboard.press('Enter');
  await expectFocus(page, dialog.getByRole('button', { name: 'Confirmar' }));
  await page.keyboard.press('Tab');
  await expectFocus(page, dialog.getByRole('button', { name: 'Cancelar' }));
  await page.keyboard.press('Enter');
  await expect(dialog).toHaveCount(0);
  await expectFocus(page, grant);

  // After the results come the members of the Laboratório.
  await tabTo(page, lab.getByRole('button', { name: /^Remover/ }).first());
});

test('a part of the privacy page is reached with the keyboard only, without login', async ({
  page,
}) => {
  await page.setViewportSize(PHONE);
  await page.goto('/privacidade');
  const main = page.getByRole('main');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Privacidade');
  await page.waitForLoadState('networkidle');

  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter'); // "Pular para o conteúdo"
  await expect(main).toBeFocused();
  await page.keyboard.press('Tab');
  await expectFocus(page, main.getByRole('link', { name: 'Início' }));

  // The shortcuts come before the text (D-70).
  const shortcuts = main.getByRole('navigation', { name: 'Nesta página' }).getByRole('link');
  await expect(shortcuts).toHaveCount(6);
  await page.keyboard.press('Tab');
  await expectFocus(page, shortcuts.first());
  const last = shortcuts.filter({ hasText: 'Seus direitos e contato' });
  await tabTo(page, last);

  // Goes to the title of the part, in the same page.
  await page.keyboard.press('Enter');
  await expectFocus(page, main.getByRole('heading', { name: 'Seus direitos e contato' }));
  await expect(page).toHaveURL(/\/privacidade(#.*)?$/);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Privacidade');

  // The reading goes on from there: the next stop is already past the text.
  await page.keyboard.press('Tab');
  await expectFocus(page, page.getByRole('contentinfo').getByRole('link', { name: 'Privacidade' }));
});

test('leaving is given up with the keyboard only', async ({ page }) => {
  await signIn(page, 'servidor1', '/minhas-ideias');
  await page.setViewportSize(PHONE);
  const title = page.getByRole('heading', { level: 1 });
  await expect(title).toHaveText('Minhas ideias');
  await page.waitForLoadState('networkidle');

  // "Sair" is the last item of the menu.
  const button = page.getByRole('button', { name: 'Menu' });
  await tabTo(page, button);
  await page.keyboard.press('Enter');
  await expect(button).toHaveAttribute('aria-expanded', 'true');
  await tabTo(page, page.getByRole('banner').getByRole('link', { name: 'Sair', exact: true }));
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL('/sair');
  await expect(title).toHaveText('Sair do Castanha?');

  const main = page.getByRole('main');
  const confirm = main.getByRole('button', { name: 'Confirmar' });
  await tabTo(page, confirm);
  await page.keyboard.press('Tab');
  await expectFocus(page, main.getByRole('button', { name: 'Cancelar' }));
  await page.keyboard.press('Enter');

  // Back to the previous screen, still signed in.
  await expect(page).toHaveURL('/minhas-ideias');
  await expect(title).toHaveText('Minhas ideias');
  expect((await page.request.get('/api/v1/me')).status()).toBe(200);
});
