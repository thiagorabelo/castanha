import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { SessionService } from '../../core/session';
import { LoginLink } from '../../shared/login-link';

/**
 * The public home page (FR-009). It never starts the login by itself, and it is where the Keycloak
 * sends people back after leaving, with `?saiu=1`.
 */
@Component({
  selector: 'app-home',
  imports: [LoginLink, RouterLink],
  template: `
    @if (justLeft()) {
      <div class="bg-warn">
        <p role="status" class="wrap my-0 py-3.5">
          <strong>Você saiu</strong> do Castanha e da sua conta institucional neste navegador.
        </p>
      </div>
    }
    <!-- The opening, in place of the title band (D-06). The chestnut is only decoration. -->
    <div class="bg-brand text-white">
      <div class="wrap relative py-14 md:flex md:min-h-128 md:items-center">
        <img
          src="/images/castanha-v1.webp"
          alt=""
          class="mx-auto mb-8 h-55 object-contain md:absolute md:inset-y-0 md:right-5 md:my-auto md:h-100 md:w-[36%]"
        />
        <div class="md:w-[58%]">
          <h1 class="mb-4.5 text-[clamp(2.375rem,6vw,4rem)]">Toda ideia nasce de uma semente</h1>
          <p class="mt-0 mb-6 max-w-[32em] text-xl leading-[1.55]">
            O sistema de ideias de inovação do Cajuína LAB, o Laboratório de Inovação do TRE-PI.
          </p>
          @if (session.me()) {
            <a class="button" routerLink="/ideias">Ver as ideias</a>
          } @else {
            <app-login-link />
          }
        </div>
      </div>
    </div>
    <div class="wrap py-12">
      <div class="grid grid-cols-[repeat(auto-fit,minmax(min(15rem,100%),1fr))] gap-8">
        @for (block of blocks; track block.title) {
          <div>
            <h2 class="mt-0 mb-1.5">{{ block.title }}</h2>
            <p class="my-0">{{ block.text }}</p>
          </div>
        }
      </div>
      <p class="mt-8 mb-0">
        Todos os servidores do TRE-PI, com a conta institucional. A participação é voluntária.
      </p>
    </div>
  `,
})
export class Home {
  protected readonly blocks = [
    {
      title: 'Cadastre',
      text: 'Registre a sua ideia. Se quiser, a IA dá uma orientação.',
    },
    { title: 'Avalie', text: 'Dê de 1 a 5 estrelas às ideias dos colegas.' },
    { title: 'Comente', text: 'Ajude a melhorar as propostas.' },
  ];
  protected readonly session = inject(SessionService);
  private readonly query = toSignal(inject(ActivatedRoute).queryParamMap);
  protected readonly justLeft = computed(
    () => this.query()?.get('saiu') === '1' && !this.session.me(),
  );
}
