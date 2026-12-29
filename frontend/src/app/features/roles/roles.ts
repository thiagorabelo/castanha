import {
  Component,
  Injector,
  OnInit,
  afterNextRender,
  computed,
  inject,
  signal,
} from '@angular/core';
import { Router } from '@angular/router';

import { Announcer } from '../../core/announcer';
import { Paged, Person, RoleName } from '../../core/api.types';
import { RolesApi } from '../../core/curation-api';
import { formatNumber } from '../../core/format';
import { errorMessage } from '../../core/ideas-api';
import { SessionService } from '../../core/session';
import { ConfirmDialog } from '../../shared/confirm-dialog/confirm-dialog';
import { PageBand } from '../../shared/page-band/page-band';

interface Pending {
  action: 'grant' | 'revoke';
  role: RoleName;
  person: Person;
}

const ROLE_TITLES: Record<RoleName, string> = {
  lab: 'Laboratório de Inovação',
  management: 'Gestão',
};

const ROLE_ABOUTS: Record<RoleName, string> = {
  lab: 'Faz a curadoria e a moderação e administra estes perfis.',
  management: 'Acessa o Painel da Gestão e pode priorizar ideias.',
};

/**
 * The Laboratório grants and revokes the Laboratório and Management roles (FR-004, FR-005). The
 * server keeps the rules: no role for deactivated people, and never without an active member of
 * the Laboratório.
 */
@Component({
  selector: 'app-roles',
  imports: [ConfirmDialog, PageBand],
  template: `
    <app-page-band heading="Perfis" current="Perfis" />
    <div class="wrap pb-14">
      <section
        aria-labelledby="incluir"
        class="relative -mt-14 mb-8 rounded-card bg-white p-6 shadow-raised max-md:p-5"
      >
        <h2 id="incluir" tabindex="-1" class="my-0">Incluir pessoas</h2>
        <form role="search" class="mt-3" (submit)="search($event)">
          <label for="busca-servidor" class="text-sm font-semibold">
            Buscar servidor por nome ou login
          </label>
          <div class="mt-1 flex gap-3">
            <input
              id="busca-servidor"
              type="search"
              class="field min-w-0 flex-1"
              maxlength="200"
              autocomplete="off"
              aria-describedby="ajuda-busca"
              [value]="query()"
              (input)="query.set($any($event.target).value)"
            />
            <button type="submit" class="button-brand flex-none" [attr.aria-disabled]="searching()">
              Buscar
            </button>
          </div>
        </form>
        <p id="ajuda-busca" class="mt-2 mb-0 text-[0.9375rem] text-ink-soft">
          Só aparecem pessoas que já entraram no Castanha ao menos uma vez e que não estão
          desativadas. Se alguém não aparecer, peça que entre primeiro.
        </p>

        @if (searchError()) {
          <p role="alert" class="error mb-0">{{ searchError() }}</p>
        }
        <!-- Always there, so that the first results are announced too. -->
        <div data-results aria-live="polite">
          @if (found(); as result) {
            @if (result.items.length) {
              @if (result.count > result.items.length) {
                <p class="mt-3.5 mb-0">
                  Mostrando {{ number(result.items.length) }} de {{ number(result.count) }}. Refine
                  a busca para encontrar outras pessoas.
                </p>
              }
              <ul role="list" class="mt-3.5 mb-0 list-none space-y-0 pl-0">
                @for (person of result.items; track person.id) {
                  <li
                    class="flex flex-wrap items-center justify-between gap-x-5 gap-y-2 border-t border-track py-3"
                  >
                    <div class="flex-[1_1_13.75rem] wrap-anywhere">
                      <strong>{{ person.name }}</strong>
                      <span class="block text-sm text-ink-soft">{{ person.email }}</span>
                    </div>
                    <div class="flex flex-wrap items-center gap-3">
                      @if (person.is_lab) {
                        <span class="px-1.5 text-[0.9375rem] text-ink-soft">
                          Já é do Laboratório
                        </span>
                      } @else {
                        <button
                          type="button"
                          class="button-secondary"
                          (click)="ask('grant', 'lab', person)"
                        >
                          Incluir<span class="sr-only"> {{ person.name }}</span> no Laboratório
                        </button>
                      }
                      @if (person.is_management) {
                        <span class="px-1.5 text-[0.9375rem] text-ink-soft">
                          Já tem o perfil Gestão
                        </span>
                      } @else {
                        <button
                          type="button"
                          class="button-secondary"
                          (click)="ask('grant', 'management', person)"
                        >
                          Conceder Gestão<span class="sr-only"> a {{ person.name }}</span>
                        </button>
                      }
                    </div>
                  </li>
                }
              </ul>
            } @else {
              <p class="mt-3.5 mb-0">Ninguém encontrado.</p>
            }
          }
        </div>
      </section>

      @if (loadError()) {
        <p role="alert" class="error">{{ loadError() }}</p>
      }
      <div class="mb-4 grid gap-5 md:grid-cols-2">
        @for (role of roles; track role) {
          <section
            class="min-w-0 rounded-card bg-surface px-6 py-5.5 max-md:px-5"
            [attr.aria-labelledby]="'perfil-' + role"
          >
            <h2 class="my-0" tabindex="-1" [id]="'perfil-' + role">{{ titles[role] }}</h2>
            <p class="mt-2 mb-0 text-[0.9375rem] text-ink-soft">{{ abouts[role] }}</p>
            @if (members()[role]; as people) {
              @if (people.length) {
                <ul role="list" class="mt-3.5 mb-0 list-none space-y-0 pl-0">
                  @for (member of people; track member.id) {
                    <li
                      class="flex flex-wrap items-center justify-between gap-x-5 gap-y-2 border-t border-track py-3 last:pb-0"
                    >
                      <div class="flex-[1_1_11rem] wrap-anywhere">
                        <strong>{{ member.name }}</strong>&ngsp;
                        @if (!member.is_active) {
                          <strong class="badge bg-badge text-brand">Desativado</strong>
                        }
                        <span class="block text-sm text-ink-soft">{{ member.email }}</span>
                      </div>
                      <button type="button" class="link" (click)="ask('revoke', role, member)">
                        Remover<span class="sr-only"> {{ member.name }}</span>
                      </button>
                    </li>
                  }
                </ul>
              } @else {
                <p class="mt-3.5 mb-0">Ninguém tem este perfil.</p>
              }
            } @else if (!loadError()) {
              <p class="mt-3.5 mb-0">Carregando…</p>
            }
          </section>
        }
      </div>
      <p class="mb-0 text-[0.9375rem] text-ink-soft">Cada concessão e remoção fica registrada.</p>

      @if (dialog(); as text) {
        <app-confirm-dialog
          [heading]="text.heading"
          [message]="text.message"
          [busy]="busy()"
          [error]="error()"
          (confirmed)="run()"
          (cancelled)="close()"
        />
      }
    </div>
  `,
})
export class Roles implements OnInit {
  private readonly api = inject(RolesApi);
  private readonly session = inject(SessionService);
  private readonly announcer = inject(Announcer);
  private readonly router = inject(Router);
  private readonly injector = inject(Injector);

  protected readonly roles: RoleName[] = ['lab', 'management'];
  protected readonly titles = ROLE_TITLES;
  protected readonly abouts = ROLE_ABOUTS;
  protected readonly number = formatNumber;
  protected readonly members = signal<Partial<Record<RoleName, Person[]>>>({});
  protected readonly loadError = signal('');
  protected readonly query = signal('');
  protected readonly found = signal<Paged<Person> | null>(null);
  protected readonly searching = signal(false);
  protected readonly searchError = signal('');
  protected readonly pending = signal<Pending | null>(null);
  protected readonly busy = signal(false);
  protected readonly error = signal('');

  protected readonly dialog = computed(() => {
    const pending = this.pending();
    return pending && this.describe(pending);
  });

  ngOnInit(): Promise<void> {
    return this.loadMembers();
  }

  protected async search(event: Event): Promise<void> {
    event.preventDefault();
    if (this.searching()) {
      return;
    }
    this.searching.set(true);
    this.searchError.set('');
    try {
      this.found.set(await this.api.search(this.query().trim()));
    } catch (error) {
      this.searchError.set(errorMessage(error));
    } finally {
      this.searching.set(false);
    }
  }

  protected ask(action: Pending['action'], role: RoleName, person: Person): void {
    this.error.set('');
    this.pending.set({ action, role, person });
  }

  protected close(): void {
    this.pending.set(null);
    this.error.set('');
  }

  protected async run(): Promise<void> {
    const pending = this.pending();
    if (!pending || this.busy()) {
      return;
    }
    const { action, role, person } = pending;
    this.busy.set(true);
    this.error.set('');
    try {
      if (action === 'grant') {
        const updated = await this.api.grant(role, person.id);
        this.replaceFound(updated);
      } else {
        await this.api.revoke(role, person.id);
      }
      this.pending.set(null);
      this.announcer.announce(this.done(pending));
      if (action === 'revoke' && role === 'lab' && person.id === this.session.me()?.id) {
        // Without the role, this page is no longer for this person.
        await this.session.refresh();
        await this.router.navigateByUrl('/ideias');
        return;
      }
      this.focusHeading(action === 'grant' ? 'incluir' : `perfil-${role}`);
      await this.loadMembers();
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.busy.set(false);
    }
  }

  private describe({ action, role, person }: Pending): { heading: string; message: string } {
    const self = person.id === this.session.me()?.id;
    if (action === 'grant') {
      return role === 'lab'
        ? {
            heading: 'Incluir no Laboratório de Inovação?',
            message: `${person.name} passará a fazer a curadoria e a moderação das ideias e a administrar os perfis, a partir da próxima ação.`,
          }
        : {
            heading: 'Conceder o perfil Gestão?',
            message: `${person.name} passará a acessar o Painel da Gestão e a poder priorizar ideias, a partir da próxima ação.`,
          };
    }
    if (role === 'lab') {
      return {
        heading: 'Remover do Laboratório de Inovação?',
        message: self
          ? 'Você perderá as funções de curadoria a partir da próxima ação e sairá desta página.'
          : `${person.name} perderá as funções de curadoria a partir da próxima ação.`,
      };
    }
    return {
      heading: 'Retirar o perfil Gestão?',
      message: `${person.name} perderá o acesso ao Painel da Gestão a partir da próxima ação.`,
    };
  }

  private done({ action, role, person }: Pending): string {
    const title = ROLE_TITLES[role];
    return action === 'grant'
      ? `Perfil ${title} concedido a ${person.name}.`
      : `Perfil ${title} retirado de ${person.name}.`;
  }

  /** The button that was used is gone: the focus goes to the title of the panel it was in. */
  private focusHeading(id: string): void {
    afterNextRender(() => document.getElementById(id)?.focus(), { injector: this.injector });
  }

  private replaceFound(updated: Person): void {
    const result = this.found();
    if (result) {
      const items = result.items.map((item) => (item.id === updated.id ? updated : item));
      this.found.set({ ...result, items });
    }
  }

  private async loadMembers(): Promise<void> {
    try {
      const [lab, management] = await Promise.all([
        this.api.members('lab'),
        this.api.members('management'),
      ]);
      this.members.set({ lab, management });
      this.loadError.set('');
    } catch (error) {
      this.loadError.set(errorMessage(error));
    }
  }
}
