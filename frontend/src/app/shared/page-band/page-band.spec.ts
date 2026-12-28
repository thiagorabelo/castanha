import { Component, signal, viewChild } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { textOf } from '../../../testing/ideas';
import { Crumb, PageBand } from './page-band';

@Component({
  imports: [PageBand],
  template: `
    <app-page-band [heading]="title()" [path]="path()" [current]="current()">
      <a class="button" href="/ideias/nova">Cadastrar ideia</a>
    </app-page-band>
  `,
})
class Host {
  readonly title = signal('Painel de filas');
  readonly path = signal<Crumb[]>([{ label: 'Catálogo', url: '/ideias' }]);
  readonly current = signal('Ideia');
  readonly band = viewChild.required(PageBand);
}

describe('PageBand (FR-208)', () => {
  async function render() {
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    const fixture = TestBed.createComponent(Host);
    document.body.appendChild(fixture.nativeElement); // focus needs a node in the document
    onTestFinished(() => fixture.nativeElement.remove());
    await fixture.whenStable();
    return { fixture, host: fixture.componentInstance, page: fixture.nativeElement as HTMLElement };
  }

  it('has a single title, which receives the focus only by code', async () => {
    const { host, page } = await render();
    expect(page.querySelectorAll('h1')).toHaveLength(1);
    const title = page.querySelector('h1')!;
    expect(title.textContent).toBe('Painel de filas');
    expect(title.tabIndex).toBe(-1);
    host.band().focusTitle();
    expect(document.activeElement).toBe(title);
  });

  it('tells the path from "Início" to the current screen, which is not a link', async () => {
    const { page } = await render();
    const path = page.querySelector<HTMLElement>('nav[aria-label="Você está em"]')!;
    expect(textOf(path)).toBe('Início / Catálogo / Ideia');
    expect([...path.querySelectorAll('a')].map((link) => link.getAttribute('href'))).toEqual([
      '/',
      '/ideias',
    ]);
    const current = path.querySelectorAll('[aria-current]');
    expect(current).toHaveLength(1);
    expect(current[0].getAttribute('aria-current')).toBe('page');
    expect(current[0].textContent).toBe('Ideia');
    expect(current[0].matches('a, a *')).toBe(false);
  });

  it('has no list, which would be counted among those of the screen (R204)', async () => {
    const { page } = await render();
    expect(page.querySelector('ul, ol, li, [role=list]')).toBeNull();
  });

  it('starts at "Início" when there is nothing in between', async () => {
    const { fixture, host, page } = await render();
    host.path.set([]);
    host.current.set('Perfis');
    await fixture.whenStable();
    expect(textOf(page.querySelector('nav')!)).toBe('Início / Perfis');
  });

  it('receives the action as content, after the title', async () => {
    const { page } = await render();
    const action = page.querySelector('a.button')!;
    expect(action.textContent).toBe('Cadastrar ideia');
    const order = page.querySelector('h1')!.compareDocumentPosition(action);
    expect(order & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('does not cut a title of 150 characters without spaces', async () => {
    const { fixture, host, page } = await render();
    host.title.set('W'.repeat(150));
    await fixture.whenStable();
    const title = page.querySelector('h1')!;
    expect(title.textContent).toBe('W'.repeat(150));
    // The width itself is measured by e2e/layout.spec.ts: there is no layout here.
    expect(title.classList).toContain('wrap-anywhere');
    expect(title.className).not.toMatch(/truncate|line-clamp|overflow-hidden|nowrap/);
  });
});
