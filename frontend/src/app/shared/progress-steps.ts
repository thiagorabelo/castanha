import { Component, computed, input } from '@angular/core';

import { IdeaStatus } from '../core/api.types';

/** The way of an idea. An archived one left it, and a draft has not started (D-68). */
const STEPS: IdeaStatus[] = [
  'IN_REVIEW',
  'REVIEW_CLOSED',
  'SENT_TO_MANAGEMENT',
  'PRIORITIZED',
  'IN_EXECUTION',
  'IMPLEMENTED',
];

/** "Etapa 3 de 6", from the current status alone; the bar only repeats the words. */
@Component({
  selector: 'app-progress-steps',
  host: { class: 'block empty:hidden' },
  template: `@if (step()) {
    <div class="flex items-center gap-3">
      <span aria-hidden="true" class="flex flex-1 gap-0.75">
        @for (status of steps; track status) {
          <span
            [attr.data-step]="$index < step() ? 'done' : 'ahead'"
            class="h-2 flex-1 first:rounded-l-sm last:rounded-r-sm"
            [class]="$index < step() ? 'bg-brand-mid' : 'bg-track'"
          ></span>
        }
      </span>
      <span class="shrink-0 text-sm text-ink-soft">Etapa {{ step() }} de {{ steps.length }}</span>
    </div>
  }`,
})
export class ProgressSteps {
  readonly status = input.required<IdeaStatus>();

  protected readonly steps = STEPS;
  /** From 1 to 6; 0 for a status that is not a step. */
  protected readonly step = computed(() => STEPS.indexOf(this.status()) + 1);
}
