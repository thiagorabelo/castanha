import { Component, computed, input } from '@angular/core';

/** A value as a bar. Only the drawing: whoever uses it writes the number beside it (FR-217). */
@Component({
  selector: 'app-meter',
  host: { class: 'block', 'aria-hidden': 'true' },
  template: `
    <span class="block h-2 overflow-hidden rounded-sm bg-track">
      <span data-bar class="block h-full bg-brand-mid" [style.width.%]="width()"></span>
    </span>
  `,
})
export class Meter {
  readonly value = input.required<number>();
  readonly max = input.required<number>();

  protected readonly width = computed(() =>
    this.max() > 0 ? (this.value() / this.max()) * 100 : 0,
  );
}
