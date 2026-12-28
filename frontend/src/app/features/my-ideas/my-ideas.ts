import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { IdeaSummary, Paged } from '../../core/api.types';
import { formatNumber } from '../../core/format';
import { IdeasApi, errorMessage } from '../../core/ideas-api';
import { IdeaCard } from '../../shared/idea-card';
import { PageBand } from '../../shared/page-band/page-band';
import { StatusBadge } from '../../shared/status-badge';

/**
 * The person's own ideas in every status, drafts and hidden ones included (FR-062): the drafts
 * first, to go on with them, and then the published ones (D-45). The author is always the same
 * person, so is not written (D-46).
 */
@Component({
  selector: 'app-my-ideas',
  imports: [IdeaCard, PageBand, RouterLink, StatusBadge],
  template: `
    <app-page-band heading="Minhas ideias" current="Minhas ideias">
      <a class="button" routerLink="/ideias/nova">Cadastrar ideia</a>
    </app-page-band>
    <div class="wrap pb-14">
      @if (error()) {
        <p role="alert" class="error mt-6">{{ error() }}</p>
      } @else if (!page()) {
        <p class="mt-6">Carregando…</p>
      } @else if (!page()!.count) {
        <p class="mt-6">Você ainda não cadastrou nenhuma ideia.</p>
      } @else {
        @if (drafts().length) {
          <section
            aria-labelledby="rascunhos"
            class="relative -mt-14 rounded-card bg-white p-5.5 wrap-anywhere shadow-raised"
          >
            <h2 id="rascunhos" class="my-0">Rascunhos</h2>
            <p class="mt-1 mb-3 text-ink-soft">
              Só você vê os rascunhos. Publique quando a ideia estiver pronta.
            </p>
            <!-- The role is for the screen readers that ignore a list without markers. -->
            <ul role="list" class="my-0 list-none space-y-0 pl-0">
              @for (idea of drafts(); track idea.id) {
                <li
                  class="flex flex-wrap items-center justify-between gap-x-5 gap-y-2.5 border-t border-track py-3 last:pb-0"
                >
                  <div
                    class="flex min-w-0 flex-[1_1_16.25rem] flex-wrap items-center gap-x-3 gap-y-1"
                  >
                    <h3 class="my-0 text-lg leading-[1.15] font-bold">
                      <a
                        class="text-ink max-md:flex max-md:min-h-11 max-md:min-w-11 max-md:items-center"
                        [routerLink]="['/ideias', idea.id]"
                        >{{ idea.title }}</a
                      >
                    </h3>
                    <app-status-badge [status]="idea.status" />
                  </div>
                  <a class="button-secondary" [routerLink]="['/ideias', idea.id, 'editar']"
                    >Continuar editando<span class="sr-only">: {{ idea.title }}</span></a
                  >
                </li>
              }
            </ul>
          </section>
        }
        @if (page()!.count > page()!.items.length) {
          <p class="mt-6 mb-0">
            Mostrando as {{ number(page()!.items.length) }} mais recentes, de
            {{ number(page()!.count) }}.
          </p>
        }
        @if (published().length) {
          <section aria-labelledby="publicadas" class="mt-9">
            <h2 id="publicadas" class="mt-0 mb-4">Publicadas</h2>
            <ul
              role="list"
              class="my-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(18.75rem,100%),1fr))] gap-5 space-y-0 pl-0"
            >
              @for (idea of published(); track idea.id) {
                <li class="min-w-0">
                  <app-idea-card [idea]="idea" [headingLevel]="3" showProgress />
                </li>
              }
            </ul>
          </section>
        }
      }
    </div>
  `,
})
export class MyIdeas implements OnInit {
  private readonly api = inject(IdeasApi);

  protected readonly page = signal<Paged<IdeaSummary> | null>(null);
  protected readonly error = signal('');
  protected readonly number = formatNumber;

  protected readonly drafts = computed(() => this.ideas((status) => status === 'DRAFT'));
  protected readonly published = computed(() => this.ideas((status) => status !== 'DRAFT'));

  async ngOnInit(): Promise<void> {
    try {
      this.page.set(await this.api.mine());
    } catch (error) {
      this.error.set(errorMessage(error));
    }
  }

  /** In the order of the API. */
  private ideas(of: (status: IdeaSummary['status']) => boolean): IdeaSummary[] {
    return this.page()?.items.filter((idea) => of(idea.status)) ?? [];
  }
}
