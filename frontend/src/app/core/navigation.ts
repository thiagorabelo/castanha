import { Injectable, computed, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router } from '@angular/router';
import { filter, map } from 'rxjs';

/** The items of the menu, by their address (data-model.md, "Seção do menu"). */
export type Section = '/ideias' | '/minhas-ideias' | '/painel' | '/perfis';

/** Where the person is, for the menu to mark (FR-209). */
@Injectable({ providedIn: 'root' })
export class Navigation {
  private readonly router = inject(Router);
  private readonly place = toSignal(
    this.router.events.pipe(
      filter((event) => event instanceof NavigationEnd),
      map(() => this.currentPlace()),
    ),
    { initialValue: this.currentPlace() },
  );

  /**
   * Set by a page whose section depends on what it loads, and cleared when it is left: the same
   * address shows a published idea and a draft.
   */
  readonly sectionOfPage = signal<Section | null>(null);

  readonly section = computed(() => this.sectionOfPage() ?? this.place().section);
  /** The address, without the query. */
  readonly path = computed(() => this.place().path);

  private currentPlace(): { path: string; section: Section | null } {
    let route = this.router.routerState.snapshot.root;
    while (route.firstChild) {
      route = route.firstChild;
    }
    return { path: this.router.url.split(/[?#]/)[0], section: route.data['section'] ?? null };
  }
}
