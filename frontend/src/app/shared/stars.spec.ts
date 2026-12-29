import { TestBed } from '@angular/core/testing';

import { Stars } from './stars';

describe('Stars', () => {
  async function render(average: number) {
    const fixture = TestBed.createComponent(Stars);
    fixture.componentRef.setInput('average', average);
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  it('is hidden from the screen reader, which hears the number beside it', async () => {
    const page = await render(4.7);
    const hidden = page.querySelector('[aria-hidden=true]')!;
    expect(hidden.textContent!.trim()).toBe(page.textContent!.trim());
  });

  it('tells full from empty by the shape, not only by the color (D-26, FR-223)', async () => {
    const text = (await render(3)).textContent!.replace(/\s/g, '');
    expect(text).toContain('☆☆☆☆☆');
    expect(text).toContain('★★★★★');
  });

  it.each([
    [0, '0%'],
    [2.5, '50%'],
    [5, '100%'],
  ])('uncovers the full stars up to the average %s', async (average, width) => {
    const page = await render(average);
    const full = [...page.querySelectorAll<HTMLElement>('span')].find(
      (item) => item.textContent!.trim() === '★★★★★',
    )!;
    expect(full.style.width).toBe(width);
    expect(full.classList).toContain('overflow-hidden');
  });
});
