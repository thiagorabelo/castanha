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
});
