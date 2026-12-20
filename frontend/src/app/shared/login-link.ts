import { Component, computed, inject } from '@angular/core';

import { LOGIN_URL, SessionService } from '../core/session';

/** A plain link: the login is a full page navigation to the server. */
@Component({
  selector: 'app-login-link',
  template: `<a class="button" [href]="url">{{ label() }}</a>`,
})
export class LoginLink {
  private readonly config = inject(SessionService).config;
  protected readonly url = LOGIN_URL;
  protected readonly label = computed(() => {
    switch (this.config()?.login_provider) {
      case 'KEYCLOAK':
        return 'Entrar com o login único do TRE-PI';
      case 'GOOGLE':
        return 'Entrar com a conta Google institucional';
      default:
        return 'Entrar';
    }
  });
}
