import { Type } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { ideaSummary, nextRequest, textOf } from '../../../testing/ideas';
import { httpProviders } from '../../../testing/session';
import { IdeaStatus, IdeaSummary } from '../../core/api.types';
import { MyIdeas } from './my-ideas';

const LABELS: [IdeaStatus, string][] = [
  ['DRAFT', 'Rascunho'],
  ['IN_REVIEW', 'Em avaliação'],
  ['REVIEW_CLOSED', 'Avaliação encerrada'],
  ['SENT_TO_MANAGEMENT', 'Levada à gestão'],
  ['PRIORITIZED', 'Priorizada'],
  ['IN_EXECUTION', 'Em execução'],
  ['IMPLEMENTED', 'Implantada'],
  ['ARCHIVED', 'Arquivada'],
];

describe('lists of ideas', () => {
  async function render(component: Type<unknown>, path: string, answer: object) {
    TestBed.configureTestingModule({ providers: [...httpProviders, provideRouter([])] });
    const fixture = TestBed.createComponent(component);
    fixture.detectChanges();
    (await nextRequest('GET', path)).flush(answer);
    const page = fixture.nativeElement as HTMLElement;
    await vi.waitFor(() => expect(textOf(page)).not.toContain('Carregando'));
    return page;
  }

  const mine = '/ideas/mine?limit=100';

  it('shows my ideas in every status, including drafts and hidden ones', async () => {
    const items = LABELS.map(([status], index) =>
      ideaSummary({ id: `i${index}`, status, title: `Ideia ${index}`, is_hidden: index === 2 }),
    );
    const page = await render(MyIdeas, mine, { items, count: items.length });
    const rows = [...page.querySelectorAll<HTMLElement>('li')];
    expect(rows.length).toBe(LABELS.length);
    rows.forEach((row, index) => {
      expect(textOf(row)).toContain(LABELS[index][1]);
      expect(row.querySelector('a')!.getAttribute('href')).toBe(`/ideias/i${index}`);
      expect(textOf(row).includes('Ocultada pela moderação')).toBe(index === 2);
    });
  });

  it('invites to register the first idea', async () => {
    const page = await render(MyIdeas, mine, { items: [], count: 0 });
    expect(textOf(page)).toContain('Você ainda não cadastrou nenhuma ideia');
    expect(page.querySelector('a[href="/ideias/nova"]')).not.toBeNull();
  });

  it('explains a failure', async () => {
    TestBed.configureTestingModule({ providers: [...httpProviders, provideRouter([])] });
    const fixture = TestBed.createComponent(MyIdeas);
    fixture.detectChanges();
    (await nextRequest('GET', mine)).flush({}, { status: 500, statusText: '' });
    const page = fixture.nativeElement as HTMLElement;
    await vi.waitFor(() => expect(page.querySelector('[role=alert]')).not.toBeNull());
  });

  describe('drafts and published ideas (D-45)', () => {
    const draft = (id: string, title: string) => ideaSummary({ id, title });
    const published = (id: string, overrides: Partial<IdeaSummary> = {}) =>
      ideaSummary({
        id,
        title: `Publicada ${id}`,
        status: 'IN_REVIEW',
        published_at: '2026-12-18T15:00:00Z',
        ...overrides,
      });
    const show = (items: IdeaSummary[], count = items.length) =>
      render(MyIdeas, mine, { items, count });
    const headings = (page: HTMLElement) => [...page.querySelectorAll('h2')].map(textOf);
    const section = (page: HTMLElement, name: string) =>
      [...page.querySelectorAll<HTMLElement>('section')].find(
        (item) => textOf(item.querySelector('h2')!) === name,
      )!;
    const titles = (area: HTMLElement) =>
      [...area.querySelectorAll<HTMLElement>('li h3')].map(textOf);

    it('are in two sections, drafts first, each in the order of the API', async () => {
      const page = await show([
        published('p1'),
        draft('d1', 'Rascunho um'),
        published('p2', { status: 'ARCHIVED' }),
        draft('d2', 'Rascunho dois'),
      ]);
      expect(headings(page)).toEqual(['Rascunhos', 'Publicadas']);
      expect(titles(section(page, 'Rascunhos'))).toEqual(['Rascunho um', 'Rascunho dois']);
      expect(titles(section(page, 'Publicadas'))).toEqual(['Publicada p1', 'Publicada p2']);
    });

    it('a section without ideas does not appear (D-84)', async () => {
      expect(headings(await show([draft('d1', 'Rascunho um')]))).toEqual(['Rascunhos']);
      TestBed.resetTestingModule();
      expect(headings(await show([published('p1')]))).toEqual(['Publicadas']);
      TestBed.resetTestingModule();
      expect(headings(await show([]))).toEqual([]);
    });

    it('never mention the author, who is always the same person (D-46)', async () => {
      const author = { id: 'u1', name: 'Servidora Exemplo' };
      const page = await show([
        { ...draft('d1', 'Rascunho um'), author },
        published('p1', { author }),
      ]);
      expect(page.innerHTML).not.toMatch(/Autor|Servidora Exemplo/);
    });

    it('a draft opens by the title and, after it, straight in the edition (D-66)', async () => {
      const page = await show([draft('d1', 'Rascunho um')]);
      const drafts = section(page, 'Rascunhos');
      expect(textOf(drafts)).toContain(
        'Só você vê os rascunhos. Publique quando a ideia estiver pronta.',
      );
      const links = [...drafts.querySelectorAll<HTMLElement>('li a')];
      expect(links.map((link) => [textOf(link), link.getAttribute('href')])).toEqual([
        ['Rascunho um', '/ideias/d1'],
        ['Continuar editando: Rascunho um', '/ideias/d1/editar'],
      ]);
      expect(textOf(drafts)).not.toMatch(/Etapa|Sem avaliações/);
    });

    it('a published idea has the score, the votes and the step (D-67)', async () => {
      const page = await show([
        published('p1', { status: 'SENT_TO_MANAGEMENT', average: 4.7, vote_count: 1202 }),
        published('p2', { status: 'ARCHIVED' }),
      ]);
      const [first, archived] = [...page.querySelectorAll<HTMLElement>('li')].map(textOf);
      expect(first).toContain('Nota 4,7 de 5');
      expect(first).toContain('1.202 votos');
      expect(first).toContain('Etapa 3 de 6');
      expect(first).toContain('Publicada em 18/12/2026');
      expect(archived).toContain('Arquivada');
      expect(archived).toContain('Sem avaliações');
      expect(archived).not.toContain('Etapa');
    });

    it('tells when there are more ideas than the ones received (D-84)', async () => {
      const page = await show([draft('d1', 'Rascunho um'), published('p1')], 1202);
      expect(textOf(page)).toContain('Mostrando as 2 mais recentes, de 1.202.');
      TestBed.resetTestingModule();
      expect(textOf(await show([published('p1')]))).not.toContain('Mostrando');
    });
  });
});
