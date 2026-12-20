import { Component, computed, inject, input, output, signal } from '@angular/core';

import { Announcer } from '../../core/announcer';
import { IdeaDetail, IdeaSummary } from '../../core/api.types';
import { CurationApi } from '../../core/curation-api';
import { STATUS_LABELS } from '../../core/format';
import { errorMessage } from '../../core/ideas-api';
import { ConfirmDialog } from '../../shared/confirm-dialog/confirm-dialog';

/**
 * Management marks the idea as prioritized, after a confirmation (FR-072, FR-086). Used on the
 * page of the idea and in each line of the dashboard; the parent shows it only where the server
 * allows, and the server decides again.
 */
@Component({
  selector: 'app-prioritize',
  imports: [ConfirmDialog],
  template: `
    <button type="button" class="button-secondary" (click)="open.set(true)">
      Priorizar
      @if (named()) {
        <span class="sr-only">{{ idea().title }}</span>
      }
    </button>

    @if (open()) {
      <app-confirm-dialog
        heading="Priorizar a ideia?"
        [message]="message()"
        confirmLabel="Priorizar"
        [busy]="busy()"
        [error]="error()"
        (confirmed)="run()"
        (cancelled)="close()"
      />
    }
  `,
})
export class Prioritize {
  private readonly api = inject(CurationApi);
  private readonly announcer = inject(Announcer);

  readonly idea = input.required<Pick<IdeaSummary, 'id' | 'title' | 'status'>>();
  /** Puts the title in the name of the button, for a list with many of them. */
  readonly named = input(false);
  readonly prioritized = output<IdeaDetail>();

  protected readonly open = signal(false);
  protected readonly busy = signal(false);
  protected readonly error = signal('');

  protected readonly message = computed(() => {
    const status = this.idea().status;
    const closes =
      status === 'IN_REVIEW'
        ? ' A votação será encerrada e o autor passará a ser exibido a todos.'
        : '';
    return (
      `"${this.idea().title}" passará de "${STATUS_LABELS[status]}" para "Priorizada".${closes}` +
      ' O autor e o Laboratório de Inovação receberão um e-mail.'
    );
  });

  protected close(): void {
    this.open.set(false);
    this.error.set('');
  }

  protected async run(): Promise<void> {
    if (this.busy()) {
      return;
    }
    this.busy.set(true);
    this.error.set('');
    try {
      const idea = await this.api.transition(this.idea().id, 'PRIORITIZED', 'MANAGEMENT');
      this.open.set(false);
      this.announcer.announce('Ideia priorizada.');
      this.prioritized.emit(idea);
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.busy.set(false);
    }
  }
}
