import { Component } from '@angular/core';

import { AccountNotice } from '../../shared/account-notice';
import { LoginLink } from '../../shared/login-link';

/** Public page after leaving, also from the emergency panel (FR-009). */
@Component({
  selector: 'app-signed-out',
  imports: [AccountNotice, LoginLink],
  template: `
    <h1>Você saiu do catálogo</h1>
    <app-account-notice />
    <app-login-link />
  `,
})
export class SignedOut {}
