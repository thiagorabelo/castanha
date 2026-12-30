import { HttpTestingController } from '@angular/common/http/testing';
import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';

import { ideaDetail, nextRequest, settle, textOf } from '../../../../testing/ideas';
import { httpProviders } from '../../../../testing/session';
import { Announcer } from '../../../core/announcer';
import { IdeaDetail, VoteBlockReason } from '../../../core/api.types';
import { VotePanel } from './vote-panel';

const OPEN: Partial<IdeaDetail> = {
  status: 'IN_REVIEW',
  editable: false,
  voting_open: true,
  can_vote: true,
  vote_block_reason: null,
};

@Component({
  imports: [VotePanel],
  template: `<app-vote-panel [idea]="idea()" (refreshed)="idea.set($event)" />`,
})
class Host {
  readonly idea = signal<IdeaDetail>(ideaDetail(OPEN));
}

describe('VotePanel', () => {
  let page: HTMLElement;
  let host: Host;
  let fixture: ReturnType<typeof TestBed.createComponent<Host>>;

  async function open(
    overrides: Partial<IdeaDetail> = {},
    voters = { items: [] as object[], count: 0 },
  ) {
    TestBed.configureTestingModule({ providers: httpProviders });
    fixture = TestBed.createComponent(Host);
    host = fixture.componentInstance;
    host.idea.set(ideaDetail({ ...OPEN, ...overrides }));
    page = fixture.nativeElement;
    (await nextRequest('GET', '/ideas/i1/voters?limit=100')).flush(voters);
    await settle(fixture);
  }

  const radios = () => [...page.querySelectorAll<HTMLInputElement>('input[type=radio]')];

  it('tells without a click that names are public and the stars are not (FR-101)', async () => {
    await open();
    const notice = page.querySelector<HTMLElement>('#aviso-voto')!;
    expect(textOf(notice)).toMatch(/nome de quem avalia é visível a todos/);
    expect(textOf(notice)).toMatch(/nota de cada pessoa não: só você vê a sua\.$/); // D-23
    expect(notice.querySelector('button, input')).toBeNull();
  });

  it('shows "sem avaliações" or the average with its count, and the voters', async () => {
    await open({}, { items: [], count: 0 });
    expect(textOf(page)).toContain('Sem avaliações');
    expect(textOf(page)).not.toContain('Quem avaliou'); // D-25
    expect(page.querySelector('details')).toBeNull();
    TestBed.resetTestingModule();
    await open(
      { average: 4.5, vote_count: 2 },
      {
        items: [
          { id: 'u1', name: 'Ana' },
          { id: 'u2', name: 'Bruno' },
        ],
        count: 2,
      },
    );
    expect(textOf(page)).toMatch(/4,5 de 5/);
    expect(textOf(page)).toContain('2 votos');
    expect(textOf(page)).toContain('Ana');
    expect(textOf(page)).toContain('Bruno');
    expect(textOf(page)).not.toContain('Sem avaliações');
  });

  it('keeps the names collapsed until the native control is used (D-24)', async () => {
    const items = [{ id: 'u1', name: 'Ana' }];
    await open({ average: 4, vote_count: 120 }, { items, count: 120 });
    const details = page.querySelector('details')!;
    const summary = details.querySelector('summary')!;
    expect(details.open).toBe(false);
    expect(textOf(summary)).toBe('Quem avaliou');
    expect(textOf(details.querySelector('li')!)).toBe('Ana');
    expect(textOf(details)).toContain('Mostrando 1 de 120 pessoas.');
    // A native <summary> also answers to the keyboard: e2e/keyboard-mobile.spec.ts.
    summary.click();
    expect(details.open).toBe(true);
  });

  it('shows the stars of the average only to who sees them, with the thousands separator', async () => {
    await open({ average: 4.7, vote_count: 1202 });
    const stars = page.querySelector('app-stars')!;
    expect(stars.querySelector('[aria-hidden=true]')).not.toBeNull();
    expect(textOf(page)).toContain('1.202 votos');
    TestBed.resetTestingModule();
    await open();
    expect(page.querySelector('app-stars')).toBeNull();
  });

  it('tells how to change the vote only while it can be changed (D-76)', async () => {
    await open({ my_vote: 4 });
    expect(textOf(page)).toContain('Sua nota: 4 de 5. Escolha outra estrela para mudar.');
    TestBed.resetTestingModule();
    await open({ my_vote: 4, can_vote: false, vote_block_reason: 'VOTING_CLOSED' });
    expect(textOf(page)).toContain('Sua nota: 4 de 5.');
    expect(textOf(page)).not.toContain('Escolha outra estrela');
  });

  it('sends the vote with one click and updates the numbers and the live region', async () => {
    await open();
    radios()[3].click();
    const request = await nextRequest('PUT', '/ideas/i1/vote');
    expect(request.request.body).toEqual({ stars: 4 });
    request.flush({ average: 4, vote_count: 1, my_vote: 4 });
    (await nextRequest('GET', '/ideas/i1/voters?limit=100')).flush({
      items: [{ id: 'u1', name: 'Servidor Um' }],
      count: 1,
    });
    await settle(fixture);
    expect(textOf(page)).toMatch(/4,0 de 5/);
    expect(textOf(page)).toContain('1 voto');
    expect(textOf(page)).not.toContain('1 votos');
    expect(textOf(page)).toContain('Sua nota: 4 de 5');
    expect(radios()[3].checked).toBe(true);
    expect(textOf(page)).toContain('Servidor Um');
    expect(TestBed.inject(Announcer).message()).toBe(
      'Sua nota foi registrada: 4 estrelas. Média 4,0, 1 voto.',
    );
  });

  it('sends one vote at a time and keeps only the last choice that waited', async () => {
    await open();
    radios()[0].click();
    const first = await nextRequest('PUT', '/ideas/i1/vote');
    radios()[1].click();
    radios()[2].click();
    TestBed.inject(HttpTestingController).expectNone({
      method: 'PUT',
      url: '/api/v1/ideas/i1/vote',
    });
    first.flush({ average: 1, vote_count: 1, my_vote: 1 });
    const second = await nextRequest('PUT', '/ideas/i1/vote');
    expect(second.request.body).toEqual({ stars: 3 });
    second.flush({ average: 3, vote_count: 1, my_vote: 3 });
    (await nextRequest('GET', '/ideas/i1/voters?limit=100')).flush({ items: [], count: 1 });
    await settle(fixture);
    expect(textOf(page)).toContain('Sua nota: 3 de 5');
  });

  it('updates the screen when the vote is refused, and says why', async () => {
    await open();
    radios()[4].click();
    (await nextRequest('PUT', '/ideas/i1/vote')).flush(
      { code: 'voting_closed', message: 'A votação desta ideia está encerrada.' },
      { status: 409, statusText: 'Conflict' },
    );
    (await nextRequest('GET', '/ideas/i1')).flush(
      ideaDetail({
        status: 'REVIEW_CLOSED',
        can_vote: false,
        vote_block_reason: 'VOTING_CLOSED',
        average: 3.5,
        vote_count: 2,
      }),
    );
    await settle(fixture);
    const alert = page.querySelector('[role=alert]')!;
    expect(textOf(alert as HTMLElement)).toContain('votação desta ideia está encerrada');
    expect(radios()).toEqual([]);
    expect(textOf(page)).toMatch(/3,5 de 5/);
    expect(textOf(page)).toContain('2 votos');
    expect(TestBed.inject(Announcer).message()).toContain('encerrada');
  });

  // Typed by the reasons of the API: one more or one less there does not compile here (FR-304).
  const messages: Record<VoteBlockReason, string> = {
    VOTING_CLOSED: 'A votação desta ideia está encerrada.',
    AUTHOR: 'Você é o autor desta ideia e não pode avaliá-la.',
    LAB: 'Quem integra o Laboratório de Inovação não avalia ideias.',
    FORMER_LAB:
      'Esta ideia foi publicada antes da sua saída do Laboratório de Inovação, por isso você não pode avaliá-la.',
  };

  it.each(Object.entries(messages) as [VoteBlockReason, string][])(
    'explains the block %s and offers no stars',
    async (reason, text) => {
      await open({ can_vote: false, vote_block_reason: reason, my_vote: 2 });
      expect(radios()).toEqual([]);
      expect(textOf(page)).toContain(text);
      expect(textOf(page)).toContain('Sua nota: 2 de 5');
    },
  );

  it('keeps showing the page when the names cannot be loaded', async () => {
    TestBed.configureTestingModule({ providers: httpProviders });
    fixture = TestBed.createComponent(Host);
    page = fixture.nativeElement;
    (await nextRequest('GET', '/ideas/i1/voters?limit=100')).flush(null, {
      status: 500,
      statusText: 'Error',
    });
    await settle(fixture);
    expect(textOf(page)).toContain('Não foi possível carregar os nomes');
    expect(radios().length).toBe(5);
  });
});
