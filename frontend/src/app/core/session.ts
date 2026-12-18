import { HttpClient, HttpContext, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Me, PublicConfig } from './api.types';
import { SESSION_PROBE } from './http';

export const LOGIN_URL = '/oidc/authenticate/';
export const SWITCH_ACCOUNT_URL = `${LOGIN_URL}?trocar_conta=1`;

/**
 * Who is signed in, plus the public configuration. The server decides every permission again on
 * each request (FR-008); this only shapes the interface.
 */
@Injectable({ providedIn: 'root' })
export class SessionService {
  private readonly http = inject(HttpClient);

  readonly config = signal<PublicConfig | null>(null);
  /** Kept when the session ends, so that the open page and what was typed stay in place. */
  readonly me = signal<Me | null>(null);
  readonly expired = signal(false);
  readonly unavailable = signal(false);

  /** Never rejects: the public pages open even without the server. */
  async load(): Promise<void> {
    this.unavailable.set(false);
    try {
      // First the configuration, whose answer also sets the CSRF cookie.
      this.config.set(await firstValueFrom(this.http.get<PublicConfig>('/api/v1/config')));
      await this.refresh();
    } catch {
      this.unavailable.set(true);
    }
  }

  /** Asks the server who is signed in; returns false when nobody is. */
  async refresh(): Promise<boolean> {
    const context = new HttpContext().set(SESSION_PROBE, true);
    try {
      this.me.set(await firstValueFrom(this.http.get<Me>('/api/v1/me', { context })));
      this.expired.set(false);
      return true;
    } catch (error) {
      if (error instanceof HttpErrorResponse && error.status === 401) {
        return false;
      }
      throw error;
    }
  }
}
