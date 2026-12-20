import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { Announcer } from '../../core/announcer';
import { IdeaDetail } from '../../core/api.types';
import { STATUS_LABELS, formatDate, formatSize } from '../../core/format';
import { IdeasApi, errorMessage, isNotFound } from '../../core/ideas-api';
import { Notices } from '../../core/notices';
import { SessionService } from '../../core/session';
import { Curation } from '../curation/curation';
import { AiEvaluationPanel } from './ai-evaluation';
import { Comments } from './comments/comments';
import { VotePanel } from './vote-panel/vote-panel';

/** The page of an idea (FR-054), with the curation of the Laboratório (US5). */
@Component({
  selector: 'app-idea-page',
  imports: [AiEvaluationPanel, Comments, Curation, RouterLink, VotePanel],
  templateUrl: './idea.html',
})
export class IdeaPage implements OnInit {
  private readonly api = inject(IdeasApi);
  private readonly router = inject(Router);
  private readonly session = inject(SessionService);
  private readonly announcer = inject(Announcer);

  readonly id = input.required<string>();

  protected readonly idea = signal<IdeaDetail | null>(null);
  protected readonly notices = inject(Notices).take();
  protected readonly loadError = signal('');
  protected readonly error = signal('');
  protected readonly busy = signal(false);
  protected readonly labels = STATUS_LABELS;
  protected readonly date = formatDate;
  protected readonly size = formatSize;

  /** The server decides; this only avoids a request that would be refused. */
  protected readonly seesEvaluation = computed(
    () => this.idea()?.content_version != null || !!this.session.me()?.is_lab,
  );

  /** The server decides every action again; this only shows the panel to whom it is for. */
  protected readonly curates = computed(
    () => !!this.session.me()?.is_lab && this.idea()?.status !== 'DRAFT',
  );

  async ngOnInit(): Promise<void> {
    try {
      this.idea.set(await this.api.get(this.id()));
    } catch (error) {
      this.loadError.set(isNotFound(error) ? 'Não encontramos esta ideia.' : errorMessage(error));
    }
  }

  protected show(idea: IdeaDetail): void {
    this.idea.set(idea);
  }

  protected publish(): Promise<void> {
    return this.act(
      'Publicar a ideia? Depois de publicada, ela não poderá mais ser editada nem excluída.',
      async (id) => {
        this.idea.set(await this.api.publish(id));
        this.announcer.announce('Ideia publicada. Ela está em avaliação.');
      },
    );
  }

  protected remove(): Promise<void> {
    return this.act(
      'Excluir o rascunho? Ele e os anexos serão apagados, sem volta.',
      async (id) => {
        await this.api.delete(id);
        await this.router.navigate(['/minhas-ideias']);
      },
    );
  }

  private async act(question: string, action: (id: string) => Promise<void>): Promise<void> {
    if (this.busy() || !window.confirm(question)) {
      return;
    }
    this.busy.set(true);
    this.error.set('');
    try {
      await action(this.id());
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.busy.set(false);
    }
  }
}
