import { expect, test, type Browser, type Page } from '@playwright/test';

import { expectNoA11yViolations } from './a11y';
import { api, attachImage, signIn, type Username } from './support/session';

// T147 (FR-093, SC-010): axe on every screen of the catalog, including its errors, empty states and
// dialogs, and on the admin. The journeys in us*.spec.ts check the same screens along
// the way; this file is the complete list, so a new screen must be added here.
//
// The "Priorizar a ideia?" dialog needs gestor1 with the Management role, which
// us6-dashboard.spec.ts takes away and gives back while it runs; it is checked there, so this file
// does not race with it.

const MISSING_ID = '00000000-0000-4000-8000-000000000000';

async function as(browser: Browser, username: Username, path = '/ideias'): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await signIn(page, username, path);
  return page;
}

/** An idea of the person signed in on the page; published unless `draft`. */
async function idea(page: Page, title: string, draft = false): Promise<string> {
  const created = await api(page, 'POST', '/ideas', {
    title,
    description: 'Ideia criada para conferir a acessibilidade das telas.',
  });
  const id = (await created.json()).id as string;
  if (!draft) {
    await api(page, 'POST', `/ideas/${id}/publish`);
  }
  return id;
}

/** Checks the page after the text is on the screen, so axe sees the final state. */
async function check(page: Page, text: string | RegExp): Promise<void> {
  await expect(page.getByRole('main')).toContainText(text);
  await expectNoA11yViolations(page);
}

test.describe('every screen passes axe @a11y', () => {
  test('public screens, without login', async ({ page }) => {
    await page.goto('/privacidade');
    await check(page, 'encarregado');

    await page.goto('/');
    await check(page, 'ideias de inovação');
    await page.goto('/?saiu=1');
    await check(page, 'Você saiu');
    await page.goto('/sair');
    await check(page, 'outros sistemas');

    for (const reason of ['dominio', 'cadastro', 'desativado', 'falha']) {
      await page.goto(`/acesso-recusado?motivo=${reason}`);
      await check(page, reason === 'falha' ? 'Não foi possível' : 'Acesso não permitido');
    }

    await page.goto('/pagina-que-nao-existe');
    await check(page, /não encontrada/i);
  });

  test("the author's screens, with their errors", async ({ page }) => {
    const tag = `a11y${Date.now()}`;
    await signIn(page, 'servidor1');
    const published = await idea(page, `Ideia publicada ${tag}`);
    const draft = await idea(page, `Rascunho ${tag}`, true);

    // Catalog: with results and with nothing found.
    await page.goto(`/ideias?q=${tag}`);
    await check(page, `Ideia publicada ${tag}`);
    await page.goto('/ideias?q=zzzznadaencontrado');
    await check(page, 'Nenhuma ideia encontrada');

    await page.goto('/minhas-ideias');
    await check(page, `Rascunho ${tag}`);

    // The form, empty, with the required fields missing and with a video chosen.
    await page.goto('/ideias/nova');
    await check(page, /não inclua seu nome/i);
    await page.getByRole('button', { name: 'Salvar rascunho' }).click();
    await check(page, 'Informe o título.');
    await page.locator('input[type=file]').setInputFiles({
      name: 'gravacao.mp4',
      mimeType: 'video/mp4',
      buffer: Buffer.from('not really a video'),
    });
    await check(page, 'Os metadados do vídeo são mantidos');

    // "Cancelar" asks, because of the video (spec 002, D-59).
    await page.getByRole('button', { name: 'Cancelar' }).click();
    const discarding = page.getByRole('dialog', { name: 'Descartar o que não foi salvo?' });
    await expect(discarding).toBeVisible();
    await expectNoA11yViolations(page);
    await discarding.getByRole('button', { name: 'Continuar editando' }).click();
    await expect(discarding).toHaveCount(0);

    // A draft with an attachment already sent; then a file refused by the server (HTML disguised
    // as PNG).
    await attachImage(page, draft, 'planta.png');
    await page.goto(`/ideias/${draft}/editar`);
    await expect(page.getByLabel('Título')).toHaveValue(`Rascunho ${tag}`);
    await check(page, 'Anexos já enviados');
    await page.getByRole('checkbox', { name: /Pedir avaliação da IA/ }).uncheck();
    await page.locator('input[type=file]').setInputFiles({
      name: 'teste.png',
      mimeType: 'image/png',
      buffer: Buffer.from('<html><script>alert(1)</script></html>'),
    });
    await page.getByRole('button', { name: 'Salvar rascunho' }).click();
    await expect(page.getByRole('alert')).toContainText(/PDF/);
    await expectNoA11yViolations(page);

    // The draft, before and after asking for the AI evaluation. The AI is off in the test
    // environment (AI_ENABLED=false), so the request stays pending: the DONE and FAILED states
    // need the AI on and are checked by hand (docs/validacao-mvp.md).
    await page.goto(`/ideias/${draft}`);
    await check(page, 'Só você vê este rascunho.');
    await check(page, 'Esta ideia ainda não foi avaliada pela IA.');
    await page.getByRole('button', { name: 'Enviar para a IA' }).click();
    await check(page, 'Avaliação pedida.');

    // The two confirmations of the draft (spec 002, D-38).
    for (const [action, title] of [
      ['Publicar', 'Publicar a ideia?'],
      ['Excluir rascunho', 'Excluir o rascunho?'],
    ]) {
      await page.getByRole('button', { name: action }).click();
      const dialog = page.getByRole('dialog', { name: title });
      await expect(dialog).toBeVisible();
      await expectNoA11yViolations(page);
      await dialog.getByRole('button', { name: 'Cancelar' }).click();
      await expect(dialog).toHaveCount(0);
    }

    // The author's published idea: no vote, with the reason.
    await page.goto(`/ideias/${published}`);
    await check(page, `Ideia publicada ${tag}`);

    // An idea that does not exist, and a restricted page.
    await page.goto(`/ideias/${MISSING_ID}`);
    await expect(page.getByRole('alert')).toBeVisible();
    await expectNoA11yViolations(page);
    await page.goto('/painel');
    await expect(page).toHaveURL('/sem-permissao');
    await check(page, /restrita/i);
  });

  test('the session that ends while the page is open', async ({ page }) => {
    await signIn(page, 'servidor2');
    await page.context().clearCookies();
    await page.getByRole('searchbox', { name: 'Buscar' }).fill('qualquer');
    await page.keyboard.press('Enter');
    await expect(page.getByText('Sua sessão terminou.')).toBeVisible();
    await expectNoA11yViolations(page);
  });

  test('a reader votes and comments', async ({ page, browser }) => {
    await signIn(page, 'servidor1');
    const id = await idea(page, `Ideia para votar ${Date.now()}`);

    const reader = await as(browser, 'servidor2', `/ideias/${id}`);
    await check(reader, 'Em avaliação');
    // The radio itself is visually hidden; the person clicks the star (its label).
    await reader.locator('[role=radiogroup] label', { hasText: '4 estrelas' }).click();
    await check(reader, 'Sua nota: 4 de 5');
    await reader.getByRole('button', { name: 'Comentar' }).click(); // empty: an error
    await expect(reader.getByRole('alert')).toBeVisible();
    await expectNoA11yViolations(reader);
    await reader.getByLabel('Seu comentário').fill('Comentário para conferir a tela.');
    await reader.getByRole('button', { name: 'Comentar' }).click();
    await check(reader, 'Comentário para conferir a tela.');
    await reader
      .getByRole('button', { name: /^Responder/ })
      .first()
      .click();
    await expectNoA11yViolations(reader);
    await reader.context().close();
  });

  test("the Laboratório's screens and dialogs", async ({ page, browser }) => {
    await signIn(page, 'servidor1');
    const id = await idea(page, `Ideia para a curadoria ${Date.now()}`);
    const reader = await as(browser, 'servidor2', `/ideias/${id}`);
    await reader.getByLabel('Seu comentário').fill('Comentário a moderar.');
    await reader.getByRole('button', { name: 'Comentar' }).click();
    await expect(reader.getByRole('main')).toContainText('Comentário a moderar.');
    await reader.context().close();

    const lab = await as(browser, 'lab1', `/ideias/${id}`);
    await check(lab, 'Autor: Servidor Um');

    // A status change, then the revert with its required justification.
    await lab.getByRole('button', { name: 'Encerrar a avaliação' }).click();
    await expect(lab.getByRole('dialog')).toBeVisible();
    await expectNoA11yViolations(lab);
    await lab.getByRole('dialog').getByRole('button', { name: 'Confirmar' }).click();
    await expect(lab.getByRole('dialog')).toHaveCount(0);
    await lab.getByRole('button', { name: 'Desfazer a última mudança' }).click();
    const reverting = lab.getByRole('dialog', { name: 'Desfazer a última mudança?' });
    await reverting.getByRole('button', { name: 'Confirmar' }).click();
    await expect(reverting).toContainText('Informe a justificativa.');
    await expectNoA11yViolations(lab);
    await reverting.getByRole('button', { name: 'Cancelar' }).click();

    // Hiding the comment, with the error; then hiding the idea.
    await lab.getByRole('button', { name: /Ocultar comentário de Servidor Dois/ }).click();
    const hiding = lab.getByRole('dialog', { name: 'Ocultar o comentário?' });
    await hiding.getByRole('button', { name: 'Ocultar' }).click();
    await expect(hiding).toContainText('Informe a justificativa.');
    await expectNoA11yViolations(lab);
    await hiding.getByRole('button', { name: 'Cancelar' }).click();

    await lab.getByRole('button', { name: 'Ocultar a ideia' }).click();
    const hidingIdea = lab.getByRole('dialog', { name: 'Ocultar a ideia?' });
    await hidingIdea
      .getByLabel('Justificativa (obrigatória)')
      .fill('Conferência de acessibilidade.');
    await hidingIdea.getByRole('button', { name: 'Ocultar' }).click();
    await check(lab, 'Restaure a ideia antes de mudar o status');
    await lab.getByRole('button', { name: 'Restaurar a ideia' }).click();
    await expect(lab.getByRole('dialog', { name: 'Restaurar a ideia?' })).toBeVisible();
    await expectNoA11yViolations(lab);
    await lab.getByRole('dialog').getByRole('button', { name: 'Restaurar' }).click();
    await expect(lab.getByRole('dialog')).toHaveCount(0);

    // Catalog with the hidden ideas, the roles and the dashboard.
    await lab.goto('/ideias?ocultadas=1');
    await expect(lab.getByLabel('Mostrar também as ocultadas')).toBeChecked();
    await expectNoA11yViolations(lab);

    await lab.goto('/perfis');
    await check(lab, 'já entraram no Castanha ao menos uma vez');
    await lab.getByLabel('Buscar servidor por nome ou login').fill('servidor2');
    await lab.getByRole('button', { name: 'Buscar' }).click();
    await lab.getByRole('button', { name: 'Conceder Gestão a Servidor Dois' }).click();
    await expect(lab.getByRole('dialog', { name: 'Conceder o perfil Gestão?' })).toBeVisible();
    await expectNoA11yViolations(lab);
    await lab.getByRole('dialog').getByRole('button', { name: 'Cancelar' }).click();
    await lab.getByLabel('Buscar servidor por nome ou login').fill('zzzzninguem');
    await lab.getByRole('button', { name: 'Buscar' }).click();
    await expectNoA11yViolations(lab);

    await lab.goto('/painel');
    await check(lab, 'Participação no período');
    await lab.getByLabel('De', { exact: true }).fill('2026-12-31');
    await lab.getByLabel('Até', { exact: true }).fill('2026-01-01');
    await lab.getByRole('button', { name: 'Ver período' }).click();
    await expect(lab.getByRole('alert')).toBeVisible();
    await expectNoA11yViolations(lab);
    await lab.context().close();
  });

  test('the admin', async ({ page }) => {
    await signIn(page, 'lab1');
    for (const path of [
      '/admin/',
      '/admin/ideas/idea/',
      '/admin/accounts/user/',
      '/admin/admin/logentry/',
    ]) {
      await page.goto(path);
      await expect(page.locator('#content')).toBeVisible();
      await expectNoA11yViolations(page);
    }
    await page.goto('/admin/accounts/user/');
    const first = page.locator('#result_list tbody a').first();
    await first.click();
    await expect(page.locator('#content form')).toBeVisible();
    await expectNoA11yViolations(page);

    await page.goto('/admin/no-such-page/');
    await expectNoA11yViolations(page);
  });

  for (const colorScheme of ['light', 'dark'] as const) {
    test(`the prompt of the AI in the admin, ${colorScheme}`, async ({ page }) => {
      await page.emulateMedia({ colorScheme });
      await signIn(page, 'lab1');
      const versions = '/admin/ai_evaluation/promptversion/';
      for (const path of [versions, `${versions}1/change/`]) {
        await page.goto(path);
        await expect(page.locator('#content')).toBeVisible();
        await expectNoA11yViolations(page);
      }

      // The colors of the editor, with every kind of formatting. Nothing is saved.
      await page.goto(`${versions}add/`);
      const field = page.getByRole('textbox', { name: 'Texto do prompt' });
      await expect(page.getByRole('toolbar', { name: 'Formatação' })).toBeVisible();
      await field.focus();
      await page.keyboard.press('ControlOrMeta+A');
      for (const line of [
        '# Título',
        '**negrito** e *itálico* com `código`',
        'https://exemplo.invalid/solto',
        '[link](https://exemplo.invalid/pagina)',
        '![imagem](https://exemplo.invalid/a.png)',
        '<b class="x">marca</b>',
        '> citação',
      ]) {
        await page.keyboard.type(line);
        await page.keyboard.press('Enter');
        await page.keyboard.press('Enter'); // leaves the quotation
      }
      await expect(page.locator('.cm-url').first()).toBeVisible();
      await expectNoA11yViolations(page);

      await page.getByRole('button', { name: 'Negrito' }).hover();
      await expectNoA11yViolations(page);
    });
  }
});
