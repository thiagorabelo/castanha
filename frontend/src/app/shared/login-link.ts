import { Component } from '@angular/core';

import { LOGIN_URL } from '../core/session';

/** A plain link: the login is a full page navigation to the server. */
@Component({
  selector: 'app-login-link',
  template: `<a class="button" [href]="url">Entrar com o login único do TRE-PI</a>`,
})
export class LoginLink {
  protected readonly url = LOGIN_URL;
}
