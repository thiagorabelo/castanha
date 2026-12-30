import { HttpTestingController } from '@angular/common/http/testing';
import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import {
  attachment,
  buttonNamed,
  choose,
  evaluation,
  fileOf,
  ideaDetail,
  nextRequest,
  settle,
  textOf,
} from '../../../testing/ideas';
import { CONFIG, httpProviders, person } from '../../../testing/session';
import { SessionService } from '../../core/session';
import { Notices } from '../../core/notices';
import { IdeaEditor } from './idea-editor';

@Component({ template: 'página da ideia' })
class IdeaPageStub {}

@Component({ selector: 'app-my-ideas-stub', template: 'minhas ideias' })
class MyIdeasStub {}

const PDF = fileOf('a.pdf', 'application/pdf');
const CANCELLED = /pedido de avaliação da IA foi cancelado/;

describe('IdeaEditor', () => {
  let harness: RouterTestingHarness;
  let page: HTMLElement;

  async function open(url: string) {
    TestBed.configureTestingModule({
      providers: [
        ...httpProviders,
        provideRouter(
          [
            { path: 'ideias/nova', component: IdeaEditor },
            { path: 'ideias/:id/editar', component: IdeaEditor },
            { path: 'ideias/:id', component: IdeaPageStub },
            { path: 'minhas-ideias', component: MyIdeasStub },
          ],
          withComponentInputBinding(),
        ),
      ],
    });
    const session = TestBed.inject(SessionService);
    session.config.set(CONFIG);
    session.me.set(person());
    harness = await RouterTestingHarness.create(url);
    page = harness.routeNativeElement!;
  }

  async function openDraft(overrides = {}) {
    await open('/ideias/i1/editar');
    (await nextRequest('GET', '/ideas/i1')).flush(ideaDetail(overrides));
    await stable();
  }

  async function stable() {
    await settle(harness.fixture);
  }

  function type(selector: string, value: string) {
    const field = page.querySelector<HTMLInputElement>(selector)!;
    field.value = value;
    field.dispatchEvent(new Event('input'));
  }

  function fillIn() {
    type('#titulo', 'Painel de filas');
    type('#descricao', 'Mostra a espera.');
  }

  function aiBox() {
    return page.querySelector<HTMLInputElement>('input[type=checkbox]')!;
  }

  async function save() {
    await stable();
    buttonNamed(page, 'Salvar rascunho').click();
  }

  async function atIdeaPage() {
    await vi.waitFor(() => expect(TestBed.inject(Router).url).toBe('/ideias/i1'));
    TestBed.inject(HttpTestingController).verify();
    return TestBed.inject(Notices).take();
  }

  it('asks only for title, description, files and the AI, already checked', async () => {
    await open('/ideias/nova');
    const fields = [...page.querySelectorAll<HTMLInputElement>('input, textarea, select')];
    expect(fields.map((field) => field.type)).toEqual(['text', 'textarea', 'file', 'checkbox']);
    expect(aiBox().checked).toBe(true);
  });

  it('shows the fixed notices tied to the fields', async () => {
    await open('/ideias/nova');
    const description = (selector: string) =>
      page
        .querySelector(selector)!
        .getAttribute('aria-describedby')!
        .split(' ')
        .map((id) => textOf(page.querySelector(`#${id}`)!))
        .join(' ');
    for (const field of ['#titulo', '#descricao', 'input[type=file]']) {
      expect(description(field)).toMatch(/não inclua seu nome/i);
    }
    expect(description('#descricao')).toMatch(/Laboratório de Inovação.*votação termina/);
    expect(description('input[type=checkbox]')).toMatch(/provedor externo ao TRE/);
    expect(description('input[type=checkbox]')).toContain(CONFIG.ai_provider_notice);
  });

  it('tells that only the Laboratório sees the author during the voting (FR-310)', async () => {
    await open('/ideias/nova');
    expect(textOf(page.querySelector('#aviso-autor')!)).toContain(
      'Durante a votação, só o Laboratório de Inovação. Seu nome é revelado a todos quando a votação termina.',
    );
    expect(textOf(page)).not.toMatch(/\bTI\b|\badmin\b|painel de/i);
  });

  it('saves, then attaches, and only then asks for the evaluation', async () => {
    await open('/ideias/nova');
    fillIn();
    choose(page, PDF, fileOf('b.mp4', 'video/mp4'));
    await save();

    const create = await nextRequest('POST', '/ideas');
    expect(create.request.body).toEqual({
      title: 'Painel de filas',
      description: 'Mostra a espera.',
    });
    TestBed.inject(HttpTestingController).verify(); // one step at a time
    create.flush(ideaDetail());

    const first = await nextRequest('POST', '/ideas/i1/attachments');
    expect((first.request.body as FormData).get('file')).toMatchObject({ name: 'a.pdf' });
    TestBed.inject(HttpTestingController).verify();
    first.flush({ ...attachment(), warnings: ['SIGNATURE_REMOVED'], evaluation_cancelled: false });
    (await nextRequest('POST', '/ideas/i1/attachments')).flush({
      ...attachment({ id: 'a2' }),
      warnings: ['VIDEO_METADATA_KEPT'],
      evaluation_cancelled: false,
    });

    (await nextRequest('POST', '/ideas/i1/ai-evaluation')).flush(evaluation());
    const notices = (await atIdeaPage()).join(' ');
    expect(notices).toMatch(/assinatura digital.*removida/);
    expect(notices).not.toMatch(CANCELLED);
  });

  it('asks nothing to the AI when the box is unchecked', async () => {
    await open('/ideias/nova');
    fillIn();
    aiBox().click();
    await save();
    (await nextRequest('POST', '/ideas')).flush(ideaDetail());
    await atIdeaPage();
  });

  it('requires title and description', async () => {
    await open('/ideias/nova');
    type('#titulo', '   ');
    await save();
    await stable();
    TestBed.inject(HttpTestingController).verify();
    const title = page.querySelector<HTMLInputElement>('#titulo')!;
    expect(title.getAttribute('aria-invalid')).toBe('true');
    expect(textOf(page)).toContain('Informe o título');
    expect(textOf(page)).toContain('Informe a descrição');
  });

  it('keeps the draft and the refused file when an attachment fails', async () => {
    await open('/ideias/nova');
    fillIn();
    choose(page, PDF);
    await save();
    (await nextRequest('POST', '/ideas')).flush(ideaDetail());
    (await nextRequest('POST', '/ideas/i1/attachments')).flush(
      { code: 'metadata_not_removable', message: 'O PDF tem senha.' },
      { status: 422, statusText: '' },
    );
    await vi.waitFor(() => expect(page.querySelector('[role=alert]')).not.toBeNull());
    const alert = textOf(page.querySelector('[role=alert]')!);
    expect(alert).toContain('O rascunho foi salvo');
    expect(alert).toContain('a.pdf');
    expect(alert).toContain('O PDF tem senha.');
    TestBed.inject(HttpTestingController).verify(); // the AI was not asked

    // Without the file, saving again updates the same draft.
    buttonNamed(page, 'Retirar a.pdf').click();
    await save();
    (await nextRequest('PATCH', '/ideas/i1')).flush({
      ...ideaDetail(),
      evaluation_cancelled: false,
    });
    (await nextRequest('POST', '/ideas/i1/ai-evaluation')).flush(evaluation());
    await atIdeaPage();
  });

  it('keeps the draft when the request to the AI fails', async () => {
    await open('/ideias/nova');
    fillIn();
    await save();
    (await nextRequest('POST', '/ideas')).flush(ideaDetail());
    (await nextRequest('POST', '/ideas/i1/ai-evaluation')).flush(
      {},
      { status: 500, statusText: '' },
    );
    expect((await atIdeaPage()).join(' ')).toMatch(/rascunho foi salvo.*pedido à IA não/);
  });

  it('keeps the text when saving fails', async () => {
    await open('/ideias/nova');
    fillIn();
    await save();
    (await nextRequest('POST', '/ideas')).flush({}, { status: 401, statusText: '' });
    await vi.waitFor(() => expect(page.querySelector('[role=alert]')).not.toBeNull());
    expect(page.querySelector<HTMLInputElement>('#titulo')!.value).toBe('Painel de filas');
    expect(page.querySelector<HTMLTextAreaElement>('#descricao')!.value).toBe('Mostra a espera.');
  });

  it('opens a draft with its text and attachments', async () => {
    await openDraft({ attachments: [attachment()] });
    expect(page.querySelector<HTMLInputElement>('#titulo')!.value).toBe('Painel de filas');
    expect(textOf(page)).toContain('proposta.pdf');
    buttonNamed(page, 'Excluir proposta.pdf').click();
    (await nextRequest('DELETE', '/ideas/i1/attachments/a1')).flush({ evaluation_cancelled: true });
    await vi.waitFor(() => expect(textOf(page)).not.toContain('proposta.pdf'));
    expect(textOf(page)).toMatch(CANCELLED);
  });

  it('does not open a published idea for editing', async () => {
    await openDraft({ status: 'IN_REVIEW', editable: false });
    expect(page.querySelector('form')).toBeNull();
    expect(textOf(page)).toContain('não pode mais ser alterada');
  });

  it.each([
    ['tells that the request was cancelled when no other is made', false, true],
    ['says nothing about it when a new request is made', true, false],
  ])('%s', async (_name, askAgain, told) => {
    await openDraft();
    type('#descricao', 'Outro texto.');
    if (!askAgain) {
      aiBox().click();
    }
    await save();
    (await nextRequest('PATCH', '/ideas/i1')).flush({
      ...ideaDetail(),
      evaluation_cancelled: true,
    });
    if (askAgain) {
      (await nextRequest('POST', '/ideas/i1/ai-evaluation')).flush(evaluation());
    }
    expect(CANCELLED.test((await atIdeaPage()).join(' '))).toBe(told);
  });

  /** What the screen reader says about a field besides its name. */
  function descriptionOf(field: Element) {
    const ids = field.getAttribute('aria-describedby')!.split(' ');
    return ids.map((id) => textOf(page.querySelector(`#${id}`)!)).join(' ');
  }

  describe('the notices and the fields', () => {
    it('keeps the three notices in sight, before the form (D-41, D-60)', async () => {
      await open('/ideias/nova');
      const aside = page.querySelector('aside')!;
      expect(textOf(aside.querySelector('h2')!)).toBe('Antes de escrever');
      expect([...aside.querySelectorAll('h3')].map(textOf)).toEqual([
        'Não inclua dados pessoais',
        'Quem vê que a ideia é sua',
        'Salvar não publica',
      ]);
      expect(textOf(aside)).toContain(
        'A ideia fica em rascunho, e só você a vê. Você publica quando quiser.',
      );
      expect(aside.querySelector('button, a, details, [hidden]')).toBeNull();
      const follows = aside.compareDocumentPosition(page.querySelector('form')!);
      expect(follows & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    });

    it('says that the AI is optional, with the box checked (D-39, D-61)', async () => {
      await open('/ideias/nova');
      expect(aiBox().checked).toBe(true);
      expect(descriptionOf(aiBox())).toMatch(
        /^É opcional e serve só de orientação\. O título, a descrição/,
      );
    });

    it('leaves the limit of the description to the counter (D-42)', async () => {
      await open('/ideias/nova');
      expect(textOf(page.querySelector('#descricao-dica')!)).toBe(
        'Conte o problema e a sua proposta.',
      );
    });

    it('counts the characters without the screen reader speaking (D-58)', async () => {
      await open('/ideias/nova');
      const counters = () => ['#titulo-contador', '#descricao-contador'].map(textIn);
      const textIn = (selector: string) => textOf(page.querySelector(selector)!);
      expect(counters()).toEqual(['0 de 150 caracteres', '0 de 10.000 caracteres']);
      type('#titulo', 'Painel');
      type('#descricao', 'a'.repeat(1234));
      await stable();
      expect(counters()).toEqual(['6 de 150 caracteres', '1.234 de 10.000 caracteres']);
      for (const id of ['titulo-contador', 'descricao-contador']) {
        expect(page.querySelector(`#${id}`)!.closest('[aria-live], [role=status]')).toBeNull();
        expect(page.querySelector(`[aria-describedby~="${id}"]`)).toBeNull();
      }
    });

    it('tells the limits in the description of the fields (D-94)', async () => {
      await open('/ideias/nova');
      for (const [selector, limit] of [
        ['#titulo', 'Até 150 caracteres.'],
        ['#descricao', 'Até 10.000 caracteres.'],
      ]) {
        const field = page.querySelector(selector)!;
        expect(descriptionOf(field)).toContain(limit);
        const hidden = [...page.querySelectorAll('.sr-only')].map((item) =>
          textOf(item as HTMLElement),
        );
        expect(hidden).toContain(limit);
      }
    });

    it('counts the text of a draft', async () => {
      await openDraft();
      expect(textOf(page)).toContain('15 de 150 caracteres');
    });
  });

  describe('attachments already sent', () => {
    const WARNING = 'Excluir apaga o anexo na hora, mesmo que você não salve o rascunho.';

    it('warns that "Excluir" acts at once (D-44, D-91)', async () => {
      await openDraft({ attachments: [attachment()] });
      expect(textOf(page)).toContain('Anexos já enviados');
      expect(textOf(page)).toContain(WARNING);
      expect(descriptionOf(buttonNamed(page, 'Excluir proposta.pdf'))).toBe(WARNING);
    });

    it('says nothing without attachments', async () => {
      await openDraft();
      expect(textOf(page)).not.toContain('Anexos já enviados');
      expect(textOf(page)).not.toContain(WARNING);
    });
  });

  it('tells each step while saving (D-83)', async () => {
    await open('/ideias/nova');
    fillIn();
    choose(page, PDF);
    await save();
    const step = () => textOf(page.querySelector('form [role=status]')!);
    const create = await nextRequest('POST', '/ideas');
    await stable();
    expect(step()).toBe('Salvando o rascunho…');
    expect(buttonNamed(page, 'Salvar rascunho').getAttribute('aria-disabled')).toBe('true');
    create.flush(ideaDetail());
    const attach = await nextRequest('POST', '/ideas/i1/attachments');
    await stable();
    expect(step()).toBe('Enviando a.pdf…');
    attach.flush({ ...attachment(), warnings: [], evaluation_cancelled: false });
    const ask = await nextRequest('POST', '/ideas/i1/ai-evaluation');
    await stable();
    expect(step()).toBe('Pedindo a avaliação da IA…');
    ask.flush(evaluation());
    await atIdeaPage();
  });

  it('leads from an idea already published to its page (D-83)', async () => {
    await openDraft({ status: 'IN_REVIEW', editable: false });
    expect(textOf(page)).toContain('Esta ideia já foi publicada e não pode mais ser alterada.');
    const link = [...page.querySelectorAll('a')].find((item) => textOf(item) === 'Ver a ideia')!;
    expect(link.getAttribute('href')).toBe('/ideias/i1');
    expect(page.querySelector('aside')).toBeNull();
  });

  describe('"Cancelar" (D-59, D-89)', () => {
    const dialog = () => page.querySelector<HTMLElement>('[role=dialog]');

    async function cancel() {
      await stable();
      const button = buttonNamed(page, 'Cancelar');
      button.focus();
      button.click();
      await stable();
    }

    async function leaves() {
      await vi.waitFor(() => expect(TestBed.inject(Router).url).toBe('/minhas-ideias'));
      TestBed.inject(HttpTestingController).verify(); // nothing is sent
    }

    function asks() {
      expect(TestBed.inject(Router).url).not.toBe('/minhas-ideias');
      expect(dialog()).not.toBeNull();
    }

    it('leaves at once when nothing was written', async () => {
      await open('/ideias/nova');
      await cancel();
      await leaves();
    });

    it('leaves at once when the draft was not changed', async () => {
      await openDraft({ attachments: [attachment()] });
      await cancel();
      await leaves();
    });

    it('leaves at once when the text was put back as it was saved', async () => {
      await openDraft();
      type('#titulo', 'Outro');
      type('#titulo', 'Painel de filas');
      await cancel();
      await leaves();
    });

    it('does not count the box of the AI', async () => {
      await open('/ideias/nova');
      aiBox().click();
      await cancel();
      await leaves();
    });

    it('asks before losing something, with the texts of its own', async () => {
      await open('/ideias/nova');
      type('#titulo', 'Painel');
      await cancel();
      asks();
      expect(textOf(dialog()!.querySelector('h2')!)).toBe('Descartar o que não foi salvo?');
      expect(textOf(dialog()!)).toContain(
        'O que você escreveu ou anexou e ainda não salvou será perdido.',
      );
      expect([...dialog()!.querySelectorAll('button')].map(textOf)).toEqual([
        'Descartar',
        'Continuar editando',
      ]);
      expect(dialog()!.closest('form')).toBeNull(); // the dialog has a form of its own
    });

    it.each([
      ['the title', () => type('#titulo', 'Outro título')],
      ['the description', () => type('#descricao', 'Outro texto.')],
      ['a text that was erased', () => type('#descricao', '')],
      ['a file to be sent', () => choose(page, PDF)],
    ])('asks because of %s of a draft', async (_name, change) => {
      await openDraft();
      change();
      await cancel();
      asks();
    });

    it('"Continuar editando" keeps the text and the files', async () => {
      await open('/ideias/nova');
      fillIn();
      choose(page, PDF);
      await cancel();
      buttonNamed(dialog()!, 'Continuar editando').click();
      await stable();
      expect(dialog()).toBeNull();
      expect(TestBed.inject(Router).url).toBe('/ideias/nova');
      expect(page.querySelector<HTMLInputElement>('#titulo')!.value).toBe('Painel de filas');
      expect(page.querySelector<HTMLTextAreaElement>('#descricao')!.value).toBe('Mostra a espera.');
      expect(textOf(page)).toContain('a.pdf');
    });

    it('"Descartar" leads to "Minhas ideias"', async () => {
      await open('/ideias/nova');
      fillIn();
      await cancel();
      buttonNamed(dialog()!, 'Descartar').click();
      await leaves();
    });

    it('counts only the file when the text was saved and the file refused', async () => {
      await open('/ideias/nova');
      type('#titulo', ' Painel de filas '); // saved without the spaces around it
      type('#descricao', 'Mostra a espera.');
      choose(page, PDF);
      await save();
      (await nextRequest('POST', '/ideas')).flush(ideaDetail());
      (await nextRequest('POST', '/ideas/i1/attachments')).flush(
        { code: 'metadata_not_removable', message: 'O PDF tem senha.' },
        { status: 422, statusText: '' },
      );
      await vi.waitFor(() => expect(page.querySelector('[role=alert]')).not.toBeNull());
      await cancel();
      asks();
      buttonNamed(dialog()!, 'Continuar editando').click();
      await stable();

      buttonNamed(page, 'Retirar a.pdf').click();
      await cancel();
      await leaves();
    });

    it('does nothing while saving', async () => {
      await open('/ideias/nova');
      fillIn();
      await save();
      const create = await nextRequest('POST', '/ideas');
      await cancel();
      expect(buttonNamed(page, 'Cancelar').getAttribute('aria-disabled')).toBe('true');
      expect(dialog()).toBeNull();
      expect(TestBed.inject(Router).url).toBe('/ideias/nova');
      create.flush(ideaDetail());
      (await nextRequest('POST', '/ideas/i1/ai-evaluation')).flush(evaluation());
      await atIdeaPage();
    });
  });
});
