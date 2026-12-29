import { NgTemplateOutlet } from '@angular/common';
import { Component, booleanAttribute, input } from '@angular/core';
import { RouterLink } from '@angular/router';

import { IdeaSummary } from '../core/api.types';
import { formatDate } from '../core/format';
import { ProgressSteps } from './progress-steps';
import { ScoreBadge } from './score-badge';
import { Stars } from './stars';
import { StatusBadge } from './status-badge';

/**
 * An idea in a list. Only the title is a link, with its area extended to the whole card, so the
 * screen reader hears the title and not everything (D-15). The author is written only from the
 * `author` of the API, and nothing tells that one is missing (FR-228).
 */
@Component({
  selector: 'app-idea-card',
  imports: [NgTemplateOutlet, ProgressSteps, RouterLink, ScoreBadge, Stars, StatusBadge],
  host: { class: 'block h-full' },
  template: `
    <div
      class="relative flex h-full min-h-52.5 flex-col gap-3.5 rounded-card bg-surface p-5.5 wrap-anywhere hover:bg-surface-hover"
    >
      <div class="flex flex-wrap gap-1.5">
        <app-status-badge [status]="idea().status" />
        @if (idea().is_hidden) {
          <strong class="badge bg-white text-danger inset-ring-2 inset-ring-danger"
            >Ocultada pela moderação</strong
          >
        }
      </div>
      @if (headingLevel() === 3) {
        <h3 class="my-0 text-xl leading-[1.15] font-bold">
          <ng-container [ngTemplateOutlet]="title" />
        </h3>
      } @else {
        <h2 class="my-0 text-xl"><ng-container [ngTemplateOutlet]="title" /></h2>
      }
      <div class="mt-auto flex flex-col gap-3.5">
        @if (showProgress()) {
          <app-progress-steps [status]="idea().status" />
        }
        <div class="flex items-center gap-3.5">
          <app-score-badge [average]="idea().average" [votes]="idea().vote_count" />
          <div class="min-w-0 text-sm text-ink-soft">
            @if (idea().average !== null) {
              <app-stars class="text-base" [average]="idea().average!" />
            }
            @if (idea().published_at) {
              <p class="my-0">Publicada em {{ date(idea().published_at!) }}</p>
            }
            @if (showAuthor() && idea().author) {
              <p class="my-0">Autor: {{ idea().author!.name }}</p>
            }
          </div>
        </div>
      </div>
    </div>

    <ng-template #title>
      <a
        class="text-ink no-underline after:absolute after:inset-0 after:rounded-card hover:underline max-md:block max-md:min-h-11"
        [routerLink]="['/ideias', idea().id]"
        >{{ idea().title }}</a
      >
    </ng-template>
  `,
})
export class IdeaCard {
  readonly idea = input.required<IdeaSummary>();
  /** The one right below the title before the cards, so that no level is skipped. */
  readonly headingLevel = input<2 | 3>(2);
  readonly showAuthor = input(false, { transform: booleanAttribute });
  /** The step of the life cycle, for the author to follow (D-67). */
  readonly showProgress = input(false, { transform: booleanAttribute });

  protected readonly date = formatDate;
}
