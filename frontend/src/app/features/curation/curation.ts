import {
  Component,
  ElementRef,
  Injector,
  OnInit,
  afterNextRender,
  computed,
  inject,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';

import { Announcer } from '../../core/announcer';
import { ActorRole, IdeaDetail, IdeaStatus, StatusChange } from '../../core/api.types';
import { CurationApi } from '../../core/curation-api';
import { STATUS_LABELS, formatDate } from '../../core/format';
import { errorMessage } from '../../core/ideas-api';
import { ConfirmDialog, JustificationMode } from '../../shared/confirm-dialog/confirm-dialog';

/** The verb of each button; the target status says the rest (FR-071). */
export const ACTION_LABELS: Partial<Record<IdeaStatus, string>> = {
  REVIEW_CLOSED: 'Encerrar a avaliação',
  SENT_TO_MANAGEMENT: 'Levar à gestão',
  PRIORITIZED: 'Marcar como priorizada',
  IN_EXECUTION: 'Marcar como em execução',
  IMPLEMENTED: 'Marcar como implantada',
  ARCHIVED: 'Arquivar',
};

const ROLE_LABELS: Record<ActorRole, string> = {
  AUTHOR: 'autor da ideia',
  LAB: 'Laboratório de Inovação',
  MANAGEMENT: 'Gestão',
};

type Pending =
  | { kind: 'transition'; to: IdeaStatus }
  | { kind: 'revert' }
  | { kind: 'hide' }
  | { kind: 'restore' };

interface DialogText {
  heading: string;
  message: string;
  confirmLabel: string;
  justification: JustificationMode;
}

/** The change that "Desfazer" would undo: the latest one that is not a revert nor reverted. */
function lastEffective(history: StatusChange[]): StatusChange | null {
  const effective: StatusChange[] = [];
  for (const change of history) {
    if (change.is_revert) {
      effective.pop();
    } else {
      effective.push(change);
    }
  }
  return effective.at(-1) ?? null;
}

/**
 * What the Laboratório does on the page of an idea: status, revert, hide and restore, and the
 * history (FR-070 to FR-079, FR-088). The server decides every action again; the buttons are the
 * ones it says are allowed.
 */
@Component({
  selector: 'app-curation',
  imports: [ConfirmDialog],
  template: `
    <section
      aria-labelledby="curadoria"
      class="rounded-card bg-surface px-6.5 py-6 wrap-anywhere max-md:p-5"
    >
      <h2 #heading id="curadoria" tabindex="-1" class="mt-0">Curadoria</h2>
      <p class="text-sm text-ink-soft">Só o Laboratório vê esta parte.</p>

      @if (idea().is_hidden) {
        <p class="notice">
          Esta ideia está ocultada. Restaure a ideia antes de mudar o status ou desfazer uma
          mudança.
        </p>
      }

      <div data-actions class="flex flex-wrap gap-3">
        @for (target of transitions(); track target) {
          <button
            type="button"
            [class]="target === 'ARCHIVED' ? 'button-secondary' : 'button-brand'"
            (click)="ask({ kind: 'transition', to: target })"
          >
            {{ actionLabels[target] ?? labels[target] }}
          </button>
        }
        @if (idea().can_revert) {
          <button type="button" class="button-secondary" (click)="ask({ kind: 'revert' })">
            Desfazer a última mudança
          </button>
        }
        @if (idea().is_hidden) {
          <button type="button" class="button-brand" (click)="ask({ kind: 'restore' })">
            Restaurar a ideia
          </button>
        } @else {
          <button type="button" class="button-danger" (click)="ask({ kind: 'hide' })">
            Ocultar a ideia
          </button>
        }
      </div>

      <h3 class="mt-6 mb-2.5 text-lg font-bold">Histórico de status</h3>
      @if (historyFailed()) {
        <p class="error mb-0">
          Não foi possível carregar o histórico agora. Tente de novo em instantes.
        </p>
      } @else if (history(); as changes) {
        <!-- The role is for the screen readers that ignore a list without markers. -->
        <ol data-history role="list" class="my-0 list-none pl-0">
          @for (change of changes; track $index) {
            <li class="group relative pb-4 pl-6.5 last:pb-0">
              <span
                aria-hidden="true"
                class="absolute top-4.5 -bottom-2 left-1.25 w-0.5 bg-track group-last:hidden"
              ></span>
              <span
                aria-hidden="true"
                class="absolute top-1.75 left-0 size-3 rounded-full bg-brand-mid"
              ></span>
              <strong>
                @if (change.is_revert) {
                  Mudança desfeita:
                }
                {{ labels[change.from_status] }} → {{ labels[change.to_status] }}
              </strong>
              <span class="block text-sm text-ink-soft">
                <time [attr.datetime]="change.created_at">{{ date(change.created_at) }}</time>
                · por {{ change.actor.name }} ({{ role(change) }})
              </span>
              @if (change.justification) {
                <span class="block text-sm text-ink-soft">
                  Justificativa:
                  <span class="whitespace-pre-wrap">{{ change.justification }}</span>
                </span>
              }
            </li>
          }
        </ol>
      } @else {
        <p class="mb-0">Carregando…</p>
      }
    </section>

    @if (dialog(); as text) {
      <app-confirm-dialog
        [heading]="text.heading"
        [message]="text.message"
        [confirmLabel]="text.confirmLabel"
        [justification]="text.justification"
        [reminder]="reminder()"
        [busy]="busy()"
        [error]="error()"
        (confirmed)="run($event)"
        (cancelled)="close()"
      />
    }
  `,
})
export class Curation implements OnInit {
  private readonly api = inject(CurationApi);
  private readonly announcer = inject(Announcer);
  private readonly injector = inject(Injector);
  private readonly heading = viewChild.required<ElementRef<HTMLElement>>('heading');

  readonly idea = input.required<IdeaDetail>();
  /** The idea as the server has it after an action. */
  readonly refreshed = output<IdeaDetail>();

  protected readonly labels = STATUS_LABELS;
  protected readonly actionLabels = ACTION_LABELS;
  protected readonly date = formatDate;
  protected readonly history = signal<StatusChange[] | null>(null);
  protected readonly historyFailed = signal(false);
  protected readonly pending = signal<Pending | null>(null);
  protected readonly busy = signal(false);
  protected readonly error = signal('');

  /** The API gives them in alphabetical order; archiving comes after what moves the idea on (D-95). */
  protected readonly transitions = computed(() => {
    const allowed = this.idea().allowed_transitions;
    return [
      ...allowed.filter((target) => target !== 'ARCHIVED'),
      ...allowed.filter((target) => target === 'ARCHIVED'),
    ];
  });

  /** FR-063: the author may still be unknown to the others while the idea is in review. */
  protected readonly reminder = computed(() => this.idea().status === 'IN_REVIEW');
  protected readonly dialog = computed(() => {
    const pending = this.pending();
    return pending && this.describe(pending);
  });

  ngOnInit(): Promise<void> {
    return this.loadHistory();
  }

  /** FR-079 and FR-087: in which role, and whether the author of the idea did it. */
  protected role(change: StatusChange): string {
    const role = ROLE_LABELS[change.actor_role];
    return change.actor_is_author && change.actor_role !== 'AUTHOR'
      ? `${role}, autor da ideia`
      : role;
  }

  protected ask(pending: Pending): void {
    this.error.set('');
    this.pending.set(pending);
  }

  protected close(): void {
    this.pending.set(null);
    this.error.set('');
  }

  protected async run(justification: string | null): Promise<void> {
    const pending = this.pending();
    if (!pending || this.busy()) {
      return;
    }
    const id = this.idea().id;
    this.busy.set(true);
    this.error.set('');
    try {
      const idea = await this.perform(pending, id, justification);
      this.pending.set(null);
      this.refreshed.emit(idea);
      this.announcer.announce(this.done(pending, idea));
      this.focusHeading();
      await this.loadHistory();
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.busy.set(false);
    }
  }

  /** The button that was used may be gone, and the dialog gives the focus back when it closes. */
  private focusHeading(): void {
    afterNextRender(() => this.heading().nativeElement.focus(), { injector: this.injector });
  }

  private perform(pending: Pending, id: string, justification: string | null) {
    switch (pending.kind) {
      case 'transition':
        return this.api.transition(id, pending.to);
      case 'revert':
        return this.api.revert(id, justification ?? '');
      case 'hide':
        return this.api.hideIdea(id, justification ?? '');
      case 'restore':
        return this.api.restoreIdea(id, justification);
    }
  }

  private done(pending: Pending, idea: IdeaDetail): string {
    switch (pending.kind) {
      case 'transition':
        return `Status alterado para ${this.labels[idea.status]}.`;
      case 'revert':
        return `Mudança desfeita. A ideia voltou a ${this.labels[idea.status]}.`;
      case 'hide':
        return 'Ideia ocultada.';
      case 'restore':
        return 'Ideia restaurada.';
    }
  }

  private describe(pending: Pending): DialogText {
    const current = this.labels[this.idea().status];
    switch (pending.kind) {
      case 'transition': {
        const closes =
          this.idea().status === 'IN_REVIEW'
            ? ' A votação será encerrada e o autor passará a ser exibido a todos.'
            : '';
        return {
          heading: `${ACTION_LABELS[pending.to] ?? this.labels[pending.to]}?`,
          message:
            `A ideia passará de "${current}" para "${this.labels[pending.to]}".${closes}` +
            ' O autor receberá um e-mail.',
          confirmLabel: 'Confirmar',
          justification: 'none',
        };
      }
      case 'revert': {
        const undone = lastEffective(this.history() ?? []);
        const back = undone
          ? `A ideia voltará de "${current}" para "${this.labels[undone.from_status]}".`
          : 'A ideia voltará ao status anterior.';
        return {
          heading: 'Desfazer a última mudança?',
          message:
            `${back} Se voltar a "Em avaliação", a votação é reaberta, os votos anteriores` +
            ' são mantidos e o autor continua visível. O autor receberá um e-mail com a' +
            ' justificativa.',
          confirmLabel: 'Confirmar',
          justification: 'required',
        };
      }
      case 'hide':
        return {
          heading: 'Ocultar a ideia?',
          message:
            'A ideia deixará de aparecer no catálogo e nas buscas para os demais servidores.' +
            ' Nada é apagado: votos e comentários são mantidos. O autor receberá um e-mail' +
            ' com a justificativa.',
          confirmLabel: 'Ocultar',
          justification: 'required',
        };
      case 'restore':
        return {
          heading: 'Restaurar a ideia?',
          message: 'A ideia voltará a aparecer no catálogo e nas buscas.',
          confirmLabel: 'Restaurar',
          justification: 'optional',
        };
    }
  }

  private async loadHistory(): Promise<void> {
    try {
      this.history.set(await this.api.history(this.idea().id));
      this.historyFailed.set(false);
    } catch {
      this.historyFailed.set(true);
    }
  }
}
