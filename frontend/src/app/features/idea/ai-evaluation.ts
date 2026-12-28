import { Component, DestroyRef, OnInit, computed, inject, input, signal } from '@angular/core';

import { Announcer } from '../../core/announcer';
import { AiEvaluation, IdeaDetail } from '../../core/api.types';
import { IdeasApi, errorMessage } from '../../core/ideas-api';
import { EVALUATION_CANCELLED } from '../../core/notices';
import { SessionService } from '../../core/session';
import { AiDisclaimer } from '../../shared/ai-disclaimer';
import { AiProviderNotice } from '../../shared/ai-provider-notice';
import { Meter } from '../../shared/meter';

const FIRST_CHECK_MS = 5_000;
const LAST_CHECK_MS = 60_000;
const MAX_SCORE = 5;

function inProgress(evaluation: AiEvaluation | null): boolean {
  return evaluation?.status === 'PENDING' || evaluation?.status === 'RUNNING';
}

/** Only for the author and the Laboratório (FR-025). Follows a request until it finishes. */
@Component({
  selector: 'app-ai-evaluation',
  imports: [AiDisclaimer, AiProviderNotice, Meter],
  template: `
    <h2 class="mt-0">Avaliação da IA</h2>
    <p class="text-sm text-ink-soft">Só o autor e o Laboratório veem esta parte.</p>
    @if (cancelled()) {
      <p role="status" class="notice">{{ cancelledText }}</p>
    }
    @if (loaded()) {
      @if (evaluation(); as evaluation) {
        @switch (evaluation.status) {
          @case ('DONE') {
            @if (evaluation.outdated) {
              <p class="notice">Esta avaliação se refere a uma versão anterior da ideia.</p>
            }
            <app-ai-disclaimer [text]="evaluation.disclaimer" />
            <dl class="my-4 grid gap-3.5 md:grid-cols-3">
              @for (score of scores(); track score.label) {
                <div class="rounded-card bg-surface px-4.5 py-4">
                  <dt class="font-semibold">{{ score.label }}</dt>
                  <dd>
                    <span class="text-[2.125rem] leading-tight font-extrabold">{{
                      score.value
                    }}</span>
                    de {{ max }}
                    <app-meter class="my-1.5" [value]="score.value" [max]="max" />
                    <span class="block text-sm text-ink-soft">{{ score.meaning }}</span>
                  </dd>
                </div>
              }
            </dl>
            <h3 class="mt-6 mb-2.5 text-lg font-bold">Sugestões</h3>
            <p class="wrap-anywhere whitespace-pre-wrap">{{ evaluation.suggestions }}</p>
            @if (evaluation.skipped_attachments.length) {
              <p>Anexos que a IA não considerou:</p>
              <ul>
                @for (name of evaluation.skipped_attachments; track $index) {
                  <li class="wrap-anywhere">{{ name }}</li>
                }
              </ul>
            }
          }
          @case ('FAILED') {
            <p>A avaliação falhou. Isso não afeta a ideia.</p>
          }
          @default {
            <p class="rounded-field border border-line px-4 py-3">
              Avaliação pedida. Ela fica pendente até a IA responder, e você recebe um e-mail quando
              estiver pronta. Não é preciso esperar nesta página.
            </p>
          }
        }
      } @else {
        <p>Esta ideia ainda não foi avaliada pela IA.</p>
      }
      @if (buttonLabel(); as label) {
        <app-ai-provider-notice id="aviso-ia" />
        <button
          type="button"
          class="button-secondary"
          aria-describedby="aviso-ia"
          [attr.aria-disabled]="asking()"
          (click)="ask()"
        >
          {{ label }}
        </button>
      }
    }
    @if (error()) {
      <p role="alert" class="error">{{ error() }}</p>
    }
  `,
})
export class AiEvaluationPanel implements OnInit {
  private readonly api = inject(IdeasApi);
  private readonly session = inject(SessionService);
  private readonly announcer = inject(Announcer);

  readonly idea = input.required<IdeaDetail>();

  protected readonly evaluation = signal<AiEvaluation | null>(null);
  protected readonly loaded = signal(false);
  protected readonly cancelled = signal(false);
  protected readonly asking = signal(false);
  protected readonly error = signal('');
  protected readonly max = MAX_SCORE;
  protected readonly cancelledText = EVALUATION_CANCELLED;
  private timer: ReturnType<typeof setTimeout> | undefined;
  private delay = FIRST_CHECK_MS;
  private destroyed = false;

  protected readonly scores = computed(() => {
    const evaluation = this.evaluation();
    return [
      { label: 'Custo', value: evaluation?.cost_score ?? 0, meaning: '5 = muito barato' },
      {
        label: 'Viabilidade técnica',
        value: evaluation?.feasibility_score ?? 0,
        meaning: '5 = muito viável',
      },
      {
        label: 'Execução',
        value: evaluation?.execution_score ?? 0,
        meaning: '5 = rápida de executar',
      },
    ];
  });

  /** Empty when there is nothing to ask: see POST /ideas/{id}/ai-evaluation. */
  protected readonly buttonLabel = computed(() => {
    const idea = this.idea();
    const evaluation = this.evaluation();
    const isAuthor = idea.content_version !== null;
    if (!isAuthor || inProgress(evaluation)) {
      return '';
    }
    if (evaluation?.status === 'FAILED') {
      return 'Tentar de novo';
    }
    if (!idea.editable) {
      return '';
    }
    return evaluation ? 'Enviar de novo para a IA' : 'Enviar para a IA';
  });

  constructor() {
    inject(DestroyRef).onDestroy(() => {
      this.destroyed = true;
      clearTimeout(this.timer);
    });
  }

  async ngOnInit(): Promise<void> {
    try {
      this.show(await this.api.evaluation(this.idea().id));
    } catch (error) {
      this.error.set(errorMessage(error));
    }
  }

  protected async ask(): Promise<void> {
    if (this.asking()) {
      return;
    }
    this.asking.set(true);
    this.error.set('');
    try {
      const evaluation = await this.api.requestEvaluation(this.idea().id);
      this.cancelled.set(false);
      this.delay = FIRST_CHECK_MS;
      this.show(evaluation);
      this.announcer.announce('Avaliação da IA pedida.');
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.asking.set(false);
    }
  }

  private show(evaluation: AiEvaluation | null): void {
    this.evaluation.set(evaluation);
    this.loaded.set(true);
    if (inProgress(evaluation)) {
      this.checkLater();
    }
  }

  private checkLater(): void {
    if (this.destroyed) {
      return;
    }
    clearTimeout(this.timer);
    this.timer = setTimeout(() => void this.check(), this.delay);
    this.delay = Math.min(this.delay * 1.5, LAST_CHECK_MS);
  }

  private async check(): Promise<void> {
    if (this.session.expired()) {
      this.checkLater();
      return;
    }
    const followed = this.evaluation()!;
    try {
      const current = await this.api.evaluation(this.idea().id);
      // The request being followed is gone: an edit, perhaps in another tab, cancelled it.
      if (!current || current.requested_at < followed.requested_at) {
        this.cancelled.set(true);
      } else if (!inProgress(current)) {
        this.announcer.announce(
          current.status === 'DONE'
            ? 'A avaliação da IA está pronta.'
            : 'A avaliação da IA falhou.',
        );
      }
      this.show(current);
    } catch {
      this.checkLater(); // a passing problem: the page stays as it is
    }
  }
}
