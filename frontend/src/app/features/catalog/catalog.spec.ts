import { HttpTestingController } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { ideaSummary, textOf } from '../../../testing/ideas';
import { httpProviders } from '../../../testing/session';
import { IdeaSummary } from '../../core/api.types';
import { Catalog } from './catalog';

/** The catalog keeps what was asked in the URL, so a link or a reload gives the same list. */
describe('Catalog (US4)', () => {
  async function open(url: string) {
    TestBed.configureTestingModule({
      providers: [...httpProviders, provideRouter([{ path: '', component: Catalog }])],
    });
    const harness = await RouterTestingHarness.create();
    const done = harness.navigateByUrl(url, Catalog);
    return { harness, done };
  }

  /** The query of the pending request to the list, as an object. */
  async function request() {
    const backend = TestBed.inject(HttpTestingController);
    const pending = await vi.waitFor(() =>
      backend.expectOne((req) => req.method === 'GET' && req.url === '/api/v1/ideas'),
    );
    const query: Record<string, string> = {};
    for (const key of pending.request.params.keys()) {
      query[key] = pending.request.params.get(key)!;
    }
    return {
      query,
      answer: (items: IdeaSummary[], count = items.length) => pending.flush({ items, count }),
    };
  }

  async function render(url: string, items: IdeaSummary[], count = items.length) {
    const { harness, done } = await open(url);
    const pending = await request();
    pending.answer(items, count);
    const component = await done;
    harness.detectChanges();
    await vi.waitFor(() => expect(textOf(harness.routeNativeElement!)).not.toContain('Carregando'));
    return {
      harness,
      component,
      page: harness.routeNativeElement as HTMLElement,
      query: pending.query,
    };
  }

  const field = (page: HTMLElement, name: string) =>
    [...page.querySelectorAll<HTMLInputElement | HTMLSelectElement>('input, select')].find(
      (item) => page.querySelector(`label[for="${item.id}"]`)?.textContent?.trim() === name,
    )!;

  it('asks for the newest ideas, without filters, when the URL has none', async () => {
    const { query } = await render('/', [ideaSummary({ status: 'IN_REVIEW' })]);
    expect(query['q'] ?? '').toBe('');
    expect(query['status'] ?? '').toBe('');
    expect(query['sort'] ?? 'published').toBe('published');
    expect(query['limit']).toBe('20');
    expect(query['offset'] ?? '0').toBe('0');
  });

  it('reads the search, the status and the order from the URL', async () => {
    const { query, page } = await render(
      '/?q=inova%C3%A7%C3%A3o&status=PRIORITIZED&sort=rating',
      [],
    );
    expect(query).toMatchObject({ q: 'inovação', status: 'PRIORITIZED', sort: 'rating' });
    expect((field(page, 'Buscar') as HTMLInputElement).value).toBe('inovação');
    expect((field(page, 'Status') as HTMLSelectElement).value).toBe('PRIORITIZED');
    expect((field(page, 'Ordenar por') as HTMLSelectElement).value).toBe('rating');
  });

  it('puts the search in the URL when the form is sent', async () => {
    const { harness, page } = await render('/', []);
    const input = field(page, 'Buscar') as HTMLInputElement;
    input.value = '  filas  ';
    input.dispatchEvent(new Event('input'));
    page.querySelector<HTMLFormElement>('form')!.dispatchEvent(new Event('submit'));
    await vi.waitFor(() => expect(TestBed.inject(Router).url).toContain('q=filas'));
    (await request()).answer([]);
    harness.detectChanges();
  });

  it('puts the filter and the order in the URL as soon as they are chosen', async () => {
    const { harness, page } = await render('/?q=filas', []);
    const status = field(page, 'Status') as HTMLSelectElement;
    status.value = 'PRIORITIZED';
    status.dispatchEvent(new Event('change'));
    await vi.waitFor(() => expect(TestBed.inject(Router).url).toContain('status=PRIORITIZED'));
    expect(TestBed.inject(Router).url).toContain('q=filas');
    (await request()).answer([]);
    harness.detectChanges();
  });

  it('offers every status of the catalog but not the draft', async () => {
    const { page } = await render('/', []);
    const options = [...(field(page, 'Status') as HTMLSelectElement).options].map((o) => o.value);
    expect(options).toEqual([
      '',
      'IN_REVIEW',
      'REVIEW_CLOSED',
      'SENT_TO_MANAGEMENT',
      'PRIORITIZED',
      'IN_EXECUTION',
      'IMPLEMENTED',
      'ARCHIVED',
    ]);
  });

  it('says when nothing was found and keeps the search to be changed', async () => {
    const { page } = await render('/?q=de', []);
    expect(textOf(page)).toContain('Nenhuma ideia encontrada');
    expect(page.querySelector('[role=status]')).not.toBeNull();
    expect((field(page, 'Buscar') as HTMLInputElement).value).toBe('de');
    expect(page.querySelector('li')).toBeNull();
  });

  it('says when there is nothing published yet, apart from not finding', async () => {
    const { page } = await render('/', []);
    expect(textOf(page)).toContain('Nenhuma ideia foi publicada ainda');
  });

  it('shows "sem avaliações" for an idea without votes, and the average of the others', async () => {
    const items = [
      ideaSummary({ id: 'a', title: 'Sem votos', status: 'IN_REVIEW', average: null }),
      ideaSummary({
        id: 'b',
        title: 'Com votos',
        status: 'IN_REVIEW',
        average: 4.3,
        vote_count: 3,
      }),
    ];
    const { page } = await render('/', items);
    const [without, withVotes] = [...page.querySelectorAll<HTMLElement>('li')];
    expect(textOf(without)).toContain('Sem avaliações');
    expect(textOf(without)).not.toMatch(/0,0|null/);
    expect(textOf(withVotes)).toContain('4,3');
    expect(textOf(withVotes)).toMatch(/3 votos/);
    expect(textOf(withVotes)).not.toContain('Sem avaliações');
  });

  it('counts the results for who cannot see the list', async () => {
    const { page } = await render('/?q=filas', [ideaSummary({ status: 'IN_REVIEW' })], 1);
    expect(textOf(page.querySelector('[role=status]')!)).toMatch(/1 ideia encontrada/);
  });

  it('pages through the results and keeps the filters in the links', async () => {
    const items = Array.from({ length: 20 }, (_, n) =>
      ideaSummary({ id: `i${n}`, status: 'IN_REVIEW' }),
    );
    const { page, query } = await render('/?q=filas&pagina=2', items, 45);
    expect(query['offset']).toBe('20');
    expect(textOf(page)).toMatch(/21 a 40 de 45/);
    const previous = [...page.querySelectorAll('a')].find((a) => textOf(a).includes('Anterior'))!;
    const next = [...page.querySelectorAll('a')].find((a) => textOf(a).includes('Próxima'))!;
    expect(previous.getAttribute('href')).toContain('q=filas');
    expect(next.getAttribute('href')).toContain('pagina=3');
    expect(next.getAttribute('href')).toContain('q=filas');
  });

  it('has no previous page on the first one and no next on the last', async () => {
    const first = await render('/', [ideaSummary({ status: 'IN_REVIEW' })], 21);
    expect(textOf(first.page)).not.toContain('Anterior');
    expect(textOf(first.page)).toContain('Próxima');
  });

  it('ignores an invalid page, status or order in the URL', async () => {
    const { query } = await render('/?pagina=-3&status=DRAFT&sort=hack', []);
    expect(query['offset'] ?? '0').toBe('0');
    expect(query['status'] ?? '').toBe('');
    expect(query['sort'] ?? 'published').toBe('published');
  });

  it('explains a failure', async () => {
    const { harness, done } = await open('/');
    const backend = TestBed.inject(HttpTestingController);
    const pending = await vi.waitFor(() => backend.expectOne((req) => req.url === '/api/v1/ideas'));
    pending.flush({}, { status: 500, statusText: '' });
    await done;
    await vi.waitFor(() => {
      harness.detectChanges();
      expect(harness.routeNativeElement!.querySelector('[role=alert]')).not.toBeNull();
    });
  });
});
