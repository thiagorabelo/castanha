import { Component, OnInit, computed, effect, inject, input, output, signal } from '@angular/core';

import { Announcer } from '../../../core/announcer';
import { IdeaDetail, VoteBlockReason, VoteResult, Voter } from '../../../core/api.types';
import { formatAverage } from '../../../core/format';
import { IdeasApi, errorMessage } from '../../../core/ideas-api';
import { StarRating } from '../../../shared/star-rating/star-rating';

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
  imports: [StarRating],
  template: `
    <h2>Avaliação da comunidade</h2>
    <p id="aviso-voto">
      O nome de quem avalia é visível a todos. A nota de cada pessoa não: só a média e o número de
      avaliações aparecem, e só você vê a sua nota.
    </p>
    <p>
      @if (count() > 0) {
        <span class="text-2xl font-bold">{{ average() }}</span> de 5 ·
        {{ count() === 1 ? '1 avaliação' : count() + ' avaliações' }}
      } @else {
        Sem avaliações
      }
    </p>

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
        <p class="notice">{{ blocked[reason] }}</p>
      }
    }
    @if (error()) {
      <p role="alert" class="error">{{ error() }}</p>
    }

    <h3 class="mt-4 font-bold">Quem avaliou</h3>
    @if (voters(); as voters) {
      @if (voters.items.length) {
        <ul>
          @for (voter of voters.items; track voter.id) {
            <li>{{ voter.name }}</li>
          }
        </ul>
        @if (voters.count > voters.items.length) {
          <p>Mostrando {{ voters.items.length }} de {{ voters.count }} pessoas.</p>
        }
      } @else {
        <p>Ninguém avaliou ainda.</p>
      }
    } @else if (votersFailed()) {
      <p>Não foi possível carregar os nomes agora.</p>
    }
  `,
})
export class VotePanel implements OnInit {
  private readonly api = inject(IdeasApi);
  private readonly announcer = inject(Announcer);

  readonly idea = input.required<IdeaDetail>();
  /** The idea as the server has it now, after a vote the server refused. */
  readonly refreshed = output<IdeaDetail>();

  protected readonly blocked = BLOCKED;
  protected readonly busy = signal(false);
  protected readonly error = signal('');
  protected readonly voters = signal<{ items: Voter[]; count: number } | null>(null);
  protected readonly votersFailed = signal(false);
  /** What the last accepted vote answered; it replaces the idea's numbers until the next load. */
  private readonly result = signal<VoteResult | null>(null);
  private pending: number | null = null;

  protected readonly myVote = computed(() => this.result()?.my_vote ?? this.idea().my_vote);
  protected readonly count = computed(() => this.result()?.vote_count ?? this.idea().vote_count);
  protected readonly average = computed(() => {
    const value = this.result() ? this.result()!.average : this.idea().average;
    return value === null ? '' : formatAverage(value);
  });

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
    const total = result.vote_count === 1 ? '1 avaliação' : `${result.vote_count} avaliações`;
    this.announcer.announce(
      `Sua nota foi registrada: ${stars}. Média ${formatAverage(result.average ?? 0)}, ${total}.`,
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
