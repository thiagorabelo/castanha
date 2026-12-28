import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

import { Announcer } from '../../core/announcer';
import { Paged, Person, RoleName } from '../../core/api.types';
import { RolesApi } from '../../core/curation-api';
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
    <div class="wrap pt-6 pb-14">
      <p>
        Quem integra o Laboratório de Inovação faz a curadoria e a moderação e administra estes
        perfis. Quem tem o perfil Gestão acessa o Painel da Gestão. Cada concessão e remoção fica
        registrada.
      </p>
      @if (loadError()) {
        <p role="alert" class="error">{{ loadError() }}</p>
      }

      @for (role of roles; track role) {
        <section [attr.aria-labelledby]="'perfil-' + role">
          <h2 [id]="'perfil-' + role">{{ titles[role] }}</h2>
          @if (members()[role]; as people) {
            @if (people.length) {
              <ul class="!list-none divide-y divide-gray-300 !pl-0">
                @for (member of people; track member.id) {
                  <li class="flex flex-wrap items-center gap-x-4 gap-y-1 py-2">
                    <span>
                      <strong>{{ member.name }}</strong> · {{ member.email }}
                      @if (!member.is_active) {
                        · <strong>desativado</strong>
                      }
                    </span>
                    <button type="button" class="link" (click)="ask('revoke', role, member)">
                      Remover<span class="sr-only"> {{ member.name }}</span>
                    </button>
                  </li>
                }
              </ul>
            } @else {
              <p>Ninguém tem este perfil.</p>
            }
          } @else if (!loadError()) {
            <p>Carregando…</p>
          }
        </section>
      }

      <section aria-labelledby="incluir">
        <h2 id="incluir">Incluir pessoas</h2>
        <form role="search" class="flex flex-wrap items-end gap-4" (submit)="search($event)">
          <div class="flex grow flex-col gap-1">
            <label for="busca-servidor" class="font-bold">Buscar servidor por nome ou login</label>
            <input
              id="busca-servidor"
              type="search"
              class="field"
              maxlength="200"
              autocomplete="off"
              aria-describedby="ajuda-busca"
              [value]="query()"
              (input)="query.set($any($event.target).value)"
            />
          </div>
          <button type="submit" class="button" [attr.aria-disabled]="searching()">Buscar</button>
        </form>
        <p id="ajuda-busca">
          Só aparecem pessoas que já entraram no catálogo ao menos uma vez e que não estão
          desativadas. Se alguém não aparecer, peça que entre no catálogo primeiro.
        </p>

        @if (searchError()) {
          <p role="alert" class="error">{{ searchError() }}</p>
        }
        @if (found(); as result) {
          <div data-results aria-live="polite">
            @if (result.items.length) {
              @if (result.count > result.items.length) {
                <p>
                  Mostrando {{ result.items.length }} de {{ result.count }}. Refine a busca para
                  encontrar outras pessoas.
                </p>
              }
              <ul class="!list-none divide-y divide-gray-300 !pl-0">
                @for (person of result.items; track person.id) {
                  <li class="flex flex-wrap items-center gap-x-4 gap-y-1 py-2">
                    <span
                      ><strong>{{ person.name }}</strong> · {{ person.email }}</span
                    >
                    @if (person.is_lab) {
                      <span>já é do Laboratório</span>
                    } @else {
                      <button type="button" class="link" (click)="ask('grant', 'lab', person)">
                        Incluir<span class="sr-only"> {{ person.name }}</span> no Laboratório
                      </button>
                    }
                    @if (person.is_management) {
                      <span>já tem o perfil Gestão</span>
                    } @else {
                      <button
                        type="button"
                        class="link"
                        (click)="ask('grant', 'management', person)"
                      >
                        Conceder o perfil Gestão<span class="sr-only"> a {{ person.name }}</span>
                      </button>
                    }
                  </li>
                }
              </ul>
            } @else {
              <p>Ninguém encontrado.</p>
            }
          </div>
        }
      </section>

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

  protected readonly roles: RoleName[] = ['lab', 'management'];
  protected readonly titles = ROLE_TITLES;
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
