import AxeBuilder from '@axe-core/playwright';
import { expect, type Page } from '@playwright/test';

// Rules used for the eMAG / WCAG checks; tests tagged @a11y call this on every screen they visit.
const WCAG_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'];

export async function expectNoA11yViolations(page: Page): Promise<void> {
  const results = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  expect(results.violations, JSON.stringify(results.violations, null, 2)).toEqual([]);
}
