import { TestBed } from '@angular/core/testing';

import { Meter } from './meter';

describe('Meter', () => {
  async function render(value: number, max: number) {
    const fixture = TestBed.createComponent(Meter);
    fixture.componentRef.setInput('value', value);
    fixture.componentRef.setInput('max', max);
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  it('is only the drawing: no text, and hidden from the screen reader', async () => {
    const page = await render(4, 5);
    expect(page.getAttribute('aria-hidden')).toBe('true');
    expect(page.textContent!.trim()).toBe('');
  });

  it.each([
    [0, 5, '0%'],
    [4, 5, '80%'],
    [5, 5, '100%'],
    [3, 12, '25%'],
    [0, 0, '0%'],
    [2, 0, '0%'],
  ])('%s of %s fills %s', async (value, max, width) => {
    const bar = (await render(value, max)).querySelector<HTMLElement>('[data-bar]')!;
    expect(bar.style.width).toBe(width);
  });
});
