import {
  Component,
  ElementRef,
  OnInit,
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
    <section aria-labelledby="curadoria" class="mt-8 border-t-4 border-blue-800 pt-2">
      <h2 #heading id="curadoria" tabindex="-1">Curadoria</h2>

      @if (idea().is_hidden) {
        <p class="notice">
          Esta ideia está ocultada. Restaure a ideia antes de mudar o status ou desfazer uma
          mudança.
        </p>
      }

      @if (idea().allowed_transitions.length || idea().can_revert) {
        <p class="flex flex-wrap gap-3">
          @for (target of idea().allowed_transitions; track target) {
            <button
              type="button"
              class="button-secondary"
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
        </p>
      }

      <p>
        @if (idea().is_hidden) {
          <button type="button" class="button-secondary" (click)="ask({ kind: 'restore' })">
            Restaurar a ideia
          </button>
        } @else {
          <button type="button" class="button-secondary" (click)="ask({ kind: 'hide' })">
            Ocultar a ideia
          </button>
        }
      </p>

      <h3 class="mt-6 text-lg font-bold">Histórico de status</h3>
      @if (historyFailed()) {
        <p class="error">
          Não foi possível carregar o histórico agora. Tente de novo em instantes.
        </p>
      } @else if (history(); as changes) {
        <ol data-history class="my-3 list-decimal space-y-2 pl-6">
          @for (change of changes; track $index) {
            <li>
              <time [attr.datetime]="change.created_at">{{ date(change.created_at) }}</time>
              ·
              @if (change.is_revert) {
                <strong>Mudança desfeita:</strong>
              }
              {{ labels[change.from_status] }} → {{ labels[change.to_status] }} · por
              {{ change.actor.name }} ({{ role(change) }})
              @if (change.justification) {
                <br />Justificativa:
                <span class="whitespace-pre-wrap">{{ change.justification }}</span>
              }
            </li>
          }
        </ol>
      } @else {
        <p>Carregando…</p>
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
      this.heading().nativeElement.focus();
      await this.loadHistory();
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.busy.set(false);
    }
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
