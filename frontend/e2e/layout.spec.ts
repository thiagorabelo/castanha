import { expect, test, type Browser, type Page } from '@playwright/test';

import { expectNoA11yViolations } from './a11y';
import { api, attachImage, signIn } from './support/session';

// What every screen shares: letter, colors, top, scrolling and no request to other addresses
// (spec 002).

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

// Stage E1: the same top on every screen.

const PHONE = { width: 320, height: 720 };
const COMPUTER = { width: 1280, height: 720 };

/** A published idea of servidor1 and a draft of the person signed in on the page. */
async function ideasFor(page: Page, browser: Browser): Promise<{ draft: string; idea: string }> {
  const data = { title: `Ideia do topo ${Date.now()}`, description: 'Para conferir o topo.' };
  const draft = (await (await api(page, 'POST', '/ideas', data)).json()).id;
  const author = await (await browser.newContext()).newPage();
  await signIn(author, 'servidor1');
  const idea = (await (await api(author, 'POST', '/ideas', data)).json()).id;
  await api(author, 'POST', `/ideas/${idea}/publish`);
  await author.context().close();
  return { draft, idea };
}

test.describe('top of the screens', () => {
  test('the header and the band start at the same place everywhere (SC-202)', async ({
    page,
    browser,
  }) => {
    await signIn(page, 'lab1');
    const { draft, idea } = await ideasFor(page, browser);
    const screens = [
      '/ideias',
      '/ideias/nova',
      `/ideias/${idea}`,
      `/ideias/${draft}`,
      `/ideias/${draft}/editar`,
      '/minhas-ideias',
      '/painel',
      '/perfis',
      '/privacidade',
      '/sair',
      '/acesso-recusado?motivo=dominio',
      '/sem-permissao',
      '/pagina-que-nao-existe',
    ];
    for (const size of [COMPUTER, PHONE]) {
      await page.setViewportSize(size);
      const tops: Record<string, unknown> = {};
      for (const path of screens) {
        await open(page, path);
        tops[path] = await page.evaluate(() => {
          const place = (element: Element) => {
            const { x, y, width, height } = element.getBoundingClientRect();
            return { x, y, width, height };
          };
          const band = place(document.querySelector('app-page-band')!);
          return {
            header: place(document.querySelector('header')!),
            controls: [...document.querySelectorAll('header a, header button')].map(place),
            band: { x: band.x, y: band.y, width: band.width }, // a long title makes it taller
          };
        });
      }
      for (const path of screens) {
        expect(tops[path], `${path} at ${size.width} px`).toEqual(tops['/ideias']);
      }
    }
  });

  test('there is only one menu when the window is enlarged with it open', async ({ page }) => {
    await signIn(page, 'servidor1');
    const menu = page.getByRole('navigation', { name: 'Principal' });
    const button = page.getByRole('button', { name: 'Menu' });
    await expect(button).toBeHidden();
    await page.setViewportSize(PHONE);
    await expect(menu).toBeHidden();
    const closed = await button.boundingBox();
    await button.click();
    await expect(menu).toBeVisible();
    expect(await button.boundingBox()).toEqual(closed); // it opens below, without moving the button
    await expect(button).toHaveAttribute('aria-expanded', 'true');
    await expectNoA11yViolations(page); // with the menu open, touch area included

    await page.setViewportSize(COMPUTER);
    await expect(button).toBeHidden();
    await expect(menu).toHaveCount(1);
    await expect(menu).toBeVisible();
    await expect(page.getByRole('link', { name: 'Sair', exact: true })).toHaveCount(1);
  });

  test('a visitor sees "Entrar" and no "Menu" on the phone', async ({ page }) => {
    await page.setViewportSize(PHONE);
    for (const path of PUBLIC_SCREENS) {
      await open(page, path);
      const header = page.getByRole('banner');
      await expect(header.getByRole('link', { name: 'Entrar' })).toBeInViewport();
      await expect(header.getByRole('button')).toHaveCount(0);
    }
  });

  test('the footer is at the end of the window on short screens (FR-211)', async ({ page }) => {
    for (const width of [1280, 320]) {
      await page.setViewportSize({ width, height: 1400 });
      for (const path of ['/sair', '/pagina-que-nao-existe']) {
        await open(page, path);
        const footer = (await page.getByRole('contentinfo').boundingBox())!;
        expect(footer.y + footer.height, `${path} at ${width} px`).toBeCloseTo(1400, 0);
      }
    }
  });

  for (const [kind, name] of [
    [
      'of many words',
      'Maria Aparecida dos Santos Albuquerque Cavalcante de Vasconcelos e Silva Neto',
    ],
    ['of a single word', 'W'.repeat(120)],
  ]) {
    test(`a long name ${kind} breaks without covering anything`, async ({ page }) => {
      await signIn(page, 'servidor1');
      await page.route('**/api/v1/me', async (route) => {
        const response = await route.fetch();
        await route.fulfill({ response, json: { ...(await response.json()), name, is_lab: true } });
      });
      await open(page, '/ideias');
      for (const size of [COMPUTER, PHONE]) {
        await page.setViewportSize(size);
        if (size === PHONE) {
          await page.getByRole('button', { name: 'Menu' }).click();
        }
        await expect(page.getByRole('banner').getByText(name)).toBeVisible();
        const problems = await page.evaluate((text) => {
          const header = document.querySelector('header')!;
          const parts = [...header.querySelectorAll('a, button, span')].filter(
            (part) =>
              part.checkVisibility() && (part.tagName !== 'SPAN' || part.textContent === text),
          );
          const found: string[] = [];
          parts.forEach((part, index) => {
            const box = part.getBoundingClientRect();
            if (part.scrollWidth > part.clientWidth + 1 && part.clientWidth > 0) {
              found.push(`${part.textContent} is cut`);
            }
            if (box.left < 0 || box.right > document.documentElement.clientWidth + 0.5) {
              found.push(`${part.textContent} is out of the window`);
            }
            for (const other of parts.slice(index + 1)) {
              const next = other.getBoundingClientRect();
              const apart =
                box.right <= next.left + 0.5 ||
                next.right <= box.left + 0.5 ||
                box.bottom <= next.top + 0.5 ||
                next.bottom <= box.top + 0.5;
              if (!apart) {
                found.push(`${part.textContent} covers ${other.textContent}`);
              }
            }
          });
          return found;
        }, name);
        expect(problems, `${size.width} px`).toEqual([]);
      }
    });
  }

  test('a title without spaces breaks inside the band', async ({ page }) => {
    await signIn(page, 'servidor1');
    const data = { title: 'Título comum', description: 'Texto.' };
    const { id } = await (await api(page, 'POST', '/ideas', data)).json();
    const title = 'W'.repeat(150);
    await page.route(`**/api/v1/ideas/${id}`, async (route) => {
      const response = await route.fetch();
      await route.fulfill({ response, json: { ...(await response.json()), title } });
    });
    await open(page, `/ideias/${id}`);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(title);
    for (const size of [COMPUTER, PHONE]) {
      await page.setViewportSize(size);
      const extra = await page.evaluate(() => {
        const heading = document.querySelector('h1')!;
        const root = document.documentElement;
        return [heading.scrollWidth - heading.clientWidth, root.scrollWidth - root.clientWidth];
      });
      expect(Math.max(...extra), `${size.width} px`).toBeLessThanOrEqual(0);
    }
    await api(page, 'DELETE', `/ideas/${id}`);
  });
});

test('the whole card is clickable, and its texts break inside it (D-15)', async ({ page }) => {
  await signIn(page, 'servidor1');
  const idea = {
    id: 'cartao-1',
    title: 'W'.repeat(150),
    status: 'IN_EXECUTION',
    published_at: '2026-12-18T15:00:00Z',
    average: 4.7,
    vote_count: 1202,
    author: { name: 'W'.repeat(150) },
    is_hidden: true,
  };
  await page.route(/\/api\/v1\/ideas\?/, (route) =>
    route.fulfill({ json: { items: [idea, { ...idea, id: 'cartao-2' }], count: 45 } }),
  );
  for (const size of [COMPUTER, PHONE]) {
    await page.setViewportSize(size);
    await open(page, '/ideias?pagina=2');
    await expectNoA11yViolations(page);
    const card = page.getByRole('main').getByRole('listitem').first();
    const { width, height } = (await card.boundingBox())!;
    const overflow = await card.evaluate((element) => element.scrollWidth - element.clientWidth);
    expect(overflow, `${size.width} px`).toBeLessThanOrEqual(0);
    // The corner farthest from the title.
    await card.click({ position: { x: width - 8, y: height - 8 } });
    await expect(page).toHaveURL('/ideias/cartao-1');
  }
});

test.describe('page of the idea (R206)', () => {
  /** A published idea of servidor1 with an image, open for servidor2, who may vote. */
  async function openIdea(page: Page, browser: Browser): Promise<void> {
    const author = await (await browser.newContext()).newPage();
    await signIn(author, 'servidor1');
    const data = {
      title: `Ideia com imagem ${Date.now()}`,
      description: 'Um texto da ideia.\n'.repeat(4),
    };
    const { id } = await (await api(author, 'POST', '/ideas', data)).json();
    await attachImage(author, id, 'planta.png');
    await api(author, 'POST', `/ideas/${id}/publish`);
    await author.context().close();
    await signIn(page, 'servidor2', `/ideias/${id}`);
    await expect(page.getByRole('radio')).toHaveCount(5);
    await page.waitForLoadState('networkidle');
  }

  const placeOf = async (page: Page, selector: string) =>
    (await page.locator(selector).boundingBox())!;

  test('the voting is on the left of the description and, on the phone, right after it', async ({
    page,
    browser,
  }) => {
    await openIdea(page, browser);
    const main = page.getByRole('main');

    let voting = await placeOf(page, 'app-vote-panel');
    let description = await placeOf(page, '[data-description]');
    let attachments = await placeOf(page, 'app-attachments');
    const band = await placeOf(page, 'app-page-band');
    expect(voting.x + voting.width).toBeLessThan(description.x);
    expect(voting.y).toBeLessThanOrEqual(band.y + band.height); // it goes up over the band
    expect(attachments.x).toBe(description.x);
    // A voting taller than the description opens no gap before the attachments.
    expect(voting.height).toBeGreaterThan(description.height);
    expect(attachments.y - (description.y + description.height)).toBeLessThan(60);

    // Tab goes from the path to the voting, and from it to the attachments.
    await main.getByRole('link', { name: 'Catálogo' }).focus();
    await page.keyboard.press('Tab');
    await expect(main.getByRole('radio').first()).toBeFocused();
    await page.keyboard.press('Tab');
    await expect(main.getByRole('button', { name: /^Abrir a imagem/ })).toBeFocused();

    await page.setViewportSize(PHONE);
    voting = await placeOf(page, 'app-vote-panel');
    description = await placeOf(page, '[data-description]');
    attachments = await placeOf(page, 'app-attachments');
    expect(voting.x).toBe(description.x);
    expect(voting.y).toBeGreaterThanOrEqual(description.y + description.height);
    expect(attachments.y).toBeGreaterThanOrEqual(voting.y + voting.height);
  });

  test('an image opens whole in a dialog, without being downloaded @a11y', async ({
    page,
    browser,
  }) => {
    await openIdea(page, browser);
    let downloads = 0;
    page.on('download', () => downloads++);
    await page.getByRole('button', { name: /^Abrir a imagem anexo-/ }).click();
    const dialog = page.getByRole('dialog', { name: /^anexo-.*\.png$/ });
    const image = dialog.getByRole('img', { name: /^Imagem anexada: anexo-/ });
    await expect(image).toBeVisible();
    await expect
      .poll(() => image.evaluate((element: HTMLImageElement) => element.naturalWidth))
      .toBeGreaterThan(0);
    await expect(dialog.getByRole('link', { name: /^Baixar/ })).toBeVisible();
    await expectNoA11yViolations(page);
    await dialog.getByRole('button', { name: 'Fechar' }).click();
    await expect(dialog).toHaveCount(0);
    expect(downloads).toBe(0);
  });

  test('a video the browser cannot play says so and keeps "Baixar"', async ({ page, browser }) => {
    // The answer of the API is changed: no video file is kept in the repository.
    await page.route(/\/api\/v1\/ideas\/[0-9a-f-]{36}$/, async (route) => {
      const response = await route.fetch();
      const idea = await response.json();
      const video = { name: 'anexo-1.mov', kind: 'VIDEO', mime_type: 'video/quicktime' };
      const attachments = idea.attachments.map((item: object) => ({ ...item, ...video }));
      await route.fulfill({ response, json: { ...idea, attachments } });
    });
    await openIdea(page, browser);
    await page.getByRole('button', { name: 'Abrir o vídeo anexo-1.mov' }).click();
    const dialog = page.getByRole('dialog', { name: 'anexo-1.mov' });
    await expect(dialog.getByRole('alert')).toContainText('não conseguiu mostrar este arquivo');
    await expect(dialog.getByRole('link', { name: 'Baixar anexo-1.mov' })).toBeVisible();
  });
});

test('each screen opens at the top, and "back" resumes the list (D-93)', async ({ page }) => {
  await signIn(page, 'servidor1');
  const data = { title: `Ideia da rolagem ${Date.now()}`, description: 'Texto.\n'.repeat(60) };
  const detail = await (await api(page, 'POST', '/ideas', data)).json();
  await api(page, 'DELETE', `/ideas/${detail.id}`);

  // A full page of the catalog that arrives well after the navigation, as on a slow network.
  const items = Array.from({ length: 20 }, (_, index) => ({
    id: `rolagem-${index}`,
    title: `Ideia ${index} da lista`,
    status: 'IN_REVIEW',
    published_at: '2026-12-18T15:00:00Z',
    average: null,
    vote_count: 0,
    author: null,
    is_hidden: false,
  }));
  await page.route(/\/api\/v1\/ideas\?/, async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 600));
    await route.fulfill({ json: { items, count: items.length } });
  });
  await page.route(/\/api\/v1\/ideas\/rolagem-\d+$/, (route) =>
    route.fulfill({ json: { ...detail, ...items[15] } }),
  );

  const scrolled = () => page.evaluate(() => Math.round(scrollY));
  for (const size of [COMPUTER, PHONE]) {
    await page.setViewportSize(size);
    await page.goto('/ideias');
    const link = page.getByRole('link', { name: 'Ideia 15 da lista' });
    await link.scrollIntoViewIfNeeded();
    const before = await scrolled();
    expect(before).toBeGreaterThan(200);

    await link.click();
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Ideia 15 da lista');
    await expect.poll(scrolled).toBe(0);
    await expect(page.getByRole('banner')).toBeInViewport();

    await page.goBack();
    await expect(link).toBeVisible();
    await expect.poll(scrolled, `back at ${size.width} px`).toBe(before);

    // Whoever moves on their own is not pulled back.
    await page.mouse.wheel(0, -100);
    await expect.poll(scrolled).toBe(before - 100);
  }
});
