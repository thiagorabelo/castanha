import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

/** The institutional account may stay open after the session here expires (FR-009). */
@Component({
  selector: 'app-account-notice',
  imports: [RouterLink],
  template: `
    <p>
      A sua conta institucional (login único do TRE-PI) pode continuar aberta neste navegador, e uma
      nova entrada pode não pedir senha. Em computador compartilhado, quando terminar, use
      <a class="text-brand underline" routerLink="/sair">Sair</a> para encerrá-la também.
    </p>
  `,
})
export class AccountNotice {}
