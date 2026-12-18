import { HttpXsrfTokenExtractor } from '@angular/common/http';
import { Component, ElementRef, computed, inject, viewChild } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import {
  NavigationEnd,
  Router,
  RouterLink,
  RouterLinkActive,
  RouterOutlet,
  TitleStrategy,
} from '@angular/router';
import { filter, skip } from 'rxjs';

import { Announcer } from './core/announcer';
import { LOGIN_URL, SessionService } from './core/session';
import { SessionExpired } from './shared/session-expired';

@Component({
  selector: 'app-root',
  imports: [RouterLink, RouterLinkActive, RouterOutlet, SessionExpired],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  private readonly csrfToken = inject(HttpXsrfTokenExtractor);
  private readonly main = viewChild.required<ElementRef<HTMLElement>>('main');
  protected readonly session = inject(SessionService);
  protected readonly announcer = inject(Announcer);
  protected readonly loginUrl = LOGIN_URL;

  protected readonly menu = computed(() => {
    const me = this.session.me();
    if (!me) {
      return [];
    }
    return [
      { path: '/', label: 'Catálogo' },
      { path: '/minhas-ideias', label: 'Minhas ideias' },
      ...(me.is_management || me.is_lab ? [{ path: '/painel', label: 'Painel da Gestão' }] : []),
      ...(me.is_lab ? [{ path: '/perfis', label: 'Perfis' }] : []),
    ];
  });

  constructor() {
    // A route change does not reload the page, so screen readers must be told about it. The first
    // one is an ordinary page load.
    const router = inject(Router);
    const titles = inject(TitleStrategy);
    router.events
      .pipe(
        filter((event) => event instanceof NavigationEnd),
        skip(1),
        takeUntilDestroyed(),
      )
      .subscribe(() => {
        this.focusContent();
        this.announcer.announce(titles.buildTitle(router.routerState.snapshot) ?? '');
      });
  }

  protected skipToContent(event: Event): void {
    event.preventDefault(); // with <base href="/">, "#conteudo" would leave the page
    this.focusContent();
  }

  /** The token changes at each login, perhaps in another tab, so it is read when leaving. */
  protected addCsrfToken(field: HTMLInputElement): void {
    field.value = this.csrfToken.getToken() ?? '';
  }

  private focusContent(): void {
    this.main().nativeElement.focus();
  }
}
