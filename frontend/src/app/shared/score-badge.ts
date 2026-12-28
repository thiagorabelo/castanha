import { Component, computed, input } from '@angular/core';

import { formatAverage, formatVotes } from '../core/format';

/** The average and the votes. "Nota … de 5" is only for the screen reader (D-16). */
@Component({
  selector: 'app-score-badge',
  host: { class: 'block w-max shrink-0' },
  template: `
    @if (score(); as score) {
      <div
        class="grid min-h-16.5 min-w-22 content-center rounded-card bg-warn px-1.5 py-2 text-center text-ink"
      >
        <span aria-hidden="true" class="text-[1.625rem] leading-[1.1] font-extrabold">{{
          score
        }}</span>
        <span class="sr-only">Nota {{ score }} de 5</span>
        <span class="text-sm leading-[1.1]"> {{ count() }}</span>
      </div>
    } @else {
      <div
        class="grid min-h-16.5 w-22 content-center rounded-card bg-badge px-1 py-2 text-center text-sm leading-tight font-semibold text-ink"
      >
        Sem avaliações
      </div>
    }
  `,
})
export class ScoreBadge {
  readonly average = input.required<number | null>();
  readonly votes = input.required<number>();

  protected readonly score = computed(() => {
    const average = this.average();
    return average === null ? null : formatAverage(average);
  });
  protected readonly count = computed(() => formatVotes(this.votes()));
}
