import { Component } from '@angular/core';

/** The institutional account stays open after the catalog session ends (FR-009). */
@Component({
  selector: 'app-account-notice',
  template: `
    <p>
      A sua conta institucional (login único do TRE-PI) continua aberta neste navegador, e uma nova
      entrada pode não pedir senha. Em computador compartilhado, saia dela também.
    </p>
  `,
})
export class AccountNotice {}
