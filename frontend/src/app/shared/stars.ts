import { Component, computed, input } from '@angular/core';

/**
 * The average as stars, to be read and not chosen: full ones cut over empty ones, so the shape
 * changes and not only the color (D-26). The number is always written beside it.
 */
@Component({
  selector: 'app-stars',
  host: { class: 'inline-block' },
  template: `
    <span
      aria-hidden="true"
      class="relative inline-block leading-normal tracking-[1px] whitespace-nowrap text-line"
      >☆☆☆☆☆<span
        class="absolute inset-y-0 left-0 overflow-hidden text-star"
        [style.width.%]="width()"
        >★★★★★</span
      ></span
    >
  `,
})
export class Stars {
  /** From 0 to 5. */
  readonly average = input.required<number>();

  protected readonly width = computed(() => this.average() * 20);
}
