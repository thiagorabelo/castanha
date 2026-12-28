import { Component, computed, input } from '@angular/core';

import { IdeaStatus } from '../core/api.types';
import { STATUS_LABELS } from '../core/format';

const COLORS: Partial<Record<IdeaStatus, string>> = {
  IN_REVIEW: 'bg-warn text-on-warn',
  PRIORITIZED: 'bg-brand text-white',
  IN_EXECUTION: 'bg-brand text-white',
  IMPLEMENTED: 'bg-success text-white',
};

/** The status in words; the color only reinforces it (FR-223). */
@Component({
  selector: 'app-status-badge',
  host: { class: 'inline-block' },
  template: `<strong class="badge" [class]="color()">{{ label() }}</strong>`,
})
export class StatusBadge {
  readonly status = input.required<IdeaStatus>();

  protected readonly label = computed(() => STATUS_LABELS[this.status()]);
  protected readonly color = computed(() => COLORS[this.status()] ?? 'bg-badge text-brand');
}
