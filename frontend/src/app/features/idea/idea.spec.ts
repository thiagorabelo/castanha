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

  describe('decision of Management (D-64)', () => {
    const decision = () =>
      page.querySelector<HTMLElement>('section[aria-labelledby=decisao-da-gestao]');

    it('puts the button in a panel that says who sees it', async () => {
      await open(
        ideaDetail({ ...PUBLISHED, content_version: null, can_prioritize: true }),
        person({ is_management: true }),
      );
      expect(textOf(decision()!.querySelector('h2#decisao-da-gestao')!)).toBe('Decisão da Gestão');
      expect(textOf(decision()!)).toContain('Só a Gestão vê esta parte.');
      expect(buttonNamed(decision()!, 'Priorizar')).toBeTruthy();
    });

    it('has no panel when the server does not allow it, even for Management', async () => {
      await open(
        ideaDetail({ ...PUBLISHED, content_version: null, can_prioritize: false }),
        person({ is_management: true }),
      );
      expect(decision()).toBeNull();
      expect(textOf(page)).not.toContain('Decisão da Gestão');
      expect(textOf(page)).not.toContain('Só a Gestão vê esta parte.');
    });
  });

  /** The confirmation of the system, not of the browser (D-38). */
  function dialog() {
    return page.querySelector<HTMLElement>('[role=dialog]');
  }

  /** The focus only moves inside the document. */
  function attach() {
    document.body.appendChild(harness.fixture.nativeElement);
    onTestFinished(() => harness.fixture.nativeElement.remove());
  }

  it('publishes after the confirmation', async () => {
    await open(ideaDetail());
    await answerEvaluation(null);
    attach();
    buttonNamed(page, 'Publicar').click();
    await settle(harness.fixture);
    expect(textOf(dialog()!.querySelector('h2')!)).toBe('Publicar a ideia?');
    expect(textOf(dialog()!)).toContain('não poderá mais ser editada');
    TestBed.inject(HttpTestingController).verify();
    buttonNamed(dialog()!, 'Publicar').click();
    (await nextRequest('POST', '/ideas/i1/publish')).flush(ideaDetail(PUBLISHED));
    await vi.waitFor(() => expect(textOf(page)).toContain('Em avaliação'));
    expect(() => buttonNamed(page, 'Publicar')).toThrow();
    // The button that opened the dialog is gone.
    expect(dialog()).toBeNull();
    expect(document.activeElement).toBe(page.querySelector('h1'));
  });

  it('deletes the draft after the confirmation', async () => {
    await open(ideaDetail());
    await answerEvaluation(null);
    buttonNamed(page, 'Excluir rascunho').click();
    await settle(harness.fixture);
    expect(textOf(dialog()!.querySelector('h2')!)).toBe('Excluir o rascunho?');
    expect(textOf(dialog()!)).toContain('Ele e os anexos serão apagados, sem volta.');
    TestBed.inject(HttpTestingController).verify();
    buttonNamed(dialog()!, 'Excluir').click();
    (await nextRequest('DELETE', '/ideas/i1')).flush(null, { status: 204, statusText: '' });
    await vi.waitFor(() => expect(TestBed.inject(Router).url).toBe('/minhas-ideias'));
  });

  describe.each([
    ['Publicar', 'Publicar', 'POST', '/ideas/i1/publish'],
    ['Excluir rascunho', 'Excluir', 'DELETE', '/ideas/i1'],
  ])('confirmation of "%s" (D-38)', (action, confirm, method, path) => {
    it('sends nothing when the person gives up, and gives the focus back', async () => {
      await open(ideaDetail());
      await answerEvaluation(null);
      attach();
      const button = buttonNamed(page, action);
      button.focus();
      button.click();
      await settle(harness.fixture);
      buttonNamed(dialog()!, 'Cancelar').click();
      await settle(harness.fixture);
      expect(dialog()).toBeNull();
      expect(document.activeElement).toBe(button);
      TestBed.inject(HttpTestingController).verify();
    });

    it('shows the refusal of the server inside the dialog, once', async () => {
      await open(ideaDetail());
      await answerEvaluation(null);
      buttonNamed(page, action).click();
      await settle(harness.fixture);
      buttonNamed(dialog()!, confirm).click();
      buttonNamed(dialog()!, confirm).click(); // a second click while it is sent
      const refusal = { code: 'conflict', message: 'Recusado pelo servidor.' };
      (await nextRequest(method, path)).flush(refusal, { status: 409, statusText: '' });
      await settle(harness.fixture);
      TestBed.inject(HttpTestingController).verify();
      const alerts = [...page.querySelectorAll<HTMLElement>('[role=alert]')];
      expect(alerts.map(textOf)).toEqual(['Recusado pelo servidor.']);
      expect(dialog()!.contains(alerts[0])).toBe(true);
      // Opened again, the old refusal is gone.
      buttonNamed(dialog()!, 'Cancelar').click();
      await settle(harness.fixture);
      buttonNamed(page, action).click();
      await settle(harness.fixture);
      expect(page.querySelector('[role=alert]')).toBeNull();
    });
  });

  it('puts "Próximo passo" right after the description of a draft (D-37, R206)', async () => {
    await open(ideaDetail({ attachments: [attachment()] }));
    await answerEvaluation(null);
    const blocks = [
      '[data-description]',
      '[data-next-step]',
      'app-attachments',
      'app-ai-evaluation',
    ].map((selector) => page.querySelector<HTMLElement>(selector)!);
    expect(blocks).not.toContain(null);
    const inPage = [...page.querySelectorAll('*')].filter((item) =>
      blocks.includes(item as HTMLElement),
    );
    expect(inPage).toEqual(blocks);
    expect(blocks[0].querySelector('a, button, [tabindex]')).toBeNull();
    const actions = [...blocks[1].querySelectorAll<HTMLElement>('a, button')].map(textOf);
    expect(actions).toEqual(['Publicar', 'Editar', 'Excluir rascunho']);
    const publish = buttonNamed(blocks[1], 'Publicar');
    const notice = page.querySelector<HTMLElement>(`#${publish.getAttribute('aria-describedby')}`)!;
    expect(textOf(notice)).toContain('A avaliação da IA não é necessária.');
    expect(page.querySelector('app-vote-panel')).toBeNull();
  });

  describe('evaluation of the AI', () => {
    const panel = () => page.querySelector<HTMLElement>('app-ai-evaluation')!;

    it('says who sees it, also before any evaluation (D-63)', async () => {
      await open(ideaDetail());
      await answerEvaluation(null);
      expect(textOf(panel())).toContain('Só o autor e o Laboratório veem esta parte.');
    });

    it('keeps the line breaks of the suggestions, as one text (D-31)', async () => {
      const suggestions = 'Conte as pessoas.\n\n- Diga quem cuida.\n- Explique o piloto.';
      await open(ideaDetail());
      await answerEvaluation({ ...DONE, suggestions });
      const text = [...panel().querySelectorAll('p')].find((p) => p.textContent === suggestions)!;
      expect(text.classList).toContain('whitespace-pre-wrap');
      expect(panel().querySelector('li')).toBeNull();
    });

    it('writes each score in number beside its bar (FR-217)', async () => {
      await open(ideaDetail());
      await answerEvaluation(DONE);
      const scores = [...panel().querySelectorAll<HTMLElement>('dl > div')];
      const texts = scores.map((score) =>
        [...score.querySelectorAll<HTMLElement>('dt, dd')].map(textOf),
      );
      expect(texts).toEqual([
        ['Custo', '4 de 5 5 = muito barato'],
        ['Viabilidade técnica', '0 de 5 5 = muito viável'],
        ['Execução', '5 de 5 5 = rápida de executar'],
      ]);
      const widths = scores.map(
        (score) => score.querySelector<HTMLElement>('app-meter [data-bar]')!.style.width,
      );
      expect(widths).toEqual(['80%', '0%', '100%']);
    });

    it('gives the disclaimer right before the scores (Princípio II)', async () => {
      await open(ideaDetail());
      await answerEvaluation(DONE);
      expect(panel().querySelector('app-ai-disclaimer + dl')).not.toBeNull();
    });

    it('names what was not considered and the external provider (D-78)', async () => {
      await open(ideaDetail());
      await answerEvaluation({ ...DONE, skipped_attachments: ['demo.mp4', 'foto.png'] });
      expect(textOf(panel())).toContain('Anexos que a IA não considerou:');
      expect([...panel().querySelectorAll('li')].map(textOf)).toEqual(['demo.mp4', 'foto.png']);
      const again = buttonNamed(panel(), 'Enviar de novo para a IA');
      const notice = page.querySelector<HTMLElement>(`#${again.getAttribute('aria-describedby')}`)!;
      expect(textOf(notice)).toContain(CONFIG.ai_provider_notice);
    });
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
      await open(ideaDetail());
      await answerEvaluation(null);
      const title = ideaDetail().title;
      expect(top()).toEqual([title, 'Início / Minhas ideias / Rascunho', '/minhas-ideias']);
      buttonNamed(page, 'Publicar').click();
      await settle(harness.fixture);
      buttonNamed(dialog()!, 'Publicar').click();
      (await nextRequest('POST', '/ideas/i1/publish')).flush(ideaDetail(PUBLISHED));
      await settle(harness.fixture);
      expect(top()).toEqual([title, 'Início / Catálogo / Ideia', '/ideias']);
    });
  });
});
