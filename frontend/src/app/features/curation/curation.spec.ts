import { HttpTestingController } from '@angular/common/http/testing';
import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';

import { buttonNamed, ideaDetail, nextRequest, settle, textOf } from '../../../testing/ideas';
import { httpProviders, person } from '../../../testing/session';
import { Announcer } from '../../core/announcer';
import { IdeaComment, IdeaDetail, StatusChange } from '../../core/api.types';
import { SessionService } from '../../core/session';
import { Comments } from '../idea/comments/comments';
import { Curation } from './curation';

const IN_REVIEW: Partial<IdeaDetail> = {
  status: 'IN_REVIEW',
  editable: false,
  content_version: null,
  published_at: '2026-12-18T15:00:00Z',
  voting_open: true,
  discussion_open: true,
  author: { id: 'a9', name: 'Autora Nove' },
  allowed_transitions: ['REVIEW_CLOSED', 'SENT_TO_MANAGEMENT'],
};

function change(overrides: Partial<StatusChange> = {}): StatusChange {
  return {
    from_status: 'DRAFT',
    to_status: 'IN_REVIEW',
    actor: { id: 'a9', name: 'Autora Nove' },
    actor_role: 'AUTHOR',
    actor_is_author: true,
    is_revert: false,
    justification: null,
    created_at: '2026-12-18T15:00:00Z',
    ...overrides,
  };
}

@Component({
  imports: [Curation],
  template: `<app-curation [idea]="idea()" (refreshed)="idea.set($event)" />`,
})
class Host {
  readonly idea = signal<IdeaDetail>(ideaDetail(IN_REVIEW));
}

describe('Curation', () => {
  let page: HTMLElement;
  let fixture: ReturnType<typeof TestBed.createComponent<Host>>;

  async function open(overrides: Partial<IdeaDetail> = {}, history: StatusChange[] = [change()]) {
    TestBed.configureTestingModule({ providers: httpProviders });
    TestBed.inject(SessionService).me.set(person({ is_lab: true }));
    fixture = TestBed.createComponent(Host);
    fixture.componentInstance.idea.set(ideaDetail({ ...IN_REVIEW, ...overrides }));
    page = fixture.nativeElement;
    document.body.appendChild(page); // focus needs a node in the document
    (await nextRequest('GET', '/ideas/i1/status-history')).flush(history);
    await settle(fixture);
  }

  afterEach(() => page?.remove());

  const dialog = () => page.querySelector<HTMLElement>('[role=dialog]');
  const justification = () => dialog()!.querySelector<HTMLTextAreaElement>('textarea')!;
  const write = (text: string) => {
    justification().value = text;
    justification().dispatchEvent(new Event('input'));
    fixture.detectChanges();
  };
  const press = (key: string, options: KeyboardEventInit = {}) => {
    dialog()!.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, ...options }));
    fixture.detectChanges();
  };
  async function openDialog(name: string) {
    const trigger = buttonNamed(page, name);
    trigger.focus();
    trigger.click();
    await settle(fixture);
    return trigger;
  }

  it('offers only the transitions the server allows, and no revert without one', async () => {
    await open();
    expect(buttonNamed(page, 'Encerrar a avaliação')).toBeTruthy();
    expect(buttonNamed(page, 'Levar à gestão')).toBeTruthy();
    for (const name of ['Arquivar', 'Priorizada', 'Em execução', 'Implantada', 'Desfazer']) {
      expect(() => buttonNamed(page, name)).toThrow();
    }
  });

  it('asks for confirmation before a change of status, and cancelling sends nothing', async () => {
    await open();
    const trigger = await openDialog('Encerrar a avaliação');
    expect(dialog()).not.toBeNull();
    expect(dialog()!.getAttribute('aria-modal')).toBe('true');
    const heading = page.querySelector(`#${dialog()!.getAttribute('aria-labelledby')}`)!;
    expect(textOf(heading as HTMLElement)).toContain('Encerrar a avaliação');
    const description = page.querySelector(`#${dialog()!.getAttribute('aria-describedby')}`)!;
    expect(textOf(description as HTMLElement)).toMatch(
      /Em avaliação.*Avaliação encerrada.*votação será encerrada.*autor passará a ser exibido/,
    );

    buttonNamed(dialog()!, 'Cancelar').click();
    await settle(fixture);
    expect(dialog()).toBeNull();
    expect(document.activeElement).toBe(trigger);
    TestBed.inject(HttpTestingController).verify();
  });

  it('closes with Escape and keeps the focus inside while open', async () => {
    await open();
    await openDialog('Levar à gestão');
    const buttons = [...dialog()!.querySelectorAll('button')];
    expect(buttons.includes(document.activeElement as HTMLButtonElement)).toBe(true);
    buttons.at(-1)!.focus();
    press('Tab');
    expect(document.activeElement).toBe(buttons[0]);
    press('Tab', { shiftKey: true });
    expect(document.activeElement).toBe(buttons.at(-1));
    press('Escape');
    await settle(fixture);
    expect(dialog()).toBeNull();
  });

  it('changes the status after the confirmation and shows the new state', async () => {
    await open();
    await openDialog('Encerrar a avaliação');
    buttonNamed(dialog()!, 'Confirmar').click();
    const request = await nextRequest('POST', '/ideas/i1/transitions');
    expect(request.request.body).toEqual({ to_status: 'REVIEW_CLOSED' });
    request.flush(
      ideaDetail({
        ...IN_REVIEW,
        status: 'REVIEW_CLOSED',
        allowed_transitions: ['SENT_TO_MANAGEMENT', 'ARCHIVED'],
        can_revert: true,
      }),
    );
    (await nextRequest('GET', '/ideas/i1/status-history')).flush([
      change(),
      change({
        from_status: 'IN_REVIEW',
        to_status: 'REVIEW_CLOSED',
        actor: { id: '1', name: 'Servidor Um' },
        actor_role: 'LAB',
        actor_is_author: false,
      }),
    ]);
    await settle(fixture);
    expect(dialog()).toBeNull();
    expect(fixture.componentInstance.idea().status).toBe('REVIEW_CLOSED');
    expect(TestBed.inject(Announcer).message()).toContain('Avaliação encerrada');
    expect(buttonNamed(page, 'Arquivar')).toBeTruthy();
    expect(buttonNamed(page, 'Desfazer a última mudança')).toBeTruthy();
  });

  it('keeps the dialog open with the message of a refusal', async () => {
    await open();
    await openDialog('Encerrar a avaliação');
    buttonNamed(dialog()!, 'Confirmar').click();
    (await nextRequest('POST', '/ideas/i1/transitions')).flush(
      { code: 'invalid_transition', message: 'Esta mudança de status não é permitida.' },
      { status: 409, statusText: 'Conflict' },
    );
    await settle(fixture);
    expect(textOf(dialog()!)).toContain('Esta mudança de status não é permitida.');
    expect(dialog()!.querySelector('[role=alert]')).not.toBeNull();
  });

  it('demands a justification to revert (FR-088)', async () => {
    await open({ status: 'REVIEW_CLOSED', allowed_transitions: [], can_revert: true });
    await openDialog('Desfazer a última mudança');
    expect(document.activeElement).toBe(justification());
    expect(justification().required).toBe(true);

    write('   ');
    buttonNamed(dialog()!, 'Confirmar').click();
    await settle(fixture);
    expect(textOf(dialog()!)).toContain('Informe a justificativa');
    TestBed.inject(HttpTestingController).verify();

    write('  Encerrada por engano.  ');
    buttonNamed(dialog()!, 'Confirmar').click();
    const request = await nextRequest('POST', '/ideas/i1/transitions/revert');
    expect(request.request.body).toEqual({ justification: 'Encerrada por engano.' });
  });

  it('reminds the Laboratório not to reveal the author, without a click (FR-063)', async () => {
    await open();
    await openDialog('Ocultar a ideia');
    const reminder = page.querySelector(`#${justification().getAttribute('aria-describedby')}`)!;
    expect(textOf(reminder as HTMLElement)).toMatch(/Não divulgue quem é o autor/);
  });

  it('shows no reminder once the review is closed', async () => {
    await open({ status: 'REVIEW_CLOSED', allowed_transitions: [] });
    await openDialog('Ocultar a ideia');
    expect(textOf(dialog()!)).not.toMatch(/Não divulgue/);
  });

  it('hides the idea with a required justification (FR-074)', async () => {
    await open();
    await openDialog('Ocultar a ideia');
    buttonNamed(dialog()!, 'Ocultar').click();
    await settle(fixture);
    expect(textOf(dialog()!)).toContain('Informe a justificativa');
    write('Traz dados pessoais de terceiros.');
    buttonNamed(dialog()!, 'Ocultar').click();
    const request = await nextRequest('POST', '/ideas/i1/hide');
    expect(request.request.body).toEqual({ justification: 'Traz dados pessoais de terceiros.' });
  });

  it('on a hidden idea, offers only to restore it, with an optional justification', async () => {
    await open({ is_hidden: true, allowed_transitions: [], can_revert: false });
    expect(textOf(page)).toMatch(/Restaure a ideia antes de mudar o status/);
    expect(() => buttonNamed(page, 'Encerrar')).toThrow();
    expect(() => buttonNamed(page, 'Ocultar a ideia')).toThrow();
    await openDialog('Restaurar a ideia');
    expect(justification().required).toBe(false);
    buttonNamed(dialog()!, 'Restaurar').click();
    const request = await nextRequest('POST', '/ideas/i1/restore');
    expect(request.request.body).toEqual({ justification: null });
  });

  it('shows the history with who acted, in which role, and the justification', async () => {
    await open({}, [
      change(),
      change({
        from_status: 'IN_REVIEW',
        to_status: 'REVIEW_CLOSED',
        actor: { id: '7', name: 'Membro Sete' },
        actor_role: 'LAB',
        actor_is_author: false,
        created_at: '2026-12-19T15:00:00Z',
      }),
      change({
        from_status: 'REVIEW_CLOSED',
        to_status: 'IN_REVIEW',
        actor: { id: '7', name: 'Membro Sete' },
        actor_role: 'LAB',
        actor_is_author: false,
        is_revert: true,
        justification: 'Encerrada por engano.',
        created_at: '2026-12-20T15:00:00Z',
      }),
    ]);
    const rows = [...page.querySelectorAll<HTMLElement>('[data-history] li')].map(textOf);
    expect(rows).toHaveLength(3);
    expect(rows[0]).toMatch(/Rascunho → Em avaliação.*Autora Nove.*autor/);
    expect(rows[1]).toMatch(/Em avaliação → Avaliação encerrada.*Membro Sete.*Laboratório/);
    expect(rows[2]).toMatch(/Mudança desfeita.*Encerrada por engano\./);
  });

  it('says who sees it, also on a hidden idea (D-63)', async () => {
    await open({ is_hidden: true, allowed_transitions: [], can_revert: false });
    const panel = page.querySelector<HTMLElement>('section[aria-labelledby=curadoria]')!;
    expect(textOf(panel)).toContain('Só o Laboratório vê esta parte.');
  });

  it('tells in the history when the Laboratório acted on its own idea (D-81)', async () => {
    const own = {
      from_status: 'IN_REVIEW',
      to_status: 'REVIEW_CLOSED',
      actor_role: 'LAB',
    } as const;
    await open({}, [change(), change(own), change({ ...own, actor_is_author: false })]);
    const rows = [...page.querySelectorAll<HTMLElement>('[data-history] li')].map(textOf);
    expect(rows[0]).toContain('(autor da ideia)');
    expect(rows[1]).toContain('(Laboratório de Inovação, autor da ideia)');
    expect(rows[2]).toContain('(Laboratório de Inovação)');
  });

  it('gives the change first in the history, then the date with who did it (D-96)', async () => {
    await open();
    expect(textOf(page.querySelector<HTMLElement>('[data-history] li')!)).toMatch(
      /^Rascunho → Em avaliação\s*18\/12\/2026 · por Autora Nove \(autor da ideia\)$/,
    );
  });

  it('keeps the history a list for the screen readers that ignore one without markers', async () => {
    await open();
    expect(page.querySelector('ol[data-history]')!.getAttribute('role')).toBe('list');
  });

  it('takes the focus to the title of the panel, as the button that was used is gone', async () => {
    await open();
    await openDialog('Encerrar a avaliação');
    buttonNamed(dialog()!, 'Confirmar').click();
    (await nextRequest('POST', '/ideas/i1/transitions')).flush(
      ideaDetail({
        ...IN_REVIEW,
        status: 'REVIEW_CLOSED',
        allowed_transitions: ['ARCHIVED', 'SENT_TO_MANAGEMENT'],
        can_revert: true,
      }),
    );
    (await nextRequest('GET', '/ideas/i1/status-history')).flush([change()]);
    await settle(fixture);
    expect(document.activeElement).toBe(page.querySelector('h2#curadoria'));
  });

  it('puts what moves the idea on before archiving (D-95), and hiding last and set apart', async () => {
    await open({
      status: 'REVIEW_CLOSED',
      allowed_transitions: ['ARCHIVED', 'SENT_TO_MANAGEMENT'],
      can_revert: true,
    });
    const actions = [...page.querySelectorAll<HTMLElement>('[data-actions] button')];
    expect(actions.map(textOf)).toEqual([
      'Levar à gestão',
      'Arquivar',
      'Desfazer a última mudança',
      'Ocultar a ideia',
    ]);
    expect(actions.map((action) => action.classList.contains('button-danger'))).toEqual([
      false,
      false,
      false,
      true,
    ]);
  });
});

describe('Comment moderation', () => {
  let page: HTMLElement;
  let fixture: ReturnType<typeof TestBed.createComponent<CommentsHost>>;

  @Component({
    imports: [Comments],
    template: `<app-comments [idea]="idea" />`,
  })
  class CommentsHost {
    readonly idea = ideaDetail(IN_REVIEW);
  }

  function comment(overrides: Partial<IdeaComment> & { id: string }): IdeaComment {
    return {
      parent_id: null,
      hidden: false,
      author: { id: `u-${overrides.id}`, name: `Pessoa ${overrides.id}` },
      text: `Texto ${overrides.id}`,
      created_at: '2026-12-18T15:00:00Z',
      replies: [],
      ...overrides,
    };
  }

  async function open(tree: IdeaComment[], me = person({ is_lab: true })) {
    TestBed.configureTestingModule({ providers: httpProviders });
    TestBed.inject(SessionService).me.set(me);
    fixture = TestBed.createComponent(CommentsHost);
    page = fixture.nativeElement;
    document.body.appendChild(page);
    (await nextRequest('GET', '/ideas/i1/comments')).flush(tree);
    await settle(fixture);
  }

  afterEach(() => page?.remove());

  const dialog = () => page.querySelector<HTMLElement>('[role=dialog]');

  it('offers no moderation to people outside the Laboratório', async () => {
    await open([comment({ id: 'a' })], person());
    expect(() => buttonNamed(page, 'Ocultar comentário')).toThrow();
  });

  it('hides a comment with a justification and shows the discussion again', async () => {
    await open([comment({ id: 'a' })]);
    buttonNamed(page, 'Ocultar comentário').click();
    await settle(fixture);
    const field = dialog()!.querySelector<HTMLTextAreaElement>('textarea')!;
    expect(field.required).toBe(true);
    const reminder = page.querySelector(`#${field.getAttribute('aria-describedby')}`)!;
    expect(textOf(reminder as HTMLElement)).toMatch(/Não divulgue quem é o autor/);

    field.value = 'Ofensivo.';
    field.dispatchEvent(new Event('input'));
    buttonNamed(dialog()!, 'Ocultar').click();
    const request = await nextRequest('POST', '/comments/a/hide');
    expect(request.request.body).toEqual({ justification: 'Ofensivo.' });
    request.flush(comment({ id: 'a', hidden: true }));
    (await nextRequest('GET', '/ideas/i1/comments')).flush([comment({ id: 'a', hidden: true })]);
    await settle(fixture);
    expect(dialog()).toBeNull();
    expect(textOf(page)).toContain('Comentário ocultado pela moderação');
    expect(buttonNamed(page, 'Restaurar comentário')).toBeTruthy();
  });

  it('restores a hidden comment', async () => {
    await open([comment({ id: 'a', hidden: true })]);
    buttonNamed(page, 'Restaurar comentário').click();
    await settle(fixture);
    buttonNamed(dialog()!, 'Restaurar').click();
    const request = await nextRequest('POST', '/comments/a/restore');
    expect(request.request.body).toEqual({ justification: null });
  });
});
