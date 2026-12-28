import { expect, test, type Locator, type Page } from '@playwright/test';

import { signIn } from './support/session';

// The journeys with the keyboard only, at the width of a phone (spec 002, SC-204).

const PHONE = { width: 320, height: 720 };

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
