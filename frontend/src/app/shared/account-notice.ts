import { Component, computed, inject } from '@angular/core';

import { SessionService } from '../core/session';

/** The institutional account stays open after the catalog session ends (FR-009). */
@Component({
  selector: 'app-account-notice',
  template: `
    <p>
      {{ account() }} continua aberta neste navegador, e uma nova entrada pode não pedir senha. Em
      computador compartilhado, saia dela também.
    </p>
  `,
})
export class AccountNotice {
  private readonly config = inject(SessionService).config;
  protected readonly account = computed(() => {
    switch (this.config()?.login_provider) {
      case 'KEYCLOAK':
        return 'A sua conta institucional (login único do TRE-PI)';
      case 'GOOGLE':
        return 'A sua conta Google institucional';
      default:
        return 'A sua conta institucional';
    }
  });
}
