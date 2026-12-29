import { Component, ElementRef, input, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';

/** A screen on the way to the current one. */
export interface Crumb {
  label: string;
  url: string;
}

/**
 * The title band, the same on every screen but the home page (FR-208): the path, always from
 * "Início", the only `<h1>` and, as content, the main action. The path has no list, which would be
 * counted among those of the screen (R204).
 */
@Component({
  selector: 'app-page-band',
  imports: [RouterLink],
  host: { class: 'block bg-brand pt-5 pb-21 text-white' },
  template: `
    <div class="wrap">
      <nav aria-label="Você está em" class="mb-2.5 text-[0.9375rem] leading-6">
        <a class="text-white" routerLink="/">Início</a>
        @for (crumb of path(); track crumb.url) {
          / <a class="text-white" [routerLink]="crumb.url">{{ crumb.label }}</a>
        }
        / <span aria-current="page">{{ current() }}</span>
      </nav>
      <div class="flex min-h-12.5 flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <h1 #title tabindex="-1" class="mb-0 max-w-full wrap-anywhere">{{ heading() }}</h1>
        <ng-content />
      </div>
    </div>
  `,
})
export class PageBand {
  private readonly title = viewChild.required<ElementRef<HTMLElement>>('title');

  /** Not `title`, which the browser would also show as a tooltip. */
  readonly heading = input.required<string>();
  /** What is between "Início" and the current screen. */
  readonly path = input<Crumb[]>([]);
  readonly current = input.required<string>();

  /** For the actions that remove the button that was used. */
  focusTitle(): void {
    this.title().nativeElement.focus();
  }
}
