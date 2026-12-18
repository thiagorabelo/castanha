import { Type } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { ideaSummary, nextRequest, textOf } from '../../../testing/ideas';
import { httpProviders } from '../../../testing/session';
import { IdeaStatus } from '../../core/api.types';
import { Catalog } from '../catalog/catalog';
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

  it('lists the catalog without the author and says when there is more', async () => {
    const items = [ideaSummary({ status: 'IN_REVIEW', published_at: '2026-12-18T15:00:00Z' })];
    const page = await render(Catalog, '/ideas?limit=100', { items, count: 130 });
    expect(textOf(page)).toContain('18/12/2026');
    expect(textOf(page)).not.toContain('Autor');
    expect(textOf(page)).toMatch(/1 mais recente.* de 130/);
  });

  it('explains a failure', async () => {
    TestBed.configureTestingModule({ providers: [...httpProviders, provideRouter([])] });
    const fixture = TestBed.createComponent(MyIdeas);
    fixture.detectChanges();
    (await nextRequest('GET', mine)).flush({}, { status: 500, statusText: '' });
    const page = fixture.nativeElement as HTMLElement;
    await vi.waitFor(() => expect(page.querySelector('[role=alert]')).not.toBeNull());
  });
});
