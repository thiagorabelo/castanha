import { HttpXsrfTokenExtractor } from '@angular/common/http';
import { Component, inject } from '@angular/core';
import { Router } from '@angular/router';

import { BrowserNavigation } from '../../core/browser-navigation';
import { SessionService } from '../../core/session';
import { PageBand } from '../../shared/page-band/page-band';
import { AccessPanel } from './access-panel';

/**
 * The confirmation before leaving, also for the emergency panel (FR-009, ADR 0008). Public, because
 * the session may have expired while the institutional account is still open.
 */
@Component({
  selector: 'app-sign-out',
  imports: [AccessPanel, PageBand],
  template: `
    <app-page-band heading="Sair do Castanha?" current="Sair" />
    <app-access-panel>
      <p>
        <strong>Sair encerra também a sua conta institucional</strong> (login único do TRE-PI) neste
        navegador e as sessões abertas com ela em outros sistemas.
      </p>
      <p>Antes de confirmar, salve o que estiver fazendo nesses sistemas.</p>
      <form
        method="post"
        action="/oidc/logout/"
        class="mt-6 flex flex-wrap gap-3"
        (submit)="addCsrfToken(token)"
      >
        <input #token type="hidden" name="csrfmiddlewaretoken" />
        <button type="submit" class="button">Confirmar</button>
        <button type="button" class="button-secondary" (click)="cancel()">Cancelar</button>
      </form>
    </app-access-panel>
  `,
})
export class SignOut {
  private readonly csrfToken = inject(HttpXsrfTokenExtractor);
  private readonly navigation = inject(BrowserNavigation);
  private readonly router = inject(Router);
  private readonly session = inject(SessionService);

  /** The token changes at each login, perhaps in another tab, so it is read when leaving. */
  protected addCsrfToken(field: HTMLInputElement): void {
    field.value = this.csrfToken.getToken() ?? '';
  }

  /** The history of the browser, because the previous page may be the emergency panel. */
  protected cancel(): void {
    if (this.navigation.hasPrevious()) {
      this.navigation.back();
    } else {
      void this.router.navigateByUrl(this.session.me() ? '/ideias' : '/');
    }
  }
}
