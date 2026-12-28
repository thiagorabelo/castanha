import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';

import { buttonNamed, ideaDetail, nextRequest, settle, textOf } from '../../../../testing/ideas';
import { httpProviders, person } from '../../../../testing/session';
import { Announcer } from '../../../core/announcer';
import { IdeaComment, IdeaDetail } from '../../../core/api.types';
import { SessionService } from '../../../core/session';
import { Comments } from './comments';

const OPEN: Partial<IdeaDetail> = {
  status: 'IN_REVIEW',
  editable: false,
  voting_open: true,
  discussion_open: true,
};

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

@Component({
  imports: [Comments],
  template: `<app-comments [idea]="idea()" (refreshed)="idea.set($event)" />`,
})
class Host {
  readonly idea = signal<IdeaDetail>(ideaDetail(OPEN));
}

describe('Comments', () => {
  let page: HTMLElement;
  let fixture: ReturnType<typeof TestBed.createComponent<Host>>;

  async function open(
    tree: IdeaComment[] = [],
    overrides: Partial<IdeaDetail> = {},
    me = person(),
  ): Promise<void> {
    TestBed.configureTestingModule({ providers: httpProviders });
    TestBed.inject(SessionService).me.set(me);
    fixture = TestBed.createComponent(Host);
    fixture.componentInstance.idea.set(ideaDetail({ ...OPEN, ...overrides }));
    page = fixture.nativeElement;
    (await nextRequest('GET', '/ideas/i1/comments')).flush(tree);
    await settle(fixture);
  }

  const box = () => page.querySelector<HTMLTextAreaElement>('textarea')!;
  const write = (field: HTMLTextAreaElement, text: string) => {
    field.value = text;
    field.dispatchEvent(new Event('input'));
    fixture.detectChanges();
  };
  const items = () => [...page.querySelectorAll<HTMLElement>('li[data-comment]')];

  it('lists the comments with the name and the date of each, oldest first', async () => {
    await open([comment({ id: 'a' }), comment({ id: 'b', created_at: '2026-12-19T15:00:00Z' })]);
    const [first, second] = items();
    expect(textOf(first)).toContain('Pessoa a');
    expect(textOf(first)).toContain('18/12/2026');
    expect(textOf(first)).toContain('Texto a');
    expect(textOf(second)).toContain('Pessoa b');
    expect(textOf(second)).toContain('19/12/2026');
  });

  it('says so when there is no comment yet', async () => {
    await open([]);
    expect(textOf(page)).toContain('Ainda não há comentários');
  });

  it('nests the replies inside the comment they answer', async () => {
    await open([
      comment({
        id: 'a',
        replies: [
          comment({ id: 'b', parent_id: 'a', replies: [comment({ id: 'c', parent_id: 'b' })] }),
        ],
      }),
    ]);
    const [root] = items();
    expect(root.querySelector(':scope > ul > li[data-comment="b"]')).not.toBeNull();
    expect(
      root.querySelector(':scope > ul > li[data-comment="b"] > ul > li[data-comment="c"]'),
    ).not.toBeNull();
  });

  it('indents two levels and, deeper, keeps the level and says whom it answers', async () => {
    const d = comment({ id: 'd', parent_id: 'c' });
    const c = comment({ id: 'c', parent_id: 'b', replies: [d] });
    const b = comment({ id: 'b', parent_id: 'a', replies: [c] });
    await open([comment({ id: 'a', replies: [b] })]);
    const third = page.querySelector('li[data-comment="c"]')!;
    const fourth = page.querySelector('li[data-comment="d"]')!;
    expect(third.parentElement).toBe(fourth.parentElement);
    expect(fourth.closest('li[data-comment="c"]')).toBeNull();
    expect(textOf(third as HTMLElement)).not.toContain('em resposta a');
    expect(textOf(fourth as HTMLElement)).toContain('em resposta a Pessoa c');
  });

  it('offers "Responder" before "Ocultar comentário" (D-33)', async () => {
    await open([comment({ id: 'a' })], {}, person({ is_lab: true }));
    const names = [...items()[0].querySelectorAll('button')].map(textOf);
    expect(names).toEqual(['Responder a Pessoa a', 'Ocultar comentário de Pessoa a']);
  });

  it('names no one when answering a hidden comment, not even in hidden text (D-35)', async () => {
    await open([comment({ id: 'a', hidden: true, author: null, text: null })]);
    buttonNamed(page, 'Responder a um comentário ocultado').click();
    await settle(fixture);
    const field = page.querySelector<HTMLTextAreaElement>('li[data-comment="a"] textarea')!;
    expect(textOf(page.querySelector<HTMLElement>(`label[for="${field.id}"]`)!)).toBe(
      'Sua resposta a um comentário ocultado',
    );
    expect(page.innerHTML).not.toContain('Pessoa a');
  });

  it('puts nothing on the comments of the author of the idea (FR-042)', async () => {
    const author = { id: 'u-author', name: 'Quem Escreveu' };
    await open([comment({ id: 'a', author }), comment({ id: 'b' })], { author: null });
    const [mine, other] = items();
    const shape = (item: HTMLElement) =>
      textOf(item)
        .replace(/Quem Escreveu|Pessoa b|Texto [ab]/g, '')
        .trim();
    expect(shape(mine)).toBe(shape(other));
    expect(mine.className).toBe(other.className);
    expect(mine.innerHTML.toLowerCase()).not.toMatch(/autor|author/);
  });

  it('shows a hidden comment without text or name, and keeps its replies', async () => {
    await open([
      comment({
        id: 'a',
        hidden: true,
        author: null,
        text: null,
        replies: [comment({ id: 'b', parent_id: 'a' })],
      }),
    ]);
    const [hidden] = items();
    expect(textOf(hidden)).toContain('Comentário ocultado pela moderação');
    expect(textOf(hidden)).toContain('Texto b');
    expect(hidden.querySelectorAll('li[data-comment]').length).toBe(1);
  });

  it('says whom a deep reply answers even when that comment is hidden', async () => {
    const hidden = comment({
      id: 'c',
      parent_id: 'b',
      hidden: true,
      author: null,
      text: null,
      replies: [comment({ id: 'd', parent_id: 'c' })],
    });
    const b = comment({ id: 'b', parent_id: 'a', replies: [hidden] });
    await open([comment({ id: 'a', replies: [b] })]);
    expect(textOf(page.querySelector('li[data-comment="d"]') as HTMLElement)).toContain(
      'em resposta a um comentário ocultado',
    );
  });

  it('shows the text of a hidden comment to the Laboratório, marked as hidden', async () => {
    await open(
      [comment({ id: 'a', hidden: true, text: 'Ofensivo' })],
      {},
      person({ is_lab: true }),
    );
    const [item] = items();
    expect(textOf(item)).toContain('Ofensivo');
    expect(textOf(item)).toContain('Comentário ocultado pela moderação');
  });

  it('says the discussion is closed, offers no form, and keeps the comments', async () => {
    await open([comment({ id: 'a' })], {
      status: 'ARCHIVED',
      voting_open: false,
      discussion_open: false,
    });
    expect(textOf(page)).toContain('A discussão está encerrada');
    expect(textOf(page)).toContain('Texto a');
    expect(page.querySelector('textarea')).toBeNull();
    expect(page.querySelector('button')).toBeNull();
  });

  it('sends a comment, shows it and tells it to the live region', async () => {
    await open([]);
    write(box(), '  Gostei da ideia.  ');
    buttonNamed(page, 'Comentar').click();
    const request = await nextRequest('POST', '/ideas/i1/comments');
    expect(request.request.body).toEqual({ text: 'Gostei da ideia.', parent_id: null });
    request.flush(comment({ id: 'n', text: 'Gostei da ideia.' }), {
      status: 201,
      statusText: 'Created',
    });
    (await nextRequest('GET', '/ideas/i1/comments')).flush([
      comment({ id: 'n', text: 'Gostei da ideia.' }),
    ]);
    await settle(fixture);
    expect(textOf(items()[0])).toContain('Gostei da ideia.');
    expect(box().value).toBe('');
    expect(TestBed.inject(Announcer).message()).toBe('Comentário publicado.');
  });

  it('does not send an empty comment and asks for the text', async () => {
    await open([]);
    write(box(), '   ');
    buttonNamed(page, 'Comentar').click();
    await settle(fixture);
    expect(textOf(page.querySelector('[role=alert]') as HTMLElement)).toContain('Escreva');
  });

  it('replies to a comment from a form of its own, with the name in the label', async () => {
    await open([comment({ id: 'a' })]);
    buttonNamed(page, 'Responder a Pessoa a').click();
    await settle(fixture);
    const field = page.querySelector<HTMLTextAreaElement>('li[data-comment="a"] textarea')!;
    expect(page.querySelector(`label[for="${field.id}"]`)!.textContent).toContain(
      'Sua resposta a Pessoa a',
    );
    write(field, 'Concordo.');
    (page.querySelector('li[data-comment="a"] form') as HTMLFormElement).requestSubmit();
    const request = await nextRequest('POST', '/ideas/i1/comments');
    expect(request.request.body).toEqual({ text: 'Concordo.', parent_id: 'a' });
    request.flush(comment({ id: 'r', parent_id: 'a' }), { status: 201, statusText: 'Created' });
    (await nextRequest('GET', '/ideas/i1/comments')).flush([
      comment({ id: 'a', replies: [comment({ id: 'r', parent_id: 'a', text: 'Concordo.' })] }),
    ]);
    await settle(fixture);
    expect(page.querySelector('li[data-comment="a"] textarea')).toBeNull();
    expect(textOf(page.querySelector('li[data-comment="r"]') as HTMLElement)).toContain(
      'Concordo.',
    );
  });

  it('keeps the text when the server refuses, says why and reloads the idea', async () => {
    await open([comment({ id: 'a' })]);
    write(box(), 'Um texto longo que não pode ser perdido.');
    buttonNamed(page, 'Comentar').click();
    (await nextRequest('POST', '/ideas/i1/comments')).flush(
      { code: 'discussion_closed', message: 'A discussão desta ideia está encerrada.' },
      { status: 409, statusText: 'Conflict' },
    );
    (await nextRequest('GET', '/ideas/i1')).flush(
      ideaDetail({ ...OPEN, status: 'IN_EXECUTION', discussion_open: false, voting_open: false }),
    );
    await settle(fixture);
    expect(textOf(page.querySelector('[role=alert]') as HTMLElement)).toContain(
      'discussão desta ideia está encerrada',
    );
    expect(textOf(page)).toContain('A discussão está encerrada');
    // The form is gone, but what was written is still there to copy.
    expect(page.querySelector<HTMLTextAreaElement>('textarea[readonly]')!.value).toBe(
      'Um texto longo que não pode ser perdido.',
    );
    expect(TestBed.inject(Announcer).message()).toContain('encerrada');
  });

  it('keeps the text of an open form when the server fails for another reason', async () => {
    await open([]);
    write(box(), 'Não perca isto.');
    buttonNamed(page, 'Comentar').click();
    (await nextRequest('POST', '/ideas/i1/comments')).flush(null, {
      status: 500,
      statusText: 'Error',
    });
    await settle(fixture);
    expect(box().value).toBe('Não perca isto.');
    expect(page.querySelector('[role=alert]')).not.toBeNull();
  });

  it('sends one comment at a time', async () => {
    await open([]);
    write(box(), 'Uma vez só.');
    const send = buttonNamed(page, 'Comentar');
    send.click();
    send.click();
    const request = await nextRequest('POST', '/ideas/i1/comments');
    request.flush(comment({ id: 'n' }), { status: 201, statusText: 'Created' });
    (await nextRequest('GET', '/ideas/i1/comments')).flush([comment({ id: 'n' })]);
    await settle(fixture);
  });

  it('limits the text to 5.000 characters', async () => {
    await open([]);
    expect(box().maxLength).toBe(5000);
  });

  describe('reminder of FR-063', () => {
    const REMINDER = /não divulgue quem é o autor/i;

    it('is shown to the Laboratório, without a click, while the author is not revealed', async () => {
      await open([comment({ id: 'a' })], {}, person({ is_lab: true }));
      const reminder = page.querySelector<HTMLElement>('#lembrete-autoria')!;
      expect(textOf(reminder)).toMatch(REMINDER);
      expect(reminder.querySelector('button, input')).toBeNull();
      expect(box().getAttribute('aria-describedby')).toContain('lembrete-autoria');
    });

    it('is also in the form of a reply', async () => {
      await open([comment({ id: 'a' })], {}, person({ is_lab: true }));
      buttonNamed(page, 'Responder a Pessoa a').click();
      await settle(fixture);
      expect(textOf(page.querySelector('li[data-comment="a"] form') as HTMLElement)).toMatch(
        REMINDER,
      );
    });

    it('is not shown to other people', async () => {
      await open([comment({ id: 'a' })], {}, person({ is_management: true }));
      expect(textOf(page)).not.toMatch(REMINDER);
      expect(page.querySelector('#lembrete-autoria')).toBeNull();
    });

    it('is not shown once the author was revealed', async () => {
      await open([], { status: 'REVIEW_CLOSED', voting_open: false }, person({ is_lab: true }));
      expect(textOf(page)).not.toMatch(REMINDER);
    });
  });

  it('offers no form to people without access to comment on a hidden idea', async () => {
    await open([], { is_hidden: true }, person());
    expect(page.querySelector('textarea')).toBeNull();
    TestBed.resetTestingModule();
    await open([], { is_hidden: true }, person({ is_lab: true }));
    expect(page.querySelector('textarea')).not.toBeNull();
  });

  it('keeps the page when the comments cannot be loaded', async () => {
    TestBed.configureTestingModule({ providers: httpProviders });
    fixture = TestBed.createComponent(Host);
    page = fixture.nativeElement;
    (await nextRequest('GET', '/ideas/i1/comments')).flush(null, {
      status: 500,
      statusText: 'Error',
    });
    await settle(fixture);
    expect(textOf(page)).toContain('Não foi possível carregar os comentários');
    expect(textOf(page)).not.toContain('Ainda não há comentários');
  });
});
