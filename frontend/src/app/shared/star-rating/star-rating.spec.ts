import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';

import { textOf } from '../../../testing/ideas';
import { StarRating } from './star-rating';

@Component({
  imports: [StarRating],
  template: `<app-star-rating
    [value]="value()"
    [disabled]="disabled()"
    (rated)="sent.push($event)"
  />`,
})
class Host {
  readonly value = signal<number | null>(null);
  readonly disabled = signal(false);
  readonly sent: number[] = [];
}

describe('StarRating', () => {
  async function render() {
    const fixture = TestBed.createComponent(Host);
    await fixture.whenStable();
    const page = fixture.nativeElement as HTMLElement;
    const radios = () => [...page.querySelectorAll<HTMLInputElement>('input[type=radio]')];
    return { fixture, page, radios, host: fixture.componentInstance };
  }

  it('is a named radiogroup of five native radios, with the same name', async () => {
    const { page, radios } = await render();
    const group = page.querySelector('[role=radiogroup]')!;
    expect(textOf(page.querySelector(`#${group.getAttribute('aria-labelledby')}`)!)).toBe(
      'Sua nota',
    );
    expect(radios().length).toBe(5);
    expect(new Set(radios().map((radio) => radio.name)).size).toBe(1);
    expect(textOf(page)).toContain('1 estrela');
    expect(textOf(page)).toContain('5 estrelas');
  });

  it('sends the vote with one click', async () => {
    const { radios, host } = await render();
    radios()[3].click();
    expect(host.sent).toEqual([4]);
  });

  it('sends the vote by keyboard, as the native radio group does', async () => {
    const { radios, host } = await render();
    radios()[1].focus();
    radios()[1].dispatchEvent(new Event('change'));
    expect(host.sent).toEqual([2]);
  });

  it('shows the current vote as selected, and filled stars up to it', async () => {
    const { fixture, page, radios, host } = await render();
    host.value.set(3);
    await fixture.whenStable();
    expect(radios().map((radio) => radio.checked)).toEqual([false, false, true, false, false]);
    const glyphs = [...page.querySelectorAll('[aria-hidden=true]')]
      .map((glyph) => glyph.textContent)
      .join('');
    expect(glyphs).toBe('★★★☆☆');
  });

  it('does nothing while disabled', async () => {
    const { fixture, radios, host } = await render();
    host.disabled.set(true);
    await fixture.whenStable();
    expect(radios().every((radio) => radio.disabled)).toBe(true);
    radios()[0].click();
    expect(host.sent).toEqual([]);
  });

  it('gives each group its own name', async () => {
    const first = await render();
    const second = await render();
    expect(first.radios()[0].name).not.toBe(second.radios()[0].name);
  });
});
