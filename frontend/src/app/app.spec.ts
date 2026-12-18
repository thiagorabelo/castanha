import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';

import { CONFIG, httpProviders, person } from '../testing/session';
import { App } from './app';
import { routes } from './app.routes';
import { Me } from './core/api.types';
import { BrowserNavigation } from './core/browser-navigation';
import { SessionService } from './core/session';

describe('App', () => {
  async function render(me: Me | null, url = '/privacidade') {
    document.cookie = 'csrftoken=token-1; path=/';
    TestBed.configureTestingModule({
      providers: [
        ...httpProviders,
        provideRouter(routes),
        { provide: BrowserNavigation, useValue: { open: vi.fn() } },
      ],
    });
    const session = TestBed.inject(SessionService);
    session.config.set(CONFIG);
    session.me.set(me);
    const fixture = TestBed.createComponent(App);
    document.body.appendChild(fixture.nativeElement);
    await TestBed.inject(Router).navigateByUrl(url);
    await fixture.whenStable();
    return { fixture, page: fixture.nativeElement as HTMLElement };
  }

  function menu(page: HTMLElement): (string | undefined)[] {
    return [...page.querySelectorAll('nav a')].map((link) => link.textContent?.trim());
  }

  it.each([
    [{}, ['Catálogo', 'Minhas ideias']],
    [{ is_management: true }, ['Catálogo', 'Minhas ideias', 'Painel da Gestão']],
    [{ is_lab: true }, ['Catálogo', 'Minhas ideias', 'Painel da Gestão', 'Perfis']],
  ])('shows the menu of %o', async (roles, expected) => {
    const { page } = await render(person(roles));
    expect(menu(page)).toEqual(expected);
  });

  it('offers only the login to an anonymous visitor', async () => {
    const { page } = await render(null);
    expect(menu(page)).toEqual([]);
    expect(page.querySelector('form[action="/oidc/logout/"]')).toBeNull();
    expect(page.querySelector('header a[href="/oidc/authenticate/"]')?.textContent).toContain(
      'Entrar',
    );
  });

  it('leaves by a POST with the current CSRF token', async () => {
    const { page } = await render(person());
    const form = page.querySelector<HTMLFormElement>('form[action="/oidc/logout/"]')!;
    expect(form.method).toBe('post');
    document.cookie = 'csrftoken=token-2; path=/';
    form.addEventListener('submit', (event) => event.preventDefault());
    form.querySelector('button')!.click();
    expect(new FormData(form).get('csrfmiddlewaretoken')).toBe('token-2');
  });

  it('has a skip link, a live region and the privacy link in the footer', async () => {
    const { page } = await render(null);
    const skip = page.querySelector<HTMLAnchorElement>('a')!;
    expect(skip.textContent).toContain('Pular para o conteúdo');
    skip.click();
    expect(document.activeElement).toBe(page.querySelector('main'));
    expect(page.querySelector('[aria-live=polite]')).not.toBeNull();
    expect(page.querySelector('footer a')?.getAttribute('href')).toBe('/privacidade');
  });

  it('moves the focus to the content and announces the page after navigating', async () => {
    const { page, fixture } = await render(person(), '/');
    await TestBed.inject(Router).navigateByUrl('/privacidade');
    await fixture.whenStable();
    expect(document.activeElement).toBe(page.querySelector('main'));
    expect(page.querySelector('[aria-live=polite]')?.textContent).toContain('Privacidade');
    expect(document.title).toContain('Privacidade');
  });

  it('explains when the server is unavailable', async () => {
    const { page, fixture } = await render(null);
    TestBed.inject(SessionService).unavailable.set(true);
    await fixture.whenStable();
    expect(page.querySelector('[role=alert]')?.textContent).toContain('fora do ar');
  });

  it('shows a page for unknown addresses', async () => {
    const { page } = await render(null, '/nao-existe');
    expect(page.querySelector('h1')?.textContent).toContain('Página não encontrada');
  });
});
