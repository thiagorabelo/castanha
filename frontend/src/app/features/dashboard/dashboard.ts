import { Component, ElementRef, OnInit, computed, inject, signal, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';

import { Announcer } from '../../core/announcer';
import {
  AiScores,
  IdeaStatus,
  Paged,
  Participation,
  RankingItem,
  StatusCounts,
} from '../../core/api.types';
import { DashboardApi } from '../../core/dashboard-api';
import { STATUS_LABELS, formatCount, formatNumber } from '../../core/format';
import { errorMessage } from '../../core/ideas-api';
import { SessionService } from '../../core/session';
import { AiDisclaimer } from '../../shared/ai-disclaimer';
import { Meter } from '../../shared/meter';
import { PageBand } from '../../shared/page-band/page-band';
import { ScoreBadge } from '../../shared/score-badge';
import { StatusBadge } from '../../shared/status-badge';
import { Prioritize } from '../idea/prioritize';

const PAGE_SIZE = 20;
const MAX_SCORE = 5;
const STATUSES = Object.keys(STATUS_LABELS).filter((status) => status !== 'DRAFT') as IdeaStatus[];
/** Where Management may prioritize from (FR-086); the server decides again. */
const PRIORITIZABLE: IdeaStatus[] = ['IN_REVIEW', 'REVIEW_CLOSED', 'SENT_TO_MANAGEMENT'];
/** The text of FR-026, also shown while the ranking has not arrived. */
const AI_DISCLAIMER = 'Avaliação gerada automaticamente por IA; é apenas uma orientação.';

/** YYYY-MM-DD as dd/mm/yyyy, without going through a time zone. */
function day(iso: string): string {
  const [year, month, date] = iso.split('-');
  return `${date}/${month}/${year}`;
}

/**
 * The Management dashboard (FR-080 to FR-086): participation in a period, ideas per status and
 * the ranking with the AI scores beside the community average. The server applies the anonymity
 * of the author (FR-085): the page shows whatever author it receives. Every bar has its number
 * beside it (FR-217).
 */
@Component({
  selector: 'app-dashboard',
  imports: [AiDisclaimer, Meter, PageBand, Prioritize, RouterLink, ScoreBadge, StatusBadge],
  template: `
    <app-page-band heading="Painel da Gestão" current="Painel da Gestão" />
    <div class="wrap pb-14">
      <section
        aria-labelledby="participacao"
        class="relative -mt-14 mb-11 rounded-card bg-white p-5.5 shadow-raised"
      >
        @if (error()) {
          <p role="alert" class="error mt-0">{{ error() }}</p>
        }
        <form class="flex flex-wrap items-end gap-4" novalidate (submit)="choose($event)">
          <h2 id="participacao" class="my-0 flex-[1_1_15rem] self-center max-lg:basis-full">
            Participação no período
          </h2>
          <div class="flex flex-col gap-1 max-md:flex-[1_1_9rem]">
            <label for="periodo-de" class="text-sm font-semibold">De</label>
            <input
              #start
              id="periodo-de"
              type="date"
              class="field"
              required
              [value]="period().from"
              [attr.aria-invalid]="periodError() ? true : null"
              [attr.aria-describedby]="periodError() ? 'erro-periodo' : null"
            />
          </div>
          <div class="flex flex-col gap-1 max-md:flex-[1_1_9rem]">
            <label for="periodo-ate" class="text-sm font-semibold">Até</label>
            <input
              #end
              id="periodo-ate"
              type="date"
              class="field"
              required
              [value]="period().to"
              [attr.aria-invalid]="periodError() ? true : null"
              [attr.aria-describedby]="periodError() ? 'erro-periodo' : null"
            />
          </div>
          <button type="submit" class="button-brand max-md:w-full">Ver período</button>
        </form>
        @if (periodError()) {
          <p id="erro-periodo" role="alert" class="error">{{ periodError() }}</p>
        }
        @if (participation(); as numbers) {
          <dl
            class="mt-5 mb-3 grid gap-3.5 max-md:grid-cols-[repeat(auto-fit,minmax(8.5rem,1fr))] md:grid-cols-2 lg:grid-cols-4"
          >
            @for (entry of participationEntries(numbers); track entry.label) {
              <div class="flex flex-col justify-between rounded-card bg-surface px-4.5 py-3.5">
                <dt>{{ entry.label }}</dt>
                <dd class="text-4xl leading-[1.15] font-extrabold">{{ number(entry.value) }}</dd>
              </div>
            }
          </dl>
          <p class="mb-0 text-sm text-ink-soft">
            Participantes distintos são os servidores que publicaram, votaram ou comentaram no
            período. Um voto conta na data da última alteração.
          </p>
        } @else if (!error()) {
          <p class="mb-0">Carregando…</p>
        }
      </section>

      <section aria-labelledby="status" class="mb-11">
        <h2 id="status" class="my-0">Ideias por status</h2>
        @if (bars(); as bars) {
          <p class="mt-1.5 mb-4.5 max-w-[75ch] text-ink-soft">
            Cada barra mostra a parte do status no total de {{ published(bars.total) }}.
          </p>
          <dl
            class="columns-2 gap-x-14 rounded-card bg-surface px-6.5 py-5.5 max-lg:columns-1 max-lg:px-4.5 max-lg:py-4"
          >
            @for (bar of bars.entries; track bar.status) {
              <!-- On a narrow phone the bar goes below the name and the number. -->
              <div
                class="grid break-inside-avoid grid-cols-[10rem_minmax(0,1fr)_3.25rem] items-center gap-x-3.5 py-1.75 max-[30rem]:grid-cols-[minmax(0,1fr)_auto]"
              >
                <dt class="font-semibold">{{ labels[bar.status] }}</dt>
                <dd class="contents">
                  <app-meter
                    class="max-[30rem]:col-span-2 max-[30rem]:row-start-2"
                    [value]="bar.count"
                    [max]="bars.total"
                  />
                  <span class="text-right text-xl leading-[1.3] font-extrabold">{{
                    number(bar.count)
                  }}</span>
                </dd>
              </div>
            }
          </dl>
        } @else if (!error()) {
          <p>Carregando…</p>
        }
      </section>

      <section aria-labelledby="ranking">
        <h2 #rankingHeading id="ranking" tabindex="-1" class="my-0">Ranking das ideias</h2>
        <p class="mt-1.5 max-w-[75ch] text-ink-soft">
          Ideias publicadas e não ocultadas, da maior para a menor média de estrelas; no empate, vem
          antes a que tem mais votos.
        </p>
        <app-ai-disclaimer [text]="disclaimer()" />
        <p class="mb-4.5 max-w-[75ch] text-ink-soft">
          Notas da IA de 0 a 5: custo (5 = muito barato), viabilidade técnica (5 = muito viável) e
          execução (5 = rápida).
        </p>
        @if (ranking(); as ranking) {
          @if (ranking.count) {
            <!-- The role is for the screen readers that ignore a list without markers. -->
            <ol role="list" class="wrap-anywhere" [attr.start]="offset() + 1">
              @for (item of ranking.items; track item.id; let index = $index) {
                <li
                  class="relative grid items-center gap-5 border-t border-track py-4 max-lg:grid-cols-[5.5rem_minmax(0,1fr)] max-lg:gap-x-4 max-lg:gap-y-3 max-lg:pt-5.5"
                  [class]="
                    managing()
                      ? 'lg:grid-cols-[2.5rem_5.5rem_minmax(0,1fr)_16.25rem_7.5rem]'
                      : 'lg:grid-cols-[2.5rem_5.5rem_minmax(0,1fr)_16.25rem]'
                  "
                >
                  <!-- On a narrow window, a mark over the corner of the score. -->
                  <span
                    class="font-extrabold max-lg:absolute max-lg:top-2.5 max-lg:-left-2 max-lg:min-w-7 max-lg:rounded-full max-lg:bg-brand max-lg:px-1.5 max-lg:text-center max-lg:text-sm max-lg:leading-7 max-lg:text-white lg:text-right lg:text-xl"
                    >{{ number(offset() + index + 1) }}</span
                  >
                  <app-score-badge
                    class="max-lg:self-start"
                    [average]="item.average"
                    [votes]="item.vote_count"
                  />
                  <div>
                    <h3 class="mb-2 text-[1.1875rem] leading-[1.15] font-bold">
                      <a
                        class="text-ink max-md:flex max-md:min-h-11 max-md:min-w-11 max-md:items-center"
                        [routerLink]="['/ideias', item.id]"
                        >{{ item.title }}</a
                      >
                    </h3>
                    <div class="flex flex-wrap items-center gap-x-2 gap-y-1">
                      <app-status-badge [status]="item.status" />
                      <span class="text-sm text-ink-soft">
                        @if (item.author) {
                          Autor: {{ item.author.name }}
                        } @else {
                          Autor não revelado
                        }
                      </span>
                    </div>
                  </div>
                  @if (item.ai; as ai) {
                    <div class="text-sm max-lg:col-start-2">
                      <p class="my-0 font-bold">Notas da IA</p>
                      <dl class="grid grid-cols-[auto_1fr_auto] items-center gap-x-2.5 gap-y-0.5">
                        @for (score of scores(ai); track score.label) {
                          <div class="contents">
                            <dt>{{ score.label }}</dt>
                            <dd class="contents">
                              <app-meter [value]="score.value" [max]="maxScore" />
                              <span class="font-bold">{{ score.value }}</span>
                            </dd>
                          </div>
                        }
                      </dl>
                    </div>
                  } @else {
                    <p class="my-0 text-sm text-ink-soft max-lg:col-start-2">Sem avaliação da IA</p>
                  }
                  @if (managing() && prioritizable(item)) {
                    <app-prioritize
                      class="max-lg:col-start-2"
                      [idea]="item"
                      [named]="true"
                      (prioritized)="afterPrioritizing()"
                    />
                  }
                </li>
              }
            </ol>
            <nav
              aria-label="Páginas do ranking"
              class="flex flex-wrap items-center gap-x-6 gap-y-3 border-t border-track pt-5"
            >
              @if (page() > 1) {
                <button type="button" class="button-secondary" (click)="goTo(page() - 1)">
                  Anterior
                </button>
              }
              <span>Página {{ page() }} de {{ pages() }}</span>
              @if (page() < pages()) {
                <button type="button" class="button-secondary" (click)="goTo(page() + 1)">
                  Próxima
                </button>
              }
            </nav>
          } @else {
            <p>Nenhuma ideia publicada ainda.</p>
          }
        } @else if (!error()) {
          <p>Carregando…</p>
        }
      </section>
    </div>
  `,
})
export class Dashboard implements OnInit {
  private readonly api = inject(DashboardApi);
  private readonly session = inject(SessionService);
  private readonly announcer = inject(Announcer);
  private readonly rankingHeading = viewChild.required<ElementRef<HTMLElement>>('rankingHeading');
  private readonly startField = viewChild.required<ElementRef<HTMLInputElement>>('start');
  private readonly endField = viewChild.required<ElementRef<HTMLInputElement>>('end');

  protected readonly labels = STATUS_LABELS;
  protected readonly number = formatNumber;
  protected readonly maxScore = MAX_SCORE;

  private readonly year = new Date().getFullYear();
  protected readonly period = signal({ from: `${this.year}-01-01`, to: `${this.year}-12-31` });
  protected readonly participation = signal<Participation | null>(null);
  private readonly counts = signal<StatusCounts | null>(null);
  protected readonly ranking = signal<Paged<RankingItem> | null>(null);
  protected readonly offset = signal(0);
  protected readonly error = signal('');
  protected readonly periodError = signal('');

  /** Only Management prioritizes; the Laboratório has its own panel on the page of the idea. */
  protected readonly managing = computed(() => !!this.session.me()?.is_management);
  /** Every status, even without ideas, and the sum that each bar is a part of (D-47, D-69). */
  protected readonly bars = computed(() => {
    const counts = this.counts();
    if (!counts) {
      return null;
    }
    const entries = STATUSES.map((status) => ({ status, count: counts[status] ?? 0 }));
    return { entries, total: entries.reduce((sum, entry) => sum + entry.count, 0) };
  });
  protected readonly page = computed(() => this.offset() / PAGE_SIZE + 1);
  protected readonly pages = computed(() =>
    Math.max(1, Math.ceil((this.ranking()?.count ?? 0) / PAGE_SIZE)),
  );
  protected readonly disclaimer = computed(
    () => this.ranking()?.items[0]?.ai_disclaimer ?? AI_DISCLAIMER,
  );

  async ngOnInit(): Promise<void> {
    await Promise.all([this.loadParticipation(), this.loadIdeas()]);
  }

  protected participationEntries(numbers: Participation) {
    return [
      { label: 'Ideias publicadas', value: numbers.ideas_published },
      { label: 'Votos', value: numbers.votes },
      { label: 'Comentários', value: numbers.comments },
      { label: 'Participantes distintos', value: numbers.distinct_participants },
    ];
  }

  protected published(total: number): string {
    return formatCount(
      total,
      'ideia publicada e não ocultada',
      'ideias publicadas e não ocultadas',
    );
  }

  protected scores(ai: AiScores) {
    return [
      { label: 'Custo', value: ai.cost_score },
      { label: 'Viabilidade', value: ai.feasibility_score },
      { label: 'Execução', value: ai.execution_score },
    ];
  }

  protected prioritizable(item: RankingItem): boolean {
    return PRIORITIZABLE.includes(item.status);
  }

  protected async choose(event: Event): Promise<void> {
    event.preventDefault();
    const from = this.startField().nativeElement.value;
    const to = this.endField().nativeElement.value;
    if (!from || !to) {
      this.periodError.set('Informe a data inicial e a data final.');
      return;
    }
    if (from > to) {
      this.periodError.set('A data final deve ser igual ou posterior à data inicial.');
      return;
    }
    this.periodError.set('');
    this.error.set('');
    this.period.set({ from, to });
    if (await this.loadParticipation()) {
      this.announcer.announce(`Participação de ${day(from)} a ${day(to)} atualizada.`);
    }
  }

  protected async goTo(page: number): Promise<void> {
    this.error.set('');
    this.offset.set((page - 1) * PAGE_SIZE);
    if (await this.loadRanking()) {
      this.announcer.announce(`Ranking, página ${page} de ${this.pages()}.`);
      this.rankingHeading().nativeElement.focus();
    }
  }

  /** The button is gone with the new status: the focus goes back to the ranking. */
  protected async afterPrioritizing(): Promise<void> {
    this.error.set('');
    await this.loadIdeas();
    this.rankingHeading().nativeElement.focus();
  }

  private loadIdeas(): Promise<unknown> {
    return Promise.all([this.loadRanking(), this.loadCounts()]);
  }

  private async loadParticipation(): Promise<boolean> {
    const { from, to } = this.period();
    return this.attempt(async () => this.participation.set(await this.api.participation(from, to)));
  }

  private loadRanking(): Promise<boolean> {
    return this.attempt(async () =>
      this.ranking.set(await this.api.ranking(PAGE_SIZE, this.offset())),
    );
  }

  private loadCounts(): Promise<boolean> {
    return this.attempt(async () => this.counts.set(await this.api.statusCounts()));
  }

  /** A refusal (for example, after the role was revoked) is told at the top of the page. */
  private async attempt(load: () => Promise<void>): Promise<boolean> {
    try {
      await load();
      return true;
    } catch (error) {
      this.error.set(errorMessage(error));
      return false;
    }
  }
}
