import { Component, ElementRef, OnInit, computed, inject, signal, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';

import { Announcer } from '../../core/announcer';
import { IdeaStatus, Paged, Participation, RankingItem, StatusCounts } from '../../core/api.types';
import { DashboardApi } from '../../core/dashboard-api';
import { STATUS_LABELS, formatAverage } from '../../core/format';
import { errorMessage } from '../../core/ideas-api';
import { SessionService } from '../../core/session';
import { AiDisclaimer } from '../../shared/ai-disclaimer';
import { PageBand } from '../../shared/page-band/page-band';
import { Prioritize } from '../idea/prioritize';

const PAGE_SIZE = 20;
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
 * of the author (FR-085): the page shows whatever author it receives.
 */
@Component({
  selector: 'app-dashboard',
  imports: [AiDisclaimer, PageBand, Prioritize, RouterLink],
  template: `
    <app-page-band heading="Painel da Gestão" current="Painel da Gestão" />
    <div class="wrap pt-6 pb-14">
      @if (error()) {
        <p role="alert" class="error">{{ error() }}</p>
      }

      <section aria-labelledby="participacao">
        <h2 id="participacao">Participação no período</h2>
        <form class="my-4 flex flex-wrap items-end gap-4" novalidate (submit)="choose($event)">
          <div class="flex flex-col gap-1">
            <label for="periodo-de" class="font-bold">De</label>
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
          <div class="flex flex-col gap-1">
            <label for="periodo-ate" class="font-bold">Até</label>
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
          <button type="submit" class="button">Ver período</button>
        </form>
        @if (periodError()) {
          <p id="erro-periodo" role="alert" class="error">{{ periodError() }}</p>
        }
        @if (participation(); as numbers) {
          <dl class="my-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            @for (entry of participationEntries(numbers); track entry.label) {
              <div class="border border-gray-300 p-4">
                <dt>{{ entry.label }}</dt>
                <dd class="text-2xl font-bold">{{ entry.value }}</dd>
              </div>
            }
          </dl>
          <p class="text-gray-700">
            Participantes distintos são os servidores que publicaram, votaram ou comentaram no
            período. Um voto conta na data da última alteração.
          </p>
        } @else if (!error()) {
          <p>Carregando…</p>
        }
      </section>

      <section aria-labelledby="status">
        <h2 id="status">Ideias por status</h2>
        @if (counts(); as counts) {
          <table class="my-4 border-collapse">
            <thead>
              <tr>
                <th scope="col" class="border border-gray-300 px-3 py-2 text-left">Status</th>
                <th scope="col" class="border border-gray-300 px-3 py-2 text-right">Ideias</th>
              </tr>
            </thead>
            <tbody>
              @for (status of statuses; track status) {
                <tr>
                  <th scope="row" class="border border-gray-300 px-3 py-2 text-left font-normal">
                    {{ labels[status] }}
                  </th>
                  <td class="border border-gray-300 px-3 py-2 text-right">
                    {{ counts[status] ?? 0 }}
                  </td>
                </tr>
              }
            </tbody>
          </table>
        } @else if (!error()) {
          <p>Carregando…</p>
        }
      </section>

      <section aria-labelledby="ranking">
        <h2 #rankingHeading id="ranking" tabindex="-1">Ranking das ideias</h2>
        <p>
          Ideias publicadas e não ocultadas, da maior para a menor média de estrelas; no empate, vem
          antes a que tem mais votos.
        </p>
        <app-ai-disclaimer [text]="disclaimer()" />
        <p class="text-gray-700">
          Notas da IA de 0 a 5: custo (5 = muito barato), viabilidade técnica (5 = muito viável) e
          execução (5 = rápida de executar).
        </p>
        @if (ranking(); as ranking) {
          @if (ranking.count) {
            <div class="overflow-x-auto" tabindex="0" role="group" aria-label="Tabela do ranking">
              <table class="my-4 w-full border-collapse">
                <thead>
                  <tr>
                    <th scope="col" class="border border-gray-300 px-3 py-2 text-right">Posição</th>
                    <th scope="col" class="border border-gray-300 px-3 py-2 text-left">Ideia</th>
                    <th scope="col" class="border border-gray-300 px-3 py-2 text-left">
                      Comunidade
                    </th>
                    <th scope="col" class="border border-gray-300 px-3 py-2 text-left">
                      Notas da IA
                    </th>
                    @if (managing()) {
                      <th scope="col" class="border border-gray-300 px-3 py-2 text-left">Ação</th>
                    }
                  </tr>
                </thead>
                <tbody>
                  @for (item of ranking.items; track item.id; let index = $index) {
                    <tr>
                      <td class="border border-gray-300 px-3 py-2 text-right">
                        {{ offset() + index + 1 }}
                      </td>
                      <td class="border border-gray-300 px-3 py-2">
                        <a class="font-bold" [routerLink]="['/ideias', item.id]">{{
                          item.title
                        }}</a>
                        <span class="block text-gray-700">
                          {{ labels[item.status] }} ·
                          @if (item.author) {
                            Autor: {{ item.author.name }}
                          } @else {
                            Autor não revelado
                          }
                        </span>
                      </td>
                      <td class="border border-gray-300 px-3 py-2">{{ rating(item) }}</td>
                      <td class="border border-gray-300 px-3 py-2">
                        @if (item.ai; as ai) {
                          Custo {{ ai.cost_score }} · Viabilidade técnica
                          {{ ai.feasibility_score }} · Execução {{ ai.execution_score }}
                        } @else {
                          sem avaliação da IA
                        }
                      </td>
                      @if (managing()) {
                        <td class="border border-gray-300 px-3 py-2">
                          @if (prioritizable(item)) {
                            <app-prioritize
                              [idea]="item"
                              [named]="true"
                              (prioritized)="afterPrioritizing()"
                            />
                          }
                        </td>
                      }
                    </tr>
                  }
                </tbody>
              </table>
            </div>
            <nav aria-label="Páginas do ranking" class="my-4 flex items-center gap-6">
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
  protected readonly statuses = STATUSES;

  private readonly year = new Date().getFullYear();
  protected readonly period = signal({ from: `${this.year}-01-01`, to: `${this.year}-12-31` });
  protected readonly participation = signal<Participation | null>(null);
  protected readonly counts = signal<StatusCounts | null>(null);
  protected readonly ranking = signal<Paged<RankingItem> | null>(null);
  protected readonly offset = signal(0);
  protected readonly error = signal('');
  protected readonly periodError = signal('');

  /** Only Management prioritizes; the Laboratório has its own panel on the page of the idea. */
  protected readonly managing = computed(() => !!this.session.me()?.is_management);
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

  protected rating(item: RankingItem): string {
    if (item.average === null) {
      return 'Sem avaliações';
    }
    const votes = item.vote_count === 1 ? '1 voto' : `${item.vote_count} votos`;
    return `Média ${formatAverage(item.average)} · ${votes}`;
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
