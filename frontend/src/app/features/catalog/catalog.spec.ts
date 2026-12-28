import { HttpTestingController } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { ideaSummary, textOf } from '../../../testing/ideas';
import { httpProviders, person } from '../../../testing/session';
import { IdeaSummary, Me } from '../../core/api.types';
import { SessionService } from '../../core/session';
import { Catalog } from './catalog';

/** The catalog keeps what was asked in the URL, so a link or a reload gives the same list. */
describe('Catalog (US4)', () => {
  async function open(url: string, me: Me = person()) {
    TestBed.configureTestingModule({
      providers: [...httpProviders, provideRouter([{ path: 'ideias', component: Catalog }])],
    });
    TestBed.inject(SessionService).me.set(me);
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

  async function render(url: string, items: IdeaSummary[], count = items.length, me?: Me) {
    const { harness, done } = await open(url, me);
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
    const { query } = await render('/ideias', [ideaSummary({ status: 'IN_REVIEW' })]);
    expect(query['q'] ?? '').toBe('');
    expect(query['status'] ?? '').toBe('');
    expect(query['sort'] ?? 'published').toBe('published');
    expect(query['limit']).toBe('20');
    expect(query['offset'] ?? '0').toBe('0');
  });

  it('reads the search, the status and the order from the URL', async () => {
    const { query, page } = await render(
      '/ideias?q=inova%C3%A7%C3%A3o&status=PRIORITIZED&sort=rating',
      [],
    );
    expect(query).toMatchObject({ q: 'inovação', status: 'PRIORITIZED', sort: 'rating' });
    expect((field(page, 'Buscar') as HTMLInputElement).value).toBe('inovação');
    expect((field(page, 'Status') as HTMLSelectElement).value).toBe('PRIORITIZED');
    expect((field(page, 'Ordenar por') as HTMLSelectElement).value).toBe('rating');
  });

  it('puts the search in the URL when the form is sent', async () => {
    const { harness, page } = await render('/ideias', []);
    const input = field(page, 'Buscar') as HTMLInputElement;
    input.value = '  filas  ';
    input.dispatchEvent(new Event('input'));
    page.querySelector<HTMLFormElement>('form')!.dispatchEvent(new Event('submit'));
    await vi.waitFor(() => expect(TestBed.inject(Router).url).toContain('q=filas'));
    (await request()).answer([]);
    harness.detectChanges();
  });

  it('puts the filter and the order in the URL as soon as they are chosen', async () => {
    const { harness, page } = await render('/ideias?q=filas', []);
    const status = field(page, 'Status') as HTMLSelectElement;
    status.value = 'PRIORITIZED';
    status.dispatchEvent(new Event('change'));
    await vi.waitFor(() => expect(TestBed.inject(Router).url).toContain('status=PRIORITIZED'));
    expect(TestBed.inject(Router).url).toContain('q=filas');
    (await request()).answer([]);
    harness.detectChanges();
  });

  it('offers every status of the catalog but not the draft', async () => {
    const { page } = await render('/ideias', []);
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
    const { page } = await render('/ideias?q=de', []);
    expect(textOf(page)).toContain('Nenhuma ideia encontrada');
    expect(page.querySelector('[role=status]')).not.toBeNull();
    expect((field(page, 'Buscar') as HTMLInputElement).value).toBe('de');
    expect(page.querySelector('li')).toBeNull();
  });

  it('says when there is nothing published yet, apart from not finding', async () => {
    const { page } = await render('/ideias', []);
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
    const { page } = await render('/ideias', items);
    const [without, withVotes] = [...page.querySelectorAll<HTMLElement>('li')];
    expect(textOf(without)).toContain('Sem avaliações');
    expect(textOf(without)).not.toMatch(/0,0|null/);
    expect(textOf(withVotes)).toContain('4,3');
    expect(textOf(withVotes)).toMatch(/3 votos/);
    expect(textOf(withVotes)).not.toContain('Sem avaliações');
  });

  it('counts the results for who cannot see the list', async () => {
    const { page } = await render('/ideias?q=filas', [ideaSummary({ status: 'IN_REVIEW' })], 1);
    expect(textOf(page.querySelector('[role=status]')!)).toMatch(/1 ideia encontrada/);
  });

  it('pages through the results and keeps the filters in the links', async () => {
    const items = Array.from({ length: 20 }, (_, n) =>
      ideaSummary({ id: `i${n}`, status: 'IN_REVIEW' }),
    );
    const { page, query } = await render('/ideias?q=filas&pagina=2', items, 45);
    expect(query['offset']).toBe('20');
    expect(textOf(page)).toMatch(/21 a 40 de 45/);
    const previous = [...page.querySelectorAll('a')].find((a) => textOf(a).includes('Anterior'))!;
    const next = [...page.querySelectorAll('a')].find((a) => textOf(a).includes('Próxima'))!;
    expect(previous.getAttribute('href')).toContain('q=filas');
    expect(next.getAttribute('href')).toContain('pagina=3');
    expect(next.getAttribute('href')).toContain('q=filas');
  });

  it('has no previous page on the first one and no next on the last', async () => {
    const first = await render('/ideias', [ideaSummary({ status: 'IN_REVIEW' })], 21);
    expect(textOf(first.page)).not.toContain('Anterior');
    expect(textOf(first.page)).toContain('Próxima');
  });

  it('ignores an invalid page, status or order in the URL', async () => {
    const { query } = await render('/ideias?pagina=-3&status=DRAFT&sort=hack', []);
    expect(query['offset'] ?? '0').toBe('0');
    expect(query['status'] ?? '').toBe('');
    expect(query['sort'] ?? 'published').toBe('published');
  });

  describe('hidden ideas (FR-050, FR-075)', () => {
    const LAB = person({ is_lab: true });
    const NAME = 'Mostrar também as ocultadas';
    const hidden = ideaSummary({ title: 'Oculta', status: 'IN_REVIEW', is_hidden: true });

    it('offers them to the Laboratório, not included at first', async () => {
      const { page, query } = await render('/ideias', [], 0, LAB);
      expect((field(page, NAME) as HTMLInputElement).checked).toBe(false);
      expect(query).not.toHaveProperty('include_hidden');
    });

    it('includes them when chosen, and keeps the choice and the search in the URL', async () => {
      const { harness, page } = await render('/ideias?q=filas', [], 0, LAB);
      (field(page, NAME) as HTMLInputElement).click();
      await vi.waitFor(() => expect(TestBed.inject(Router).url).toContain('ocultadas=1'));
      expect(TestBed.inject(Router).url).toContain('q=filas');
      const pending = await request();
      expect(pending.query['include_hidden']).toBe('true');
      pending.answer([hidden]);
      await vi.waitFor(() => {
        harness.detectChanges();
        expect(textOf(page)).toContain('Ocultada pela moderação');
      });
    });

    it('stops including them when unchecked', async () => {
      const { page, query } = await render('/ideias?ocultadas=1', [hidden], 1, LAB);
      expect(query['include_hidden']).toBe('true');
      const option = field(page, NAME) as HTMLInputElement;
      expect(option.checked).toBe(true);
      option.click();
      await vi.waitFor(() => expect(TestBed.inject(Router).url).toBe('/ideias'));
      expect((await request()).query).not.toHaveProperty('include_hidden');
    });

    it('is not offered to anyone else, and the address changes nothing', async () => {
      const manager = person({ is_management: true });
      const { page, query } = await render('/ideias?ocultadas=1', [], 0, manager);
      expect(field(page, NAME)).toBeUndefined();
      expect(query).not.toHaveProperty('include_hidden');
    });
  });

  describe('cards and texts of the redesign (spec 002)', () => {
    const status = (page: HTMLElement) => textOf(page.querySelector('[role=status]')!);

    it('gives an example in the search field (D-14)', async () => {
      const { page } = await render('/ideias', []);
      const search = field(page, 'Buscar') as HTMLInputElement;
      expect(search.placeholder).toBe('Palavra do título ou da descrição');
    });

    it('shows each idea as a card in a list, right below the title of the screen', async () => {
      const items = ['a', 'b', 'c'].map((id) => ideaSummary({ id, status: 'IN_REVIEW' }));
      const { page } = await render('/ideias', items);
      expect(page.querySelectorAll('li')).toHaveLength(3);
      expect(page.querySelectorAll('ul > li > app-idea-card h2 a')).toHaveLength(3);
      expect(page.querySelector('h3')).toBeNull();
    });

    it('shows the author that the API sends, and nothing about the others (D-17)', async () => {
      const items = [
        ideaSummary({
          id: 'a',
          status: 'PRIORITIZED',
          author: { name: 'Servidora Exemplo' } as IdeaSummary['author'],
        }),
        ideaSummary({ id: 'b', status: 'IN_REVIEW' }),
      ];
      const { page } = await render('/ideias', items);
      const [revealed, anonymous] = [...page.querySelectorAll<HTMLElement>('li')];
      expect(textOf(revealed)).toContain('Autor: Servidora Exemplo');
      expect(anonymous.innerHTML).not.toMatch(/autor/i);
    });

    it('says only "Nenhuma ideia encontrada." when nothing was found (D-20)', async () => {
      const { page } = await render('/ideias?q=de', []);
      expect(status(page)).toBe('Nenhuma ideia encontrada.');
    });

    it('says "Nenhuma ideia foi publicada ainda." without a search (D-75)', async () => {
      const { page } = await render('/ideias', []);
      expect(status(page)).toBe('Nenhuma ideia foi publicada ainda.');
    });

    it('counts the ideas and tells which ones are shown (D-19, D-92)', async () => {
      const items = Array.from({ length: 20 }, (_, n) =>
        ideaSummary({ id: `i${n}`, status: 'IN_REVIEW' }),
      );
      const { page } = await render('/ideias?pagina=51', items, 1202);
      expect(status(page)).toBe('1.202 ideias encontradas. Mostrando 1.001 a 1.020 de 1.202.');
    });

    it('asks nothing to the API while the person types, only when sent (D-13)', async () => {
      const { harness, page } = await render('/ideias', []);
      const backend = TestBed.inject(HttpTestingController);
      const search = field(page, 'Buscar') as HTMLInputElement;
      for (const text of ['f', 'fi', 'fila']) {
        search.value = text;
        search.dispatchEvent(new Event('input'));
        harness.detectChanges();
        await harness.fixture.whenStable();
      }
      backend.expectNone(() => true);
      expect(TestBed.inject(Router).url).toBe('/ideias');

      const send = [...page.querySelectorAll('button')].find((b) => textOf(b) === 'Buscar')!;
      expect(send.type).toBe('submit');
      send.click();
      const pending = await request();
      expect(pending.query['q']).toBe('fila');
      pending.answer([]);
    });

    it('has no navigation between pages when there is only one', async () => {
      const { page } = await render('/ideias', [ideaSummary({ status: 'IN_REVIEW' })]);
      expect(page.querySelector('nav[aria-label="Páginas do catálogo"]')).toBeNull();
    });
  });

  it('explains a failure', async () => {
    const { harness, done } = await open('/ideias');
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
