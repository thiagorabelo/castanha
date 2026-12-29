import { HttpTestingController } from '@angular/common/http/testing';
import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import {
  buttonNamed,
  ideaDetail,
  ideaSummary,
  nextRequest,
  settle,
  textOf,
} from '../../../testing/ideas';
import { httpProviders, person } from '../../../testing/session';
import { Announcer } from '../../core/announcer';
import { Me, Paged, Participation, RankingItem, StatusCounts } from '../../core/api.types';
import { SessionService } from '../../core/session';
import { Dashboard } from './dashboard';

@Component({ template: 'ideia' })
class IdeaStub {}

const DISCLAIMER = 'Avaliação gerada automaticamente por IA; é apenas uma orientação.';

function item(overrides: Partial<RankingItem> = {}): RankingItem {
  return {
    ...ideaSummary({ status: 'IN_REVIEW', published_at: '2026-03-01T12:00:00Z' }),
    ai: null,
    ai_disclaimer: DISCLAIMER,
    ...overrides,
  };
}

const RANKING: Paged<RankingItem> = {
  count: 2,
  items: [
    item({
      id: 'i1',
      title: 'Painel de filas',
      average: 4.5,
      vote_count: 2,
      ai: { cost_score: 4, feasibility_score: 3, execution_score: 0 },
    }),
    item({
      id: 'i2',
      title: 'Horta no estacionamento',
      status: 'IMPLEMENTED',
      average: null,
      author: { id: 'a2', name: 'Autora Dois' },
    }),
  ],
};

const COUNTS: StatusCounts = {
  IN_REVIEW: 3,
  REVIEW_CLOSED: 0,
  SENT_TO_MANAGEMENT: 1,
  PRIORITIZED: 2,
  IN_EXECUTION: 0,
  IMPLEMENTED: 1,
  ARCHIVED: 0,
};

const PARTICIPATION: Participation = {
  ideas_published: 7,
  votes: 31,
  comments: 12,
  distinct_participants: 19,
};

describe('Dashboard', () => {
  let page: HTMLElement;
  let harness: RouterTestingHarness;

  async function answerAll(ranking = RANKING, counts = COUNTS) {
    (await nextRequest('GET', '/dashboard/ranking?limit=20&offset=0')).flush(ranking);
    (await nextRequest('GET', '/dashboard/status-counts')).flush(counts);
    await settle(harness.fixture);
  }

  async function open(
    me: Me = person({ is_management: true }),
    ranking = RANKING,
    { counts = COUNTS, participation = PARTICIPATION } = {},
  ) {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date('2026-12-20T12:00:00-03:00'));
    TestBed.configureTestingModule({
      providers: [
        ...httpProviders,
        provideRouter([
          { path: 'painel', component: Dashboard },
          { path: 'ideias/:id', component: IdeaStub },
        ]),
      ],
    });
    TestBed.inject(SessionService).me.set(me);
    harness = await RouterTestingHarness.create('/painel');
    page = harness.routeNativeElement!;
    document.body.appendChild(harness.fixture.nativeElement);
    (await nextRequest('GET', '/dashboard/participation?from=2026-01-01&to=2026-12-31')).flush(
      participation,
    );
    await answerAll(ranking, counts);
  }

  afterEach(() => {
    harness?.fixture.nativeElement.remove();
    vi.useRealTimers();
  });

  const section = (name: string) =>
    page.querySelector<HTMLElement>(`section[aria-labelledby="${name}"]`)!;
  const rows = () => [...section('ranking').querySelectorAll<HTMLElement>('ol > li')];
  /** What each part of a line says, in the order of the page. */
  const partsOf = (row: HTMLElement) => ([...row.children] as HTMLElement[]).map(textOf);
  const bars = () => [...section('status').querySelectorAll<HTMLElement>('dl > div')];
  const widths = () =>
    bars().map((bar) => bar.querySelector<HTMLElement>('[data-bar]')!.style.width);
  const field = (label: string) =>
    [...page.querySelectorAll<HTMLInputElement>('input')].find(
      (input) => textOf(page.querySelector(`label[for="${input.id}"]`)!) === label,
    )!;

  it('shows the participation of the current year by default', async () => {
    await open();
    expect(field('De').value).toBe('2026-01-01');
    expect(field('Até').value).toBe('2026-12-31');
    const text = textOf(section('participacao'));
    expect(text).toMatch(/Ideias publicadas\s*7/);
    expect(text).toMatch(/Votos\s*31/);
    expect(text).toMatch(/Comentários\s*12/);
    expect(text).toMatch(/Participantes distintos\s*19/);
  });

  it('asks the participation of the chosen period', async () => {
    await open();
    field('De').value = '2026-03-01';
    field('Até').value = '2026-03-31';
    buttonNamed(page, 'Ver período').click();
    const request = await nextRequest(
      'GET',
      '/dashboard/participation?from=2026-03-01&to=2026-03-31',
    );
    request.flush({ ...PARTICIPATION, votes: 4 });
    await settle(harness.fixture);
    expect(textOf(section('participacao'))).toMatch(/Votos\s*4/);
    expect(TestBed.inject(Announcer).message()).toContain('01/03/2026 a 31/03/2026');
  });

  it('refuses a period that ends before it starts, without asking the server', async () => {
    await open();
    field('De').value = '2026-05-01';
    field('Até').value = '2026-04-30';
    buttonNamed(page, 'Ver período').click();
    await settle(harness.fixture);
    expect(textOf(section('participacao'))).toContain('A data final deve ser igual ou posterior');
    expect(field('Até').getAttribute('aria-invalid')).toBe('true');
    TestBed.inject(HttpTestingController).verify();
  });

  it('refuses a period without one of the dates', async () => {
    await open();
    field('De').value = '';
    buttonNamed(page, 'Ver período').click();
    await settle(harness.fixture);
    const error = page.querySelector<HTMLElement>('#erro-periodo')!;
    expect(textOf(error)).toBe('Informe a data inicial e a data final.');
    expect(error.getAttribute('role')).toBe('alert');
    expect(field('De').getAttribute('aria-describedby')).toBe('erro-periodo');
    TestBed.inject(HttpTestingController).verify();
  });

  it('puts the point of the thousands in the numbers (D-53)', async () => {
    await open(
      undefined,
      { count: 1, items: [item({ average: 4.7, vote_count: 1202 })] },
      { counts: { IN_REVIEW: 1500 }, participation: { ...PARTICIPATION, votes: 31415 } },
    );
    expect(textOf(section('participacao'))).toMatch(/Votos\s*31\.415/);
    expect(textOf(bars()[0])).toMatch(/Em avaliação\s*1\.500/);
    expect(textOf(section('status'))).toContain('no total de 1.500 ideias');
    expect(textOf(rows()[0])).toContain('1.202 votos');
  });

  it('shows how many ideas are in each status', async () => {
    await open();
    const text = textOf(section('status'));
    expect(text).toMatch(/Em avaliação\s*3/);
    expect(text).toMatch(/Avaliação encerrada\s*0/);
    expect(text).toMatch(/Priorizada\s*2/);
    expect(text).not.toContain('Rascunho');
  });

  it('draws each status as a part of the total, with the number beside it (D-47, D-69)', async () => {
    await open();
    expect(textOf(section('status'))).toContain(
      'Cada barra mostra a parte do status no total de 7 ideias publicadas e não ocultadas.',
    );
    expect(bars()).toHaveLength(7);
    expect(bars().map((bar) => textOf(bar.querySelector('dt')!))[0]).toBe('Em avaliação');
    expect(bars().map((bar) => textOf(bar.querySelector('dd')!))).toEqual([
      '3',
      '0',
      '1',
      '2',
      '0',
      '1',
      '0',
    ]);
    expect(widths().map((width) => Math.round(parseFloat(width)))).toEqual([
      43, 0, 14, 29, 0, 14, 0,
    ]);
    expect(bars().every((bar) => bar.querySelector('app-meter[aria-hidden=true]'))).toBe(true);
  });

  it('leaves every bar empty when there is no idea (D-47)', async () => {
    await open(undefined, { count: 0, items: [] }, { counts: {} });
    expect(bars()).toHaveLength(7);
    expect(widths()).toEqual(Array(7).fill('0%'));
    expect(textOf(section('status'))).toContain('no total de 0 ideias publicadas');
  });

  it('shows the ranking in the order of the server, with the AI scores beside the average', async () => {
    await open();
    expect(textOf(section('ranking'))).toContain(DISCLAIMER);
    const [first, second] = rows();
    expect(textOf(first)).toMatch(
      /^1.*4,5.*2 votos.*Painel de filas.*Custo\s*4.*Viabilidade\s*3.*Execução\s*0.*Priorizar/,
    );
    expect(first.querySelector('a')!.getAttribute('href')).toBe('/ideias/i1');
    expect(textOf(second)).toMatch(/^2.*Horta no estacionamento/);
    expect(textOf(second)).toContain('Sem avaliações');
    expect(textOf(second)).toContain('Sem avaliação da IA');
  });

  it('puts position, score, title, AI and action in this order (D-48)', async () => {
    await open();
    const [position, score, title, ai, action] = partsOf(rows()[0]);
    expect(position).toBe('1');
    expect(score).toContain('Nota 4,5 de 5');
    expect(score).toContain('2 votos');
    expect(title).toMatch(/^Painel de filas/);
    expect(title).toContain('Em avaliação');
    expect(ai).toMatch(/^Notas da IA/);
    expect(action).toMatch(/^Priorizar/);
    expect(rows()[0].querySelector('h3 a')).not.toBeNull();
  });

  it('writes the number of each AI score beside its bar (FR-217)', async () => {
    await open();
    const drawn = [...rows()[0].querySelectorAll<HTMLElement>('[data-bar]')];
    expect(drawn.map((bar) => bar.style.width)).toEqual(['80%', '60%', '0%']);
    expect(drawn.every((bar) => bar.closest('[aria-hidden=true]'))).toBe(true);
    const numbers = [...rows()[0].querySelectorAll<HTMLElement>('dd')].map(textOf);
    expect(numbers).toEqual(['4', '3', '0']);
  });

  it('says that the ranking is a list, even without markers (R209)', async () => {
    await open();
    const list = section('ranking').querySelector('ol')!;
    expect(list.getAttribute('role')).toBe('list');
    expect(list.getAttribute('start')).toBe('1');
  });

  it('explains the order, the AI scores and the count of the votes (D-49, D-50, D-51, D-52)', async () => {
    await open();
    const ranking = textOf(section('ranking'));
    expect(ranking).toContain(
      'Ideias publicadas e não ocultadas, da maior para a menor média de estrelas; no empate, ' +
        'vem antes a que tem mais votos.',
    );
    expect(ranking).toContain(DISCLAIMER);
    expect(ranking).toContain(
      'custo (5 = muito barato), viabilidade técnica (5 = muito viável) e execução (5 = rápida).',
    );
    expect(textOf(section('participacao'))).toContain(
      'Participantes distintos são os servidores que publicaram, votaram ou comentaram no ' +
        'período. Um voto conta na data da última alteração.',
    );
  });

  it('lets a long title without spaces break anywhere', async () => {
    const title = 'W'.repeat(150);
    await open(undefined, { count: 1, items: [item({ title })] });
    const link = rows()[0].querySelector('a')!;
    expect(textOf(link)).toBe(title);
    expect(link.closest('.wrap-anywhere')).not.toBeNull();
  });

  it('tells when no idea was published yet', async () => {
    await open(undefined, { count: 0, items: [] });
    expect(textOf(section('ranking'))).toContain('Nenhuma ideia publicada ainda.');
    expect(section('ranking').querySelector('ol, nav')).toBeNull();
  });

  it('shows the author only when the server sends it (FR-085)', async () => {
    await open();
    const [hidden, shown] = rows();
    expect(textOf(hidden)).toContain('não revelado');
    expect(textOf(shown)).toContain('Autora Dois');
    expect(textOf(hidden)).toContain('Autor não revelado');
    expect(textOf(shown)).toContain('Autor: Autora Dois');
    expect(textOf(shown)).not.toContain('não revelado');
  });

  it('pages through the ranking', async () => {
    await open(person({ is_management: true }), { ...RANKING, count: 45 });
    buttonNamed(page, 'Próxima').click();
    (await nextRequest('GET', '/dashboard/ranking?limit=20&offset=20')).flush({
      ...RANKING,
      count: 45,
    });
    await settle(harness.fixture);
    expect(partsOf(rows()[0])[0]).toBe('21');
    expect(section('ranking').querySelector('ol')!.getAttribute('start')).toBe('21');
    expect(textOf(section('ranking'))).toContain('Página 2 de 3');
  });

  it('offers to prioritize only to Management, and only where it is allowed', async () => {
    await open();
    const [inReview, implemented] = rows();
    expect(buttonNamed(inReview, 'Priorizar')).toBeTruthy();
    expect(textOf(buttonNamed(inReview, 'Priorizar'))).toContain('Painel de filas');
    expect(() => buttonNamed(implemented, 'Priorizar')).toThrow();
  });

  it('gives the Laboratório no prioritize button in the dashboard', async () => {
    await open(person({ is_lab: true }));
    expect(() => buttonNamed(section('ranking'), 'Priorizar')).toThrow();
  });

  it('prioritizes after confirmation and reloads the ranking and the counts', async () => {
    await open();
    buttonNamed(rows()[0], 'Priorizar').click();
    await settle(harness.fixture);
    const dialog = page.querySelector<HTMLElement>('[role=dialog]')!;
    expect(textOf(dialog)).toContain('votação será encerrada');
    buttonNamed(dialog, 'Priorizar').click();
    const request = await nextRequest('POST', '/ideas/i1/transitions');
    expect(request.request.body).toEqual({ to_status: 'PRIORITIZED', as_role: 'MANAGEMENT' });
    request.flush(ideaDetail({ id: 'i1', status: 'PRIORITIZED' }));
    await answerAll({
      ...RANKING,
      items: [{ ...RANKING.items[0], status: 'PRIORITIZED' }, RANKING.items[1]],
    });
    expect(page.querySelector('[role=dialog]')).toBeNull();
    expect(textOf(rows()[0])).toContain('Priorizada');
    expect(document.activeElement?.id).toBe('ranking');
  });

  it('tells when the dashboard is refused, as after a revocation', async () => {
    await open();
    buttonNamed(page, 'Ver período').click();
    (await nextRequest('GET', '/dashboard/participation?from=2026-01-01&to=2026-12-31')).flush(
      { code: 'forbidden', message: 'O painel é só para a Gestão e o Laboratório.' },
      { status: 403, statusText: 'Forbidden' },
    );
    await settle(harness.fixture);
    expect(textOf(page)).toContain('O painel é só para a Gestão e o Laboratório.');
  });
});
