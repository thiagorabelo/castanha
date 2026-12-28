import { Component, input, output, signal } from '@angular/core';

let nextId = 0;

/**
 * One to five stars as native radio buttons (WAI-ARIA APG): one click, or the arrow keys, sends the
 * vote, with no confirmation step (FR-030, Principle IV). The group is named by `label`.
 */
@Component({
  selector: 'app-star-rating',
  template: `
    <div role="radiogroup" [attr.aria-labelledby]="labelId" class="my-2">
      <span [id]="labelId" class="block font-bold">{{ label() }}</span>
      <div class="flex" (mouseleave)="hover.set(0)">
        @for (star of stars; track star) {
          <!-- 44 px each (FR-225); the shape changes with the color (D-26). -->
          <label
            class="relative grid size-11 cursor-pointer place-items-center rounded text-4xl leading-none has-focus-visible:z-10 has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-focus has-focus-visible:shadow-[0_0_0_6px_var(--color-focus-ring)]"
            [class.text-star]="star <= (hover() || value() || 0)"
            [class.text-line]="star > (hover() || value() || 0)"
            [class.cursor-not-allowed]="disabled()"
            (mouseenter)="disabled() || hover.set(star)"
          >
            <input
              type="radio"
              class="sr-only"
              [name]="group"
              [value]="star"
              [checked]="value() === star"
              [disabled]="disabled()"
              (change)="rated.emit(star)"
            />
            <span aria-hidden="true">{{ star <= (hover() || value() || 0) ? '★' : '☆' }}</span>
            <span class="sr-only">{{ star === 1 ? '1 estrela' : star + ' estrelas' }}</span>
          </label>
        }
      </div>
    </div>
  `,
})
export class StarRating {
  readonly label = input('Sua nota');
  /** The person's current vote. */
  readonly value = input<number | null>(null);
  readonly disabled = input(false);
  readonly rated = output<number>();

  protected readonly stars = [1, 2, 3, 4, 5];
  protected readonly hover = signal(0);
  private readonly id = nextId++;
  protected readonly group = `stars-${this.id}`;
  protected readonly labelId = `stars-label-${this.id}`;
}
