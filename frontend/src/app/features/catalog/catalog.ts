import { Component, computed, effect, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Params, Router, RouterLink } from '@angular/router';

import { IdeaStatus, IdeaSummary, Paged } from '../../core/api.types';
import { STATUS_LABELS, formatCount, formatNumber } from '../../core/format';
import { CatalogQuery, IdeasApi, errorMessage } from '../../core/ideas-api';
import { SessionService } from '../../core/session';
import { IdeaCard } from '../../shared/idea-card';
import { PageBand } from '../../shared/page-band/page-band';

const PAGE_SIZE = 20;
const STATUSES = Object.keys(STATUS_LABELS).filter((status) => status !== 'DRAFT') as IdeaStatus[];
const SORTS = { published: 'Mais recentes', rating: 'Melhor avaliadas' } as const;

/** What the URL asks for; whatever is not valid is as if it were not there. */
function queryOf(params: Params, isLab: boolean): CatalogQuery {
  const page = Number.parseInt(params['pagina'] ?? '1', 10);
  const status = STATUSES.includes(params['status']) ? (params['status'] as IdeaStatus) : '';
  return {
    q: String(params['q'] ?? '')
      .trim()
      .slice(0, 200),
    status,
    sort: params['sort'] === 'rating' ? 'rating' : 'published',
    include_hidden: isLab && params['ocultadas'] === '1',
    limit: PAGE_SIZE,
    offset: (Number.isInteger(page) && page > 1 ? page - 1 : 0) * PAGE_SIZE,
  };
}

/**
 * The catalog (FR-050 to FR-053). The search, the filter, the order and the page live in the
 * address, so a link or a reload brings back the same list. Only the Laboratório may include the
 * hidden ideas, to find and restore them (FR-075).
 */
@Component({
  selector: 'app-catalog',
  imports: [IdeaCard, PageBand, RouterLink],
  template: `
    <app-page-band heading="Catálogo de ideias" current="Catálogo">
      <a class="button" routerLink="/ideias/nova">Cadastrar ideia</a>
    </app-page-band>
    <div class="wrap pb-14">
      <form
        role="search"
        class="-mt-14 flex flex-wrap items-end gap-4 rounded-card bg-white p-5 shadow-raised"
        (submit)="search($event, text)"
      >
        <div class="flex flex-[1_1_16.25rem] flex-col gap-1 md:max-lg:basis-3/5">
          <label for="busca" class="text-sm font-semibold">Buscar</label>
          <input
            #text
            id="busca"
            type="search"
            maxlength="200"
            class="field placeholder:text-ink-soft max-md:placeholder:text-sm max-[22.5rem]:placeholder:text-xs"
            placeholder="Palavra do título ou da descrição"
            autocomplete="off"
            [value]="query().q"
          />
        </div>
        <button type="submit" class="button max-md:w-full">Buscar</button>
        <div class="flex flex-col gap-1 max-md:w-full md:max-lg:flex-[1_1_10rem]">
          <label for="status" class="text-sm font-semibold">Status</label>
          <select
            id="status"
            class="field"
            [value]="query().status"
            (change)="go({ status: $any($event.target).value })"
          >
            <option value="">Todos</option>
            @for (status of statuses; track status) {
              <option [value]="status" [selected]="status === query().status">
                {{ labels[status] }}
              </option>
            }
          </select>
        </div>
        <div class="flex flex-col gap-1 max-md:w-full md:max-lg:flex-[1_1_10rem]">
          <label for="ordem" class="text-sm font-semibold">Ordenar por</label>
          <select
            id="ordem"
            class="field"
            [value]="query().sort"
            (change)="go({ sort: $any($event.target).value })"
          >
            @for (sort of sorts; track sort[0]) {
              <option [value]="sort[0]" [selected]="sort[0] === query().sort">{{ sort[1] }}</option>
            }
          </select>
        </div>
        @if (isLab()) {
          <div class="-my-2 flex w-full items-center gap-2">
            <input
              id="ocultadas"
              type="checkbox"
              class="size-5 shrink-0"
              [checked]="query().include_hidden"
              (change)="go({ ocultadas: $any($event.target).checked ? 1 : '' })"
            />
            <label for="ocultadas" class="flex min-h-11 items-center font-semibold">
              Mostrar também as ocultadas
            </label>
          </div>
        }
      </form>

      <p role="status" class="mt-5 mb-3 font-bold">{{ summary() }}</p>

      @if (error()) {
        <p role="alert" class="error">{{ error() }}</p>
      } @else if (!result()) {
        <p>Carregando…</p>
      } @else if (result()!.count) {
        <!-- The role is for the screen readers that ignore a list without markers. -->
        <ul
          role="list"
          class="my-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(18.75rem,100%),1fr))] gap-5 space-y-0 pl-0"
        >
          @for (idea of result()!.items; track idea.id) {
            <li class="min-w-0"><app-idea-card [idea]="idea" showAuthor /></li>
          }
        </ul>
        @if (page() > 1 || page() < pages()) {
          <nav aria-label="Páginas do catálogo" class="mt-8 flex flex-wrap gap-4">
            @if (page() > 1) {
              <a
                class="button-secondary"
                [routerLink]="[]"
                [queryParams]="params({ pagina: page() - 1 })"
                >Anterior</a
              >
            }
            @if (page() < pages()) {
              <a
                class="button-secondary"
                [routerLink]="[]"
                [queryParams]="params({ pagina: page() + 1 })"
                >Próxima</a
              >
            }
          </nav>
        }
      }
    </div>
  `,
})
export class Catalog {
  private readonly api = inject(IdeasApi);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private readonly session = inject(SessionService);

  protected readonly statuses = STATUSES;
  protected readonly sorts = Object.entries(SORTS);
  protected readonly labels = STATUS_LABELS;

  protected readonly isLab = computed(() => !!this.session.me()?.is_lab);
  private readonly address = toSignal(this.route.queryParams, { initialValue: {} as Params });
  protected readonly query = computed(() => queryOf(this.address(), this.isLab()));
  protected readonly result = signal<Paged<IdeaSummary> | null>(null);
  protected readonly error = signal('');

  protected readonly page = computed(() => this.query().offset / PAGE_SIZE + 1);
  protected readonly pages = computed(() => Math.ceil((this.result()?.count ?? 0) / PAGE_SIZE));
  private readonly filtered = computed(() => !!(this.query().q || this.query().status));
  private loads = 0;

  /** The line read out by screen readers when the list changes. */
  protected readonly summary = computed(() => {
    const result = this.result();
    if (!result) {
      return '';
    }
    if (!result.count) {
      return this.filtered() ? 'Nenhuma ideia encontrada.' : 'Nenhuma ideia foi publicada ainda.';
    }
    const found = formatCount(result.count, 'ideia encontrada', 'ideias encontradas');
    if (result.count === 1) {
      return `${found}.`;
    }
    const first = formatNumber(this.query().offset + 1);
    const last = formatNumber(this.query().offset + result.items.length);
    return `${found}. Mostrando ${first} a ${last} de ${formatNumber(result.count)}.`;
  });

  constructor() {
    effect(() => {
      void this.load(this.query());
    });
  }

  private async load(query: CatalogQuery): Promise<void> {
    const turn = ++this.loads;
    this.error.set('');
    try {
      const result = await this.api.catalog(query);
      if (turn === this.loads) {
        this.result.set(result);
      }
    } catch (error) {
      if (turn === this.loads) {
        this.error.set(errorMessage(error));
      }
    }
  }

  /** The address for these changes over the current one; a new search goes back to page 1. */
  protected params(changes: Record<string, string | number>): Params {
    const query = this.query();
    const all: Record<string, string | number> = {
      q: query.q,
      status: query.status,
      sort: query.sort === 'published' ? '' : query.sort,
      ocultadas: query.include_hidden ? 1 : '',
      pagina: this.page() > 1 ? this.page() : '',
      ...changes,
    };
    if (!('pagina' in changes)) {
      all['pagina'] = '';
    }
    return Object.fromEntries(Object.entries(all).filter(([, value]) => value !== ''));
  }

  protected go(changes: Record<string, string | number>): void {
    void this.router.navigate([], { relativeTo: this.route, queryParams: this.params(changes) });
  }

  protected search(event: Event, input: HTMLInputElement): void {
    event.preventDefault();
    this.go({ q: input.value.trim() });
  }
}
