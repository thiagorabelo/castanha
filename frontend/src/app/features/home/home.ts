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
    <div class="wrap py-8">
      @if (justLeft()) {
        <p role="status" class="notice">
          <strong>Você saiu</strong> do Castanha e da sua conta institucional neste navegador.
        </p>
      }
      <h1>Castanha</h1>
      <p>
        O Castanha é o sistema de ideias de inovação do Cajuína LAB, o Laboratório de Inovação do
        TRE-PI. Toda ideia nasce de uma semente.
      </p>
      <h2>O que você faz aqui</h2>
      <ul>
        <li>Cadastra as suas ideias.</li>
        <li>Avalia as ideias dos colegas, de 1 a 5 estrelas.</li>
        <li>Comenta e ajuda a melhorar as propostas.</li>
      </ul>
      <h2>Quem pode usar</h2>
      <p>Todos os servidores do TRE-PI, com a conta institucional. A participação é voluntária.</p>
      @if (session.me()) {
        <p><a class="button" routerLink="/ideias">Ver as ideias</a></p>
      } @else {
        <app-login-link />
      }
    </div>
  `,
})
export class Home {
  protected readonly session = inject(SessionService);
  private readonly query = toSignal(inject(ActivatedRoute).queryParamMap);
  protected readonly justLeft = computed(
    () => this.query()?.get('saiu') === '1' && !this.session.me(),
  );
}
