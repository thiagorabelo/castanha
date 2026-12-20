import { HttpTestingController } from '@angular/common/http/testing';
import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';

import { buttonNamed, ideaDetail, nextRequest, settle, textOf } from '../../../testing/ideas';
import { httpProviders, person } from '../../../testing/session';
import { Announcer } from '../../core/announcer';
import { IdeaDetail } from '../../core/api.types';
import { SessionService } from '../../core/session';
import { Prioritize } from './prioritize';

const IN_REVIEW: Partial<IdeaDetail> = {
  status: 'IN_REVIEW',
  editable: false,
  content_version: null,
  published_at: '2026-12-18T15:00:00Z',
  voting_open: true,
  can_prioritize: true,
};

@Component({
  imports: [Prioritize],
  template: `
    @if (idea().can_prioritize) {
      <app-prioritize [idea]="idea()" (prioritized)="done.set($event)" />
    }
  `,
})
class Host {
  readonly idea = signal<IdeaDetail>(ideaDetail(IN_REVIEW));
  readonly done = signal<IdeaDetail | null>(null);
}

describe('Prioritize', () => {
  let page: HTMLElement;
  let fixture: ReturnType<typeof TestBed.createComponent<Host>>;

  async function open(overrides: Partial<IdeaDetail> = {}) {
    TestBed.configureTestingModule({ providers: httpProviders });
    TestBed.inject(SessionService).me.set(person({ is_management: true }));
    fixture = TestBed.createComponent(Host);
    fixture.componentInstance.idea.set(ideaDetail({ ...IN_REVIEW, ...overrides }));
    page = fixture.nativeElement;
    document.body.appendChild(page);
    await settle(fixture);
  }

  afterEach(() => page?.remove());

  const dialog = () => page.querySelector<HTMLElement>('[role=dialog]');

  async function ask() {
    const trigger = buttonNamed(page, 'Priorizar');
    trigger.focus();
    trigger.click();
    await settle(fixture);
    return trigger;
  }

  it('asks for confirmation, telling that the vote closes and the author is shown', async () => {
    await open();
    const trigger = await ask();
    expect(dialog()!.getAttribute('aria-modal')).toBe('true');
    expect(textOf(dialog()!)).toMatch(
      /Priorizar a ideia\?.*Em avaliação.*Priorizada.*votação será encerrada.*autor passará a ser exibido.*Laboratório/,
    );
    buttonNamed(dialog()!, 'Cancelar').click();
    await settle(fixture);
    expect(dialog()).toBeNull();
    expect(document.activeElement).toBe(trigger);
    TestBed.inject(HttpTestingController).verify();
  });

  it('says nothing about the vote when it is already closed', async () => {
    await open({ status: 'SENT_TO_MANAGEMENT', voting_open: false });
    await ask();
    expect(textOf(dialog()!)).toContain('Levada à gestão');
    expect(textOf(dialog()!)).not.toContain('votação');
  });

  it('prioritizes as Management once confirmed', async () => {
    await open();
    await ask();
    buttonNamed(dialog()!, 'Priorizar').click();
    const request = await nextRequest('POST', '/ideas/i1/transitions');
    expect(request.request.body).toEqual({ to_status: 'PRIORITIZED', as_role: 'MANAGEMENT' });
    const prioritized = ideaDetail({ ...IN_REVIEW, status: 'PRIORITIZED', can_prioritize: false });
    request.flush(prioritized);
    await settle(fixture);
    expect(fixture.componentInstance.done()).toEqual(prioritized);
    expect(TestBed.inject(Announcer).message()).toBe('Ideia priorizada.');
  });

  it('shows the refusal of the server inside the dialog', async () => {
    await open();
    await ask();
    buttonNamed(dialog()!, 'Priorizar').click();
    (await nextRequest('POST', '/ideas/i1/transitions')).flush(
      { code: 'invalid_transition', message: 'Esta mudança de status não é permitida.' },
      { status: 409, statusText: 'Conflict' },
    );
    await settle(fixture);
    expect(textOf(dialog()!)).toContain('Esta mudança de status não é permitida.');
    expect(fixture.componentInstance.done()).toBeNull();
  });

  it('sends one request even if confirmed twice', async () => {
    await open();
    await ask();
    buttonNamed(dialog()!, 'Priorizar').click();
    await nextRequest('POST', '/ideas/i1/transitions');
    buttonNamed(dialog()!, 'Priorizar').click();
    await settle(fixture);
    TestBed.inject(HttpTestingController).expectNone({ method: 'POST' });
  });
});
