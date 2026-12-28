import { expect, test, type Page } from '@playwright/test';

import { api, signIn } from './support/session';

// What every screen shares: letter, colors and no request to other addresses (spec 002).

const PUBLIC_SCREENS = [
  '/',
  '/privacidade',
  '/sair',
  '/acesso-recusado?motivo=dominio',
  '/pagina-que-nao-existe',
];

/** Opens the address and waits for its content, images and letter included. */
async function open(page: Page, path: string): Promise<void> {
  await page.goto(path);
  await expect(page.locator('main h1')).toBeVisible();
  await page.waitForLoadState('networkidle');
}

test.describe('letter', () => {
  test('Nunito comes from the application itself (FR-206)', async ({ page, baseURL }) => {
    const fonts: string[] = [];
    page.on('request', (request) => {
      if (request.resourceType() === 'font') {
        fonts.push(request.url());
      }
    });
    await open(page, '/');

    const loaded = await page.evaluate(async () => {
      await document.fonts.ready;
      return [...document.fonts]
        .filter((face) => face.status === 'loaded')
        .map((face) => face.family.replaceAll('"', ''));
    });
    // The build also writes the @font-face in the page itself, so the same face may appear twice.
    expect([...new Set(loaded)]).toEqual(['Nunito']);
    const origins = new Set(fonts.map((url) => new URL(url).origin));
    expect([...origins]).toEqual([new URL(baseURL!).origin]);
    const family = await page.evaluate(() => getComputedStyle(document.body).fontFamily);
    expect(family).toMatch(/^"?Nunito"?, system-ui/);
  });

  test('without the letter file, the texts are still visible', async ({ page }) => {
    let blocked = 0;
    await page.route('**/*.woff2', (route) => {
      blocked++;
      return route.abort();
    });
    await open(page, '/');

    expect(blocked).toBeGreaterThan(0);
    // "swap" is what makes the browser draw the text at once with the letter of the system.
    const faces = await page.evaluate(() =>
      [...document.fonts].map((face) => `${face.display} ${face.status}`),
    );
    expect([...new Set(faces)]).toEqual(['swap error']);
    await expect(page.locator('main h1')).toBeVisible();
    await expect(page.locator('main p').first()).toBeVisible();
  });
});

test('no screen asks anything of another address (SC-207)', async ({ page, browser, baseURL }) => {
  const origin = new URL(baseURL!).origin;
  const outside: string[] = [];
  const watch = (watched: Page) =>
    watched.on('request', (request) => {
      const url = new URL(request.url());
      if (/^(https?|wss?):$/.test(url.protocol) && url.origin !== origin) {
        outside.push(`${watched.url()} -> ${request.url()}`);
      }
    });

  watch(page);
  for (const path of PUBLIC_SCREENS) {
    await open(page, path);
  }

  // The login itself goes through the Keycloak, so the watch starts after it.
  const author = await (await browser.newContext()).newPage();
  await signIn(author, 'servidor1');
  const create = async (title: string): Promise<string> => {
    const data = { title, description: 'Ideia para conferir os pedidos da tela.' };
    return (await (await api(author, 'POST', '/ideas', data)).json()).id;
  };
  const draft = await create(`Rascunho sem pedidos externos ${Date.now()}`);
  const published = await create(`Ideia sem pedidos externos ${Date.now()}`);
  await api(author, 'POST', `/ideas/${published}/publish`);
  watch(author);
  for (const path of [
    '/',
    '/ideias',
    '/ideias/nova',
    `/ideias/${draft}`,
    `/ideias/${draft}/editar`,
    `/ideias/${published}`,
    '/minhas-ideias',
    '/sem-permissao',
  ]) {
    await open(author, path);
  }
  await author.context().close();

  const lab = await (await browser.newContext()).newPage();
  await signIn(lab, 'lab1');
  watch(lab);
  for (const path of [`/ideias/${published}`, '/painel', '/perfis']) {
    await open(lab, path);
  }
  await lab.context().close();

  expect(outside).toEqual([]);
});

/** Contrast between two `#rrggbb` colors, by the WCAG formula. */
function contrast(first: string, second: string): number {
  const luminance = (color: string): number => {
    const [red, green, blue] = [1, 3, 5].map((start) => {
      const channel = parseInt(color.slice(start, start + 2), 16) / 255;
      return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
  };
  const [darker, lighter] = [luminance(first), luminance(second)].sort((a, b) => a - b);
  return (lighter + 0.05) / (darker + 0.05);
}

test('the colors of the theme reach the minimum contrast (FR-221, FR-222)', async ({ page }) => {
  await open(page, '/');
  const color = async (name: string): Promise<string> => {
    if (name === 'white') {
      return '#ffffff';
    }
    const value = await page.evaluate(
      (variable) => getComputedStyle(document.documentElement).getPropertyValue(variable).trim(),
      `--color-${name}`,
    );
    expect(value, `--color-${name}`).toMatch(/^#[0-9a-f]{6}$/);
    return value;
  };

  // The pairs of R203: 4.5:1 for texts, 3:1 for borders and symbols. The current item of the menu
  // is left out: its background only reinforces the white underline (D-04).
  const pairs: [string, string, number][] = [
    ['ink', 'white', 4.5],
    ['ink-soft', 'surface', 4.5],
    ['white', 'brand', 4.5],
    ['on-accent', 'accent', 4.5],
    ['on-warn', 'warn', 4.5],
    ['white', 'success', 4.5],
    ['danger', 'white', 4.5],
    ['star', 'surface', 3],
    ['line', 'surface', 3],
    ['line', 'aside', 3],
    ['line', 'white', 3],
    ['brand-mid', 'track', 3],
  ];
  for (const [front, back, minimum] of pairs) {
    const ratio = contrast(await color(front), await color(back));
    expect.soft(ratio, `${front} on ${back}`).toBeGreaterThanOrEqual(minimum);
  }

  // The focus is a double ring: on each background, one of the two colors is enough.
  const ring = [await color('focus'), await color('focus-ring')];
  for (const back of ['white', 'surface', 'aside', 'brand']) {
    const background = await color(back);
    const best = Math.max(...ring.map((part) => contrast(part, background)));
    expect.soft(best, `focus on ${back}`).toBeGreaterThanOrEqual(3);
  }
});
