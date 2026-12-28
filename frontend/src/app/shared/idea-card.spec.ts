import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { ideaSummary, textOf } from '../../testing/ideas';
import { IdeaSummary } from '../core/api.types';
import { IdeaCard } from './idea-card';

describe('IdeaCard (R209)', () => {
  async function render(idea: Partial<IdeaSummary>, options: Record<string, unknown> = {}) {
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    const fixture = TestBed.createComponent(IdeaCard);
    const summary = ideaSummary({
      status: 'IN_REVIEW',
      published_at: '2026-12-18T15:00:00Z',
      ...idea,
    });
    fixture.componentRef.setInput('idea', summary);
    for (const [name, value] of Object.entries(options)) {
      fixture.componentRef.setInput(name, value);
    }
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  it('has a single link, named only by the title, that covers the card (D-15)', async () => {
    const page = await render({ id: 'abc', title: 'Painel de filas' });
    const controls = page.querySelectorAll('a, button, [tabindex]');
    expect(controls).toHaveLength(1);
    expect(controls[0].textContent!.trim()).toBe('Painel de filas');
    expect(controls[0].getAttribute('href')).toBe('/ideias/abc');
    expect(controls[0].hasAttribute('aria-label')).toBe(false);
    // The area itself is measured by e2e/layout.spec.ts: there is no layout here.
    expect(controls[0].className).toMatch(/after:absolute/);
    expect(controls[0].className).toMatch(/after:inset-0/);
  });

  it('has the title in the level that the screen needs', async () => {
    expect((await render({})).querySelector('h2 > a')).not.toBeNull();
    TestBed.resetTestingModule();
    const page = await render({}, { headingLevel: 3 });
    expect(page.querySelector('h3 > a')).not.toBeNull();
    expect(page.querySelector('h2')).toBeNull();
  });

  it('has no list, which would be counted among those of the screen', async () => {
    const page = await render({ average: 4.7, vote_count: 132 });
    expect(page.querySelector('ul, ol, li, [role=list], [role=listitem]')).toBeNull();
  });

  it('shows the status, the date, the score and the votes', async () => {
    const page = await render({ average: 4.7, vote_count: 1202 });
    expect(page.querySelector('app-status-badge')!.textContent!.trim()).toBe('Em avaliação');
    expect(textOf(page)).toContain('Publicada em 18/12/2026');
    expect(textOf(page)).toContain('Nota 4,7 de 5');
    expect(textOf(page)).toContain('1.202 votos');
    expect(page.querySelector('app-stars')).not.toBeNull();
  });

  it('has no stars without an average, nor a date before being published', async () => {
    const page = await render({ published_at: null });
    expect(textOf(page)).toContain('Sem avaliações');
    expect(page.querySelector('app-stars')).toBeNull();
    expect(textOf(page)).not.toContain('Publicada em');
  });

  describe('author (D-17, FR-228)', () => {
    const author = { id: 'u1', name: 'Servidora Exemplo' } as IdeaSummary['author'];

    it('is shown when the API sends it and the screen asks for it', async () => {
      const page = await render({ author }, { showAuthor: true });
      expect(textOf(page)).toContain('Autor: Servidora Exemplo');
    });

    it('is not shown when the screen does not ask', async () => {
      expect((await render({ author })).innerHTML).not.toMatch(/Autor|Servidora Exemplo/);
    });

    it('is not mentioned, not even in hidden text, when the API does not send it', async () => {
      const page = await render({ author: null }, { showAuthor: true });
      expect(page.innerHTML).not.toMatch(/autor/i);
    });
  });

  it('tells a hidden idea, and only that one (D-18)', async () => {
    expect(textOf(await render({ is_hidden: true }))).toContain('Ocultada pela moderação');
    TestBed.resetTestingModule();
    expect(textOf(await render({}))).not.toContain('Ocultada');
  });

  describe('step of the life cycle (D-67, D-68)', () => {
    it('is shown when the screen asks for it, before the score', async () => {
      const page = await render({ status: 'PRIORITIZED' }, { showProgress: true });
      expect(textOf(page)).toMatch(/Painel de filas.*Etapa 4 de 6.*Sem avaliações/);
    });

    it('is not shown when the screen does not ask', async () => {
      expect(textOf(await render({ status: 'PRIORITIZED' }))).not.toContain('Etapa');
    });

    it('is not shown for an archived idea', async () => {
      const page = await render({ status: 'ARCHIVED' }, { showProgress: true });
      expect(textOf(page)).toContain('Arquivada');
      expect(textOf(page)).not.toContain('Etapa');
    });
  });

  it('does not cut a title of 150 characters without spaces', async () => {
    const link = (await render({ title: 'W'.repeat(150) })).querySelector('a')!;
    expect(link.textContent!.trim()).toBe('W'.repeat(150));
    expect(link.closest('.wrap-anywhere')).not.toBeNull();
    expect(link.className).not.toMatch(/truncate|line-clamp|overflow-hidden|nowrap/);
  });
});
