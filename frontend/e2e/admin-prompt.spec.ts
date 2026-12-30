import { expect, test, type Locator, type Page } from '@playwright/test';

import { signIn } from './support/session';

// The editor of the prompt in the admin (spec 003: FR-313, FR-314, FR-321, SC-308, contract "Editor").
//
// The prompt is one for the whole system, so these tests run one at a time, and at the end the
// version that was active is active again and the ones created here are deleted.

// One worker, in order; unlike `serial`, a failure does not skip the others.
test.describe.configure({ mode: 'default' });
test.use({ actionTimeout: 10_000 });

const LIST = '/admin/ai_evaluation/promptversion/';
const EDIT = `${LIST}add/`;
const ASSETS = '**/static/admin/ai_evaluation/**';
const BUTTONS = [
  'Negrito',
  'Itálico',
  'Título',
  'Citação',
  'Lista',
  'Lista numerada',
  'Desfazer',
  'Refazer',
];

let original: { active: string; numbers: string[] } | undefined;

async function versions(page: Page): Promise<{ active: string; numbers: string[] }> {
  await page.goto(LIST);
  const rows = page.locator('#result_list tbody tr');
  await expect(rows.first()).toBeVisible();
  const active = rows.filter({ has: page.locator('.field-is_active img[alt="True"]') });
  return {
    active: (await active.locator('.field-number').innerText()).trim(),
    numbers: (await rows.locator('.field-number').allInnerTexts()).map((text) => text.trim()),
  };
}

async function reactivate(page: Page, number: string): Promise<void> {
  await page.goto(LIST);
  await page.locator(`input[name=_selected_action][value="${number}"]`).check();
  await page.locator('select[name=action]').selectOption({ label: 'Reativar versão' });
  await page.locator('button[name=index]').click();
  await expect(page.locator('.messagelist')).toContainText(`nº ${number}`);
}

test.beforeAll(async ({ browser }) => {
  const page = await browser.newPage();
  await signIn(page, 'lab1');
  original = await versions(page);
  await page.close();
});

test.afterAll(async ({ browser }) => {
  if (!original) {
    return;
  }
  const page = await browser.newPage();
  await signIn(page, 'lab1');
  const now = await versions(page);
  if (now.active !== original.active) {
    await reactivate(page, original.active);
  }
  for (const number of now.numbers.filter((n) => !original!.numbers.includes(n))) {
    await page.goto(`${LIST}${number}/delete/`);
    await page.locator('#content form input[type=submit]').click();
    await expect(page).toHaveURL(LIST);
  }
  expect(await versions(page)).toEqual(original);
  await page.close();
});

const field = (page: Page): Locator => page.getByRole('textbox', { name: 'Texto do prompt' });
const toolbar = (page: Page): Locator => page.getByRole('toolbar', { name: 'Formatação' });
const button = (page: Page, name: string): Locator =>
  toolbar(page).getByRole('button', { name, exact: true });

/** What the form would send. The editor hides this field and keeps it up to date. */
const sent = (page: Page): Promise<string> => page.locator('#id_text').inputValue();

async function openEditor(page: Page): Promise<void> {
  await page.goto(EDIT);
  await expect(toolbar(page)).toBeVisible();
}

/** Replaces the whole text, line by line, as a person would type it. */
async function write(page: Page, ...lines: string[]): Promise<void> {
  await field(page).focus();
  await page.keyboard.press('ControlOrMeta+A');
  await page.keyboard.press('Delete');
  for (const [index, line] of lines.entries()) {
    if (index > 0) {
      await page.keyboard.press('Enter');
    }
    await page.keyboard.type(line);
  }
  await expect(page.locator('#id_text')).toHaveValue(lines.join('\n'));
}

const submit = (page: Page): Promise<void> => page.getByRole('button', { name: 'Salvar' }).click();

async function saveAndCheck(page: Page, text: string): Promise<void> {
  await submit(page);
  await expect(page).toHaveURL(LIST);
  await page.locator('#result_list tbody tr .field-number a').first().click();
  await expect(page.locator('.field-text .readonly')).toHaveText(text);
}

test('the formatting shows while the person writes', async ({ page }) => {
  await signIn(page, 'lab1');
  await openEditor(page);
  await write(page, 'comum', '# Grande', '**forte**', '', '- item');

  const style = (text: string, property: string): Promise<string> =>
    page
      .locator('.CodeMirror-line span', { hasText: text })
      .last()
      .evaluate((element, name) => getComputedStyle(element).getPropertyValue(name), property);
  const size = async (text: string): Promise<number> => parseFloat(await style(text, 'font-size'));
  expect(await size('Grande')).toBeGreaterThan(await size('comum'));
  expect(await style('comum', 'font-weight')).toBe('400');
  expect(await style('forte', 'font-weight')).toBe('700');
  await expect(page.locator('.cm-formatting-list')).toHaveCSS('font-weight', '700');
});

test('accents are kept, also when the person types fast', async ({ page }) => {
  await signIn(page, 'lab1');
  await openEditor(page);
  await write(page, 'T');
  // A dead key and then the letter, as in the Brazilian keyboard.
  const keyboard = await page.context().newCDPSession(page);
  for (const text of ['´', 'í']) {
    await keyboard.send('Input.imeSetComposition', { text, selectionStart: 1, selectionEnd: 1 });
  }
  await keyboard.send('Input.insertText', { text: 'í' });
  await page.keyboard.type('tulo');
  await expect(page.locator('#id_text')).toHaveValue('Título');
});

test('the editor is as wide as the form, and the selection follows the theme', async ({ page }) => {
  await signIn(page, 'lab1');
  await page.emulateMedia({ colorScheme: 'dark' });
  await openEditor(page);
  const width = async (selector: string): Promise<number> =>
    (await page.locator(selector).boundingBox())!.width;
  expect(await width('.EasyMDEContainer')).toBeGreaterThan((await width('.field-text')) - 40);

  // Dark text on a light color, or the other way around: never two light ones.
  const selection = await page
    .locator('.CodeMirror-line span')
    .first()
    .evaluate((element) => {
      const { color, backgroundColor } = getComputedStyle(element, '::selection');
      const context = document.createElement('canvas').getContext('2d')!;
      return [color, backgroundColor].map((value) => {
        context.fillStyle = value;
        context.fillRect(0, 0, 1, 1);
        return context.getImageData(0, 0, 1, 1).data[1];
      });
    });
  expect(Math.abs(selection[0] - selection[1])).toBeGreaterThan(120);
});

test('everything works with the keyboard only', async ({ page }) => {
  await signIn(page, 'lab1');
  await openEditor(page);
  await write(page, 'texto');

  // In and out of the field, without changing the text.
  await page.keyboard.press('Tab');
  await expect(page.getByRole('button', { name: 'Salvar' })).toBeFocused();
  await page.keyboard.press('Shift+Tab');
  await expect(field(page)).toBeFocused();
  for (const name of [...BUTTONS].reverse()) {
    await page.keyboard.press('Shift+Tab');
    await expect(button(page, name)).toBeFocused();
  }
  await page.keyboard.press('Shift+Tab');
  await expect(toolbar(page).locator(':focus')).toHaveCount(0);
  for (const name of BUTTONS) {
    await page.keyboard.press('Tab');
    await expect(button(page, name)).toBeFocused();
  }
  await page.keyboard.press('Tab');
  await expect(field(page)).toBeFocused();
  expect(await sent(page)).toBe('texto');

  // Enter runs each button on the selected text.
  for (const [name, expected] of [
    ['Negrito', /^\*\*texto\*\*$/],
    ['Itálico', /^\*texto\*$/],
    ['Título', /^#+ texto$/],
    ['Citação', /^> texto$/],
    ['Lista', /^[*-] texto$/],
    ['Lista numerada', /^1\. texto$/],
  ] as const) {
    await write(page, 'texto');
    await page.keyboard.press('ControlOrMeta+A');
    await button(page, name).focus();
    await page.keyboard.press('Enter');
    await expect(page.locator('#id_text')).toHaveValue(expected);
  }
  await button(page, 'Desfazer').focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('#id_text')).toHaveValue('texto');
  await button(page, 'Refazer').focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('#id_text')).toHaveValue('1. texto');
});

test('the bar, the buttons and the field have names and the help', async ({ page }) => {
  await signIn(page, 'lab1');
  await openEditor(page);
  await expect(toolbar(page).getByRole('button')).toHaveCount(BUTTONS.length);
  for (const name of BUTTONS) {
    await expect(button(page, name)).toBeVisible();
  }
  await expect(field(page)).toHaveAccessibleDescription(/Markdown.*10\.000 caracteres/);

  // The label leads to the field, as in any form.
  await page.getByText('Texto do prompt', { exact: false }).first().click();
  await expect(field(page)).toBeFocused();

  // The error is announced with the field.
  await write(page, '');
  await submit(page);
  await expect(page.locator('.errorlist')).toContainText('Escreva o texto do prompt.');
  await expect(field(page)).toHaveAccessibleDescription(/Escreva o texto do prompt\./);
});

test('on a phone, nothing scrolls sideways and the buttons are large', async ({ page }) => {
  await signIn(page, 'lab1');
  await page.setViewportSize({ width: 320, height: 720 });
  await openEditor(page);
  await write(page, `https://exemplo.invalid/${'a'.repeat(120)}`, 'palavra '.repeat(30).trim());

  for (const part of [toolbar(page), page.locator('.CodeMirror')]) {
    const box = (await part.boundingBox())!;
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(320);
  }
  expect(await toolbar(page).evaluate((bar) => bar.scrollWidth - bar.clientWidth)).toBe(0);
  await expect(page.locator('.CodeMirror-hscrollbar')).toBeHidden();
  for (const name of BUTTONS) {
    const box = (await button(page, name).boundingBox())!;
    expect(box.width, name).toBeGreaterThanOrEqual(44);
    expect(box.height, name).toBeGreaterThanOrEqual(44);
    expect(box.x + box.width, name).toBeLessThanOrEqual(320);
  }
});

test('two windows: the second one is warned and keeps its text', async ({ page }) => {
  await signIn(page, 'lab1');
  const other = await page.context().newPage();
  const warning = /A versão ativa mudou para a nº \d+ enquanto você editava/;

  await openEditor(page);
  await openEditor(other);
  await write(page, 'Texto da primeira janela');
  await saveAndCheck(page, 'Texto da primeira janela');
  await write(other, 'Texto da segunda janela');
  await submit(other);
  await expect(other.locator('.errorlist')).toContainText(warning);
  expect(await sent(other)).toBe('Texto da segunda janela');
  await expect(field(other)).toContainText('Texto da segunda janela');
  await saveAndCheck(other, 'Texto da segunda janela');

  // Reactivating a version counts as a change too.
  await openEditor(other);
  await write(other, 'Terceiro texto');
  await reactivate(page, original!.active);
  await submit(other);
  await expect(other.locator('.errorlist')).toContainText(warning);
  await saveAndCheck(other, 'Terceiro texto');
});

// --- Network and partial failures (SC-308, CHK325) ------------------------------------------------

test('no request leaves the application', async ({ page, baseURL }) => {
  await signIn(page, 'lab1');
  const outside: string[] = [];
  page.context().on('request', (request) => {
    const { origin, protocol } = new URL(request.url());
    if (protocol.startsWith('http') && origin !== new URL(baseURL!).origin) {
      outside.push(request.url());
    }
  });
  const lines = [
    '![imagem](https://exemplo.invalid/a.png)',
    '[link](https://exemplo.invalid/pagina)',
    'https://exemplo.invalid/solto',
    '<img src="https://exemplo.invalid/b.png">',
  ];
  await openEditor(page);
  await write(page, ...lines);
  for (const shortcut of ['F9', 'F11', 'ControlOrMeta+P']) {
    await page.keyboard.press(shortcut); // side by side, full screen and preview are off
  }
  await expect(page.locator('.editor-preview-active, .editor-preview-active-side')).toHaveCount(0);
  await expect(page.locator('.CodeMirror-fullscreen')).toHaveCount(0);
  await submit(page);
  await expect(page).toHaveURL(LIST);
  await page.goto(EDIT); // now it opens with the images and links
  await expect(field(page)).toContainText('exemplo.invalid/a.png');
  await page.waitForLoadState('networkidle');
  expect(outside).toEqual([]);
});

for (const [what, pattern] of [
  ['the editor', '**/easymde.min.js'],
  ['the own script', '**/prompt-editor.js'],
]) {
  test(`without ${what}, the plain field works`, async ({ page }) => {
    await page.route(pattern, (route) => route.abort());
    await signIn(page, 'lab1');
    await page.goto(EDIT);
    await expect(toolbar(page)).toHaveCount(0);
    await expect(page.locator('#id_text')).toBeVisible();
    await page.locator('#id_text').fill(`Sem ${what}`);
    await saveAndCheck(page, `Sem ${what}`);
  });
}

for (const [what, pattern] of [
  ['style', `${ASSETS}/*.css`],
  ['icon font', '**/*.woff2'],
]) {
  test(`without the ${what}, the buttons keep their names and work`, async ({ page }) => {
    let blocked = 0;
    await page.route(pattern, (route) => {
      blocked += 1;
      return route.abort();
    });
    await signIn(page, 'lab1');
    await openEditor(page);
    for (const name of BUTTONS) {
      await expect(button(page, name)).toBeVisible();
    }
    await write(page, `Sem ${what}`);
    await page.keyboard.press('ControlOrMeta+A');
    await button(page, 'Negrito').click();
    await expect(page.locator('#id_text')).toHaveValue(`**Sem ${what}**`);
    expect(blocked).toBeGreaterThan(0);
    await saveAndCheck(page, `**Sem ${what}**`);
  });
}

for (const [moment, breakage] of [
  [
    'while the bar is created',
    'EasyMDE.prototype.createToolbar = () => { throw new Error("x"); };',
  ],
  [
    'at the end',
    `const Complete = EasyMDE;
     window.EasyMDE = function (options) { new Complete(options); throw new Error('x'); };
     Object.assign(window.EasyMDE, Complete);`,
  ],
]) {
  test(`if the editor fails ${moment}, the plain field comes back`, async ({ page }) => {
    await page.route('**/easymde.min.js', async (route) => {
      const response = await route.fetch();
      await route.fulfill({
        response,
        body: `${await response.text()}\n;(() => { ${breakage} })();`,
      });
    });
    await signIn(page, 'lab1');
    await page.goto(EDIT);
    await expect(page.locator('#id_text')).toBeVisible();
    await expect(page.locator('.EasyMDEContainer, .CodeMirror')).toHaveCount(0);
    await page.locator('#id_text').fill(`Falha ${moment}`);
    await saveAndCheck(page, `Falha ${moment}`); // not the text of the broken editor
  });
}
