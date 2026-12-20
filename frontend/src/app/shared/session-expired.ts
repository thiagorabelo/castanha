import { Component, inject, signal } from '@angular/core';

import { Announcer } from '../core/announcer';
import { LOGIN_URL, SessionService } from '../core/session';
import { AccountNotice } from './account-notice';

/**
 * Shown over the open page when the session ends (FR-009). The login happens in another tab, so
 * that nothing typed here is lost; the text stays in memory only.
 */
@Component({
  selector: 'app-session-expired',
  imports: [AccountNotice],
  host: { '(window:focus)': 'check(false)' },
  template: `
    <div role="alert" class="border-b-4 border-amber-600 bg-amber-50 px-4 py-4 text-gray-900">
      <div class="mx-auto max-w-5xl space-y-2">
        <p class="font-bold">Sua sessão terminou.</p>
        <p>
          O que você escreveu continua nesta página. Entre de novo em outra aba, volte para esta e
          envie outra vez.
        </p>
        <app-account-notice />
        @if (stillSignedOut()) {
          <p class="font-bold">Ainda não encontramos sua nova entrada. Entre pela outra aba.</p>
        }
        <p class="flex flex-wrap gap-3">
          <a class="button" target="_blank" [href]="loginUrl">Entrar em outra aba</a>
          <button type="button" class="button-secondary" (click)="check(true)">
            Já entrei de novo
          </button>
        </p>
      </div>
    </div>
  `,
})
export class SessionExpired {
  private readonly session = inject(SessionService);
  private readonly announcer = inject(Announcer);
  protected readonly loginUrl = LOGIN_URL;
  protected readonly stillSignedOut = signal(false);

  protected async check(asked: boolean): Promise<void> {
    const signedIn = await this.session.refresh().catch(() => false);
    if (signedIn) {
      this.announcer.announce('Você entrou de novo. Já pode enviar o que escreveu.');
    } else if (asked) {
      this.stillSignedOut.set(true);
    }
  }
}
