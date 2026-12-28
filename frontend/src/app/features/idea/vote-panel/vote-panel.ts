import { Component, OnInit, computed, effect, inject, input, output, signal } from '@angular/core';

import { Announcer } from '../../../core/announcer';
import { IdeaDetail, VoteBlockReason, VoteResult, Voter } from '../../../core/api.types';
import { formatAverage, formatNumber, formatVotes } from '../../../core/format';
import { IdeasApi, errorMessage } from '../../../core/ideas-api';
import { StarRating } from '../../../shared/star-rating/star-rating';
import { Stars } from '../../../shared/stars';

const BLOCKED: Record<VoteBlockReason, string> = {
  VOTING_CLOSED: 'A votação desta ideia está encerrada.',
  AUTHOR: 'Você é o autor desta ideia e não pode avaliá-la.',
  LAB: 'Quem integra o Laboratório de Inovação não avalia ideias.',
  EMERGENCY_ADMIN: 'Quem tem acesso ao painel de emergência não avalia ideias.',
  FORMER_LAB:
    'Esta ideia foi publicada antes da sua saída do Laboratório de Inovação, por isso você não pode avaliá-la.',
};

/** Average, count, names and the stars (FR-030 to FR-037, FR-054, FR-101). */
@Component({
  selector: 'app-vote-panel',
  imports: [StarRating, Stars],
  host: { class: 'block' },
  template: `
    <section
      aria-labelledby="avaliacao-comunidade"
      class="rounded-card bg-aside p-6 max-md:p-5 md:shadow-raised"
    >
      <h2 id="avaliacao-comunidade" class="mt-0 text-xl">Avaliação da comunidade</h2>
      @if (count() > 0) {
        <p class="mb-0">
          <span class="text-[3.25rem] leading-none font-extrabold">{{ average() }}</span> de 5
        </p>
        <p class="mt-0">
          <app-stars [average]="averageValue()!" />
          {{ votes() }}
        </p>
      } @else {
        <p>Sem avaliações</p>
      }

      @if (idea().can_vote) {
        <!-- Not disabled while sending: that would drop the focus of someone using the arrow keys. -->
        <app-star-rating label="Sua nota" [value]="myVote()" (rated)="rate($event)" />
        @if (myVote()) {
          <p>Sua nota: {{ myVote() }} de 5. Escolha outra estrela para mudar.</p>
        }
      } @else {
        @if (myVote()) {
          <p>Sua nota: {{ myVote() }} de 5.</p>
        }
        @if (idea().vote_block_reason; as reason) {
          <p>{{ blocked[reason] }}</p>
        }
      }
      @if (error()) {
        <p role="alert" class="error">{{ error() }}</p>
      }

      @if (secret()) {
        <p>O nome do autor fica em sigilo durante a avaliação.</p>
      }
      <p id="aviso-voto" class="mt-3.5 mb-2 text-sm">
        O nome de quem avalia é visível a todos. A nota de cada pessoa não: só você vê a sua.
      </p>

      @if (voters(); as voters) {
        @if (voters.items.length) {
          <details>
            <summary class="min-h-11 cursor-pointer content-center font-bold underline">
              Quem avaliou
            </summary>
            <ul role="list" class="my-0 list-none pl-0 wrap-anywhere">
              @for (voter of voters.items; track voter.id) {
                <li>{{ voter.name }}</li>
              }
            </ul>
            @if (voters.count > voters.items.length) {
              <p class="mb-0 text-sm">
                Mostrando {{ number(voters.items.length) }} de {{ number(voters.count) }} pessoas.
              </p>
            }
          </details>
        }
      }
      @if (votersFailed()) {
        <p class="mb-0">Não foi possível carregar os nomes agora.</p>
      }
    </section>
  `,
})
export class VotePanel implements OnInit {
  private readonly api = inject(IdeasApi);
  private readonly announcer = inject(Announcer);

  readonly idea = input.required<IdeaDetail>();
  /** The idea as the server has it now, after a vote the server refused. */
  readonly refreshed = output<IdeaDetail>();

  protected readonly blocked = BLOCKED;
  protected readonly number = formatNumber;
  protected readonly busy = signal(false);
  protected readonly error = signal('');
  protected readonly voters = signal<{ items: Voter[]; count: number } | null>(null);
  protected readonly votersFailed = signal(false);
  /** What the last accepted vote answered; it replaces the idea's numbers until the next load. */
  private readonly result = signal<VoteResult | null>(null);
  private pending: number | null = null;

  protected readonly myVote = computed(() => this.result()?.my_vote ?? this.idea().my_vote);
  protected readonly count = computed(() => this.result()?.vote_count ?? this.idea().vote_count);
  protected readonly votes = computed(() => formatVotes(this.count()));
  protected readonly averageValue = computed(() =>
    this.result() ? this.result()!.average : this.idea().average,
  );
  protected readonly average = computed(() => {
    const value = this.averageValue();
    return value === null ? '' : formatAverage(value);
  });
  /** Only while the author is not known to whoever is looking (D-62). */
  protected readonly secret = computed(
    () => this.idea().status === 'IN_REVIEW' && !this.idea().author,
  );

  constructor() {
    // A fresher idea (after a refusal, for example) wins over the last answer.
    effect(() => {
      this.idea();
      this.result.set(null);
    });
  }

  ngOnInit(): Promise<void> {
    return this.loadVoters();
  }

  /** Votes are sent one at a time, and only the last choice waits, as arrow keys may move fast. */
  protected async rate(stars: number): Promise<void> {
    if (this.busy()) {
      this.pending = stars;
      return;
    }
    this.busy.set(true);
    this.error.set('');
    try {
      let next: number | null = stars;
      while (next !== null) {
        this.pending = null;
        const result = await this.api.vote(this.idea().id, next);
        this.result.set(result);
        this.announce(result);
        next = this.pending;
      }
      await this.loadVoters();
    } catch (error) {
      await this.refuse(error);
    } finally {
      this.busy.set(false);
    }
  }

  private announce(result: VoteResult): void {
    const stars = result.my_vote === 1 ? '1 estrela' : `${result.my_vote} estrelas`;
    this.announcer.announce(
      `Sua nota foi registrada: ${stars}. Média ${formatAverage(result.average ?? 0)}, ${formatVotes(result.vote_count)}.`,
    );
  }

  /** The server decides; its answer is shown and the idea is reloaded to match it. */
  private async refuse(error: unknown): Promise<void> {
    const message = errorMessage(error);
    this.error.set(message);
    this.announcer.announce(message);
    try {
      this.refreshed.emit(await this.api.get(this.idea().id));
    } catch {
      // The message above is already on the screen.
    }
  }

  private async loadVoters(): Promise<void> {
    try {
      this.voters.set(await this.api.voters(this.idea().id));
      this.votersFailed.set(false);
    } catch {
      this.votersFailed.set(true);
    }
  }
}
