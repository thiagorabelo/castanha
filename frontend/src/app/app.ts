import { Component, ElementRef, computed, inject, signal, viewChild } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterLink, RouterOutlet, TitleStrategy } from '@angular/router';
import { filter, skip } from 'rxjs';

import { Announcer } from './core/announcer';
import { Navigation } from './core/navigation';
import { ScrollRestoration } from './core/scroll-restoration';
import { LOGIN_URL, SessionService } from './core/session';
import { SessionExpired } from './shared/session-expired';

@Component({
  selector: 'app-root',
  imports: [RouterLink, RouterOutlet, SessionExpired],
  templateUrl: './app.html',
  styleUrl: './app.css',
  host: { '(keydown.escape)': 'escape($event)' },
})
export class App {
  private readonly main = viewChild.required<ElementRef<HTMLElement>>('main');
  private readonly menuButton = viewChild<ElementRef<HTMLElement>>('menuButton');
  private readonly navigation = inject(Navigation);
  protected readonly session = inject(SessionService);
  protected readonly announcer = inject(Announcer);
  protected readonly loginUrl = LOGIN_URL;

  protected readonly menu = computed(() => {
    const me = this.session.me();
    if (!me) {
      return [];
    }
    return [
      { path: '/ideias', label: 'Catálogo' },
      { path: '/minhas-ideias', label: 'Minhas ideias' },
      ...(me.is_management || me.is_lab ? [{ path: '/painel', label: 'Painel da Gestão' }] : []),
      ...(me.is_lab ? [{ path: '/perfis', label: 'Perfis' }] : []),
    ];
  });

  /** Only on the phone: wider than that, the items are always in sight. */
  protected readonly menuOpen = signal(false);

  constructor() {
    inject(ScrollRestoration).start();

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
        this.menuOpen.set(false);
        // Without scrolling: each screen opens at the top, or where it was on "back" (D-93).
        this.main().nativeElement.focus({ preventScroll: true });
        this.announcer.announce(titles.buildTitle(router.routerState.snapshot) ?? '');
      });
  }

  protected skipToContent(event: Event): void {
    event.preventDefault(); // with <base href="/">, "#conteudo" would leave the page
    this.main().nativeElement.focus();
  }

  /** `page` on the screen itself, `true` on those inside its section (R204). */
  protected currentOf(path: string): 'page' | 'true' | null {
    if (this.navigation.section() !== path) {
      return null;
    }
    return this.navigation.path() === path ? 'page' : 'true';
  }

  protected toggleMenu(): void {
    if (this.menuOpen()) {
      this.closeMenu();
    } else {
      this.menuOpen.set(true);
      this.menuButton()?.nativeElement.focus(); // a click does not do it in every browser
    }
  }

  /** Only in the header: in the content, Esc belongs to the dialogs. */
  protected escape(event: Event): void {
    if ((event.target as Element).closest('header')) {
      this.closeMenu();
    }
  }

  /** The focus goes back to the button; if another screen opens, it then goes to the content. */
  protected closeMenu(): void {
    if (this.menuOpen()) {
      this.menuOpen.set(false);
      this.menuButton()?.nativeElement.focus();
    }
  }
}
