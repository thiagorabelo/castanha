import { HttpTestingController } from '@angular/common/http/testing';
import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import {
  attachment,
  buttonNamed,
  evaluation,
  ideaDetail,
  nextRequest,
  settle,
  textOf,
} from '../../../testing/ideas';
import { CONFIG, httpProviders, person } from '../../../testing/session';
import { IdeaDetail } from '../../core/api.types';
import { Navigation } from '../../core/navigation';
import { Notices } from '../../core/notices';
import { SessionService } from '../../core/session';
import { IdeaPage } from './idea';

@Component({ template: 'minhas' })
class MineStub {}

const DONE = evaluation({
  status: 'DONE',
  cost_score: 4,
  feasibility_score: 0,
  execution_score: 5,
  suggestions: 'Detalhe os custos.',
});
const PUBLISHED: Partial<IdeaDetail> = {
  status: 'IN_REVIEW',
  editable: false,
  published_at: '2026-12-18T15:00:00Z',
};

describe('IdeaPage', () => {
  let page: HTMLElement;
  let harness: RouterTestingHarness;

  async function open(idea: IdeaDetail, me = person(), notices: string[] = []) {
    TestBed.configureTestingModule({
      providers: [
        ...httpProviders,
        provideRouter(
          [
            { path: 'ideias/:id', component: IdeaPage },
            { path: 'minhas-ideias', component: MineStub },
          ],
          withComponentInputBinding(),
        ),
      ],
    });
    const session = TestBed.inject(SessionService);
    session.config.set(CONFIG);
    session.me.set(me);
    TestBed.inject(Notices).set(notices);
    harness = await RouterTestingHarness.create('/ideias/i1');
    page = harness.routeNativeElement!;
    (await nextRequest('GET', '/ideas/i1')).flush(idea);
    await vi.waitFor(() => expect(textOf(page)).toContain(idea.title));
    if (idea.status !== 'DRAFT') {
      (await nextRequest('GET', '/ideas/i1/voters?limit=100')).flush({ items: [], count: 0 });
      (await nextRequest('GET', '/ideas/i1/comments')).flush([]);
      await settle(harness.fixture);
    }
  }

  async function answerEvaluation(body: object | null) {
    const request = await nextRequest('GET', '/ideas/i1/ai-evaluation');
    request.flush(body, body ? {} : { status: 204, statusText: 'No Content' });
    await settle(harness.fixture);
  }

  afterEach(() => vi.useRealTimers());

  it('shows the content and the attachments', async () => {
    await open(ideaDetail({ attachments: [attachment()] }));
    await answerEvaluation(null);
    const text = textOf(page);
    expect(text).toContain('Mostra a espera.');
    expect(text).toContain('Rascunho');
    const link = page.querySelector('a[href="/api/v1/attachments/a1/download"]')!;
    expect(textOf(link as HTMLElement)).toContain('proposta.pdf');
    expect(text).toContain('1 MB');
  });

  it('shows once the notices brought from the editor', async () => {
    await open(ideaDetail(), person(), ['A assinatura digital foi removida.']);
    await answerEvaluation(null);
    expect(textOf(page)).toContain('A assinatura digital foi removida.');
    expect(TestBed.inject(Notices).take()).toEqual([]);
  });

  it('shows scores, suggestions, what was skipped and the disclaimer', async () => {
    await open(ideaDetail());
    await answerEvaluation({ ...DONE, outdated: true, skipped_attachments: ['demo.mp4'] });
    const text = textOf(page);
    expect(text).toMatch(/Custo\s*4 de 5/);
    expect(text).toMatch(/Viabilidade técnica\s*0 de 5/);
    expect(text).toMatch(/Execução\s*5 de 5/);
    expect(text).toContain('Detalhe os custos.');
    expect(text).toContain('demo.mp4');
    expect(text).toContain('é apenas uma orientação');
    expect(text).toContain('versão anterior da ideia');
  });

  it('asks the AI by the button, next to the notice about the external provider', async () => {
    await open(ideaDetail());
    await answerEvaluation(null);
    const button = buttonNamed(page, 'Enviar para a IA');
    const notice = page.querySelector<HTMLElement>(`#${button.getAttribute('aria-describedby')}`)!;
    expect(textOf(notice)).toMatch(/provedor externo ao TRE/);
    button.click();
    (await nextRequest('POST', '/ideas/i1/ai-evaluation')).flush(evaluation());
    await vi.waitFor(() => expect(textOf(page)).toContain('Avaliação pedida'));
    expect(() => buttonNamed(page, 'Enviar')).toThrow();
  });

  it('follows the request until it is ready', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
    await open(ideaDetail());
    await answerEvaluation(evaluation());
    expect(textOf(page)).toContain('Avaliação pedida');
    await vi.advanceTimersByTimeAsync(5000);
    await answerEvaluation(DONE);
    expect(textOf(page)).toContain('Detalhe os custos.');
    await vi.advanceTimersByTimeAsync(600_000);
    TestBed.inject(HttpTestingController).verify();
  });

  it.each([
    ['none is left', null],
    ['the previous one is back', { ...DONE, requested_at: '2026-12-17T10:00:00Z' }],
  ])('tells when the followed request was cancelled: %s', async (_name, next) => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
    await open(ideaDetail());
    await answerEvaluation(evaluation());
    await vi.advanceTimersByTimeAsync(5000);
    await answerEvaluation(next);
    expect(textOf(page)).toMatch(/pedido de avaliação da IA foi cancelado/);
  });

  it('offers another attempt after a failure, also once published', async () => {
    await open(ideaDetail(PUBLISHED));
    await answerEvaluation(evaluation({ status: 'FAILED' }));
    expect(textOf(page)).toContain('A avaliação falhou');
    buttonNamed(page, 'Tentar de novo').click();
    await nextRequest('POST', '/ideas/i1/ai-evaluation');
  });

  it('offers nothing else to the author of a published idea', async () => {
    await open(ideaDetail(PUBLISHED));
    await answerEvaluation(DONE);
    for (const name of ['Enviar', 'Publicar', 'Excluir']) {
      expect(() => buttonNamed(page, name)).toThrow();
    }
    expect(page.querySelector('a[href$="/editar"]')).toBeNull();
  });

  it('asks nothing about the AI for other people', async () => {
    await open(ideaDetail({ ...PUBLISHED, content_version: null }));
    await settle(harness.fixture);
    TestBed.inject(HttpTestingController).verify();
    expect(textOf(page)).not.toContain('IA');
    expect(textOf(page)).not.toContain('Autor');
  });

  it('shows author and evaluation to the Laboratório, without the button', async () => {
    const author = { id: '9', name: 'Servidor Nove' };
    await open(
      ideaDetail({ ...PUBLISHED, content_version: null, author }),
      person({ is_lab: true }),
    );
    await answerEvaluation(evaluation({ status: 'FAILED' }));
    expect(textOf(page)).toContain('Servidor Nove');
    expect(() => buttonNamed(page, 'Tentar')).toThrow();
  });

  it('shows the curation to the Laboratório, and only to it', async () => {
    await open(
      ideaDetail({ ...PUBLISHED, content_version: null, allowed_transitions: ['REVIEW_CLOSED'] }),
      person({ is_lab: true }),
    );
    (await nextRequest('GET', '/ideas/i1/status-history')).flush([]);
    await settle(harness.fixture);
    expect(page.querySelector('h2#curadoria')).not.toBeNull();
    expect(buttonNamed(page, 'Encerrar a avaliação')).toBeTruthy();
  });

  it('shows no curation to the author or to other people', async () => {
    await open(ideaDetail({ ...PUBLISHED, allowed_transitions: [] }));
    await answerEvaluation(null);
    expect(page.querySelector('h2#curadoria')).toBeNull();
    TestBed.inject(HttpTestingController).expectNone('/api/v1/ideas/i1/status-history');
  });

  it('offers Management to prioritize when the server allows, and shows the result', async () => {
    const author = { id: '9', name: 'Servidor Nove' };
    await open(
      ideaDetail({ ...PUBLISHED, content_version: null, can_prioritize: true }),
      person({ is_management: true }),
    );
    document.body.appendChild(harness.fixture.nativeElement); // focus needs a node in the document
    onTestFinished(() => harness.fixture.nativeElement.remove());
    buttonNamed(page, 'Priorizar').click();
    await settle(harness.fixture);
    buttonNamed(page.querySelector<HTMLElement>('[role=dialog]')!, 'Priorizar').click();
    (await nextRequest('POST', '/ideas/i1/transitions')).flush(
      ideaDetail({ ...PUBLISHED, status: 'PRIORITIZED', content_version: null, author }),
    );
    await vi.waitFor(() => expect(textOf(page)).toContain('Autor: Servidor Nove'));
    expect(textOf(page.querySelector('strong')!)).toBe('Priorizada');
    expect(page.querySelector('[role=dialog]')).toBeNull();
    expect(() => buttonNamed(page, 'Priorizar')).toThrow();
    expect(document.activeElement).toBe(page.querySelector('h1'));
  });

  it('offers no prioritization when the server does not allow it', async () => {
    await open(
      ideaDetail({ ...PUBLISHED, content_version: null }),
      person({ is_management: true }),
    );
    expect(() => buttonNamed(page, 'Priorizar')).toThrow();
  });

  it('publishes after the confirmation', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    await open(ideaDetail());
    await answerEvaluation(null);
    buttonNamed(page, 'Publicar').click();
    TestBed.inject(HttpTestingController).verify();
    expect(confirm.mock.calls[0][0]).toContain('não poderá mais ser editada');
    confirm.mockReturnValue(true);
    buttonNamed(page, 'Publicar').click();
    (await nextRequest('POST', '/ideas/i1/publish')).flush(ideaDetail(PUBLISHED));
    await vi.waitFor(() => expect(textOf(page)).toContain('Em avaliação'));
    expect(() => buttonNamed(page, 'Publicar')).toThrow();
  });

  it('deletes the draft after the confirmation', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    await open(ideaDetail());
    await answerEvaluation(null);
    buttonNamed(page, 'Excluir rascunho').click();
    (await nextRequest('DELETE', '/ideas/i1')).flush(null, { status: 204, statusText: '' });
    await vi.waitFor(() => expect(TestBed.inject(Router).url).toBe('/minhas-ideias'));
  });

  it('reads in the order of R206: description, voting, attachments and the rest (D-21)', async () => {
    await open(
      ideaDetail({ ...PUBLISHED, attachments: [attachment()], can_prioritize: true }),
      person({ is_lab: true, is_management: true }),
    );
    const blocks = [
      '[data-description]',
      'app-vote-panel',
      'app-attachments',
      'app-prioritize',
      'app-curation',
      'app-ai-evaluation',
      'app-comments',
    ].map((selector) => page.querySelector(selector)!);
    expect(blocks).not.toContain(null);
    const inPage = [...page.querySelectorAll('*')].filter((item) => blocks.includes(item));
    expect(inPage).toEqual(blocks);
    // Something to act on here would come before the voting, which is on its left (R206).
    expect(blocks[0].querySelector('a, button, input, select, textarea, [tabindex]')).toBeNull();
  });

  describe('secrecy of the author (D-62)', () => {
    const SECRET = 'O nome do autor fica em sigilo durante a avaliação.';
    const author = { id: '9', name: 'Servidor Nove' };

    it.each([
      ['in review, unknown', { status: 'IN_REVIEW', author: null }, true],
      ['in review, already revealed', { status: 'IN_REVIEW', author }, false],
      ['review closed', { status: 'REVIEW_CLOSED', author }, false],
      ['closed without the name', { status: 'ARCHIVED', author: null }, false],
    ] as const)('%s', async (_name, overrides, told) => {
      await open(ideaDetail({ ...PUBLISHED, content_version: null, ...overrides }));
      expect(textOf(page).includes(SECRET)).toBe(told);
      expect(textOf(page).includes('Autor: ')).toBe(!!overrides.author);
    });
  });

  it('marks a hidden idea beside the status, besides the notice (D-65)', async () => {
    await open(ideaDetail({ ...PUBLISHED, content_version: null, is_hidden: true }));
    const marks = [...page.querySelectorAll('strong')].map(textOf);
    expect(marks.slice(0, 2)).toEqual(['Em avaliação', 'Ocultada pela moderação']);
    expect(textOf(page)).toContain('Esta ideia foi ocultada pela moderação e não aparece');
  });

  describe('top of the screen (D-02, D-03)', () => {
    /** Title, path and section of the menu. */
    function top() {
      const trail = page.querySelector<HTMLElement>('nav[aria-label="Você está em"]')!;
      return [
        textOf(page.querySelector('h1')!),
        textOf(trail),
        TestBed.inject(Navigation).section(),
      ];
    }

    async function start() {
      TestBed.configureTestingModule({
        providers: [
          ...httpProviders,
          provideRouter([{ path: 'ideias/:id', component: IdeaPage }], withComponentInputBinding()),
        ],
      });
      TestBed.inject(SessionService).me.set(person());
      harness = await RouterTestingHarness.create('/ideias/i1');
      page = harness.routeNativeElement!;
      return nextRequest('GET', '/ideas/i1');
    }

    it('marks no section while the idea loads, and the catalog if it is not found', async () => {
      const request = await start();
      expect(top()).toEqual(['Ideia', 'Início / Catálogo / Ideia', null]);
      request.flush({}, { status: 404, statusText: '' });
      await settle(harness.fixture);
      expect(textOf(page)).toContain('Não encontramos esta ideia.');
      expect(top()).toEqual(['Ideia', 'Início / Catálogo / Ideia', '/ideias']);
    });

    it('a draft belongs to "Minhas ideias"; once published, to the catalog', async () => {
      vi.spyOn(window, 'confirm').mockReturnValue(true);
      await open(ideaDetail());
      await answerEvaluation(null);
      const title = ideaDetail().title;
      expect(top()).toEqual([title, 'Início / Minhas ideias / Rascunho', '/minhas-ideias']);
      buttonNamed(page, 'Publicar').click();
      (await nextRequest('POST', '/ideas/i1/publish')).flush(ideaDetail(PUBLISHED));
      await settle(harness.fixture);
      expect(top()).toEqual([title, 'Início / Catálogo / Ideia', '/ideias']);
    });
  });
});
