import AxeBuilder from '@axe-core/playwright';
import { expect, type Page } from '@playwright/test';

// Rules used for the eMAG / WCAG checks; tests tagged @a11y call this on every screen they visit.
const WCAG_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'];

const DESKTOP = 1280;
const PHONE = 320;
/** 640 px is the same as 1280 px enlarged to 200% (FR-224). */
const WIDTHS = [PHONE, 640, 768, DESKTOP];
/** Minimum touch area on the phone, in pixels (FR-225). */
const TOUCH = 44;

async function expectAxe(page: Page): Promise<void> {
  const results = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  expect(results.violations, JSON.stringify(results.violations, null, 2)).toEqual([]);
}

async function resize(page: Page, width: number): Promise<void> {
  await page.setViewportSize({ width, height: 720 });
}

async function pageOverflow(page: Page): Promise<number> {
  return page.evaluate(() => {
    const root = document.documentElement;
    return Math.max(root.scrollWidth, document.body.scrollWidth) - root.clientWidth;
  });
}

/** The controls smaller than the touch area, inside or outside `<main>`. */
async function smallTargets(page: Page): Promise<{ inMain: string[]; around: string[] }> {
  return page.evaluate((minimum) => {
    /** A link with words of the same sentence around it does not count (WCAG 2.5.5, inline). */
    const isInText = (element: Element): boolean => {
      if (element.tagName !== 'A' || getComputedStyle(element).display !== 'inline') {
        return false;
      }
      let block = element.parentElement!;
      while (getComputedStyle(block).display === 'inline') {
        block = block.parentElement!;
      }
      const copy = block.cloneNode(true) as Element;
      copy.querySelectorAll('a, button').forEach((control) => control.remove());
      return /\p{L}/u.test(copy.textContent ?? '');
    };
    const fits = (element: Element): boolean => {
      const { width, height } = element.getBoundingClientRect();
      return width >= minimum - 0.01 && height >= minimum - 0.01;
    };

    const inMain: string[] = [];
    const around: string[] = [];
    const controls = 'a[href], button, input:not([type=hidden]), select, textarea, summary';
    for (const element of document.querySelectorAll(controls)) {
      const box = element.getBoundingClientRect();
      const outOfSight = box.bottom + scrollY <= 0 || box.right + scrollX <= 0; // the skip link
      if (!element.checkVisibility({ visibilityProperty: true }) || outOfSight) {
        continue;
      }
      // The label of a radio button or checkbox is touched too, and is all there is when the
      // control itself is visually hidden.
      const choice = element instanceof HTMLInputElement && /radio|checkbox/.test(element.type);
      const targets = [element, ...(choice ? (element.labels ?? []) : [])];
      if (targets.some(fits) || isInText(element)) {
        continue;
      }
      const name = (element.getAttribute('aria-label') ?? element.textContent ?? '').trim();
      const size = `${Math.round(box.width)}x${Math.round(box.height)}`;
      const found = `<${element.tagName.toLowerCase()}> "${name || element.id}" ${size}`;
      (element.closest('main') ? inMain : around).push(found);
    }
    return { inMain, around };
  }, TOUCH);
}

/**
 * Checks the open screen: axe on the computer and on the phone, no horizontal scrolling and the
 * touch area (R210, SC-203, SC-206). The emergency panel is out of the redesign: only axe.
 */
export async function expectNoA11yViolations(page: Page): Promise<void> {
  await expectAxe(page);
  const { pathname } = new URL(page.url());
  if (pathname.startsWith('/admin')) {
    return;
  }

  const original = page.viewportSize()!;
  try {
    for (const width of WIDTHS) {
      await resize(page, width);
      expect(await pageOverflow(page), `${pathname}: scrolls at ${width} px`).toBeLessThanOrEqual(
        0,
      );
    }
    await resize(page, PHONE);
    const small = await smallTargets(page);
    expect(small.inMain, `${pathname}: touch area`).toEqual([]);
    expect(small.around, `${pathname}: touch area around the content`).toEqual([]);
    await expectAxe(page);
  } finally {
    await page.setViewportSize(original);
  }
}
