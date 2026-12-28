import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { HttpTestingController } from '@angular/common/http/testing';
import { Component, inject } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { CONFIG, httpProviders, person } from '../../testing/session';
import { App } from '../app';
import { BrowserNavigation } from './browser-navigation';
import { authGuard, dashboardGuard, labGuard } from './guards';
import { errorMessage } from './ideas-api';
import { SessionService } from './session';

@Component({
  template: `<textarea #text aria-label="Texto"></textarea>
    <button type="button" id="send" (click)="send(text.value)">Enviar</button>`,
})
class Editor {
  private readonly http = inject(HttpClient);
  send(text: string) {
    this.http.post('/api/v1/echo', { text }).subscribe({ error: () => undefined });
  }
}

@Component({ template: 'ok' })
class Page {}

describe('core', () => {
  let session: SessionService;
  let backend: HttpTestingController;
  const open = vi.fn();

  beforeEach(() => {
    open.mockReset();
    document.cookie = 'csrftoken=token-1; path=/';
    TestBed.configureTestingModule({
      providers: [
        ...httpProviders,
        { provide: BrowserNavigation, useValue: { open } },
        provideRouter([
          { path: 'sem-permissao', component: Page },
          { path: 'editor', component: Editor, canActivate: [authGuard] },
          { path: 'perfis', component: Page, canActivate: [authGuard, labGuard] },
          { path: 'painel', component: Page, canActivate: [authGuard, dashboardGuard] },
        ]),
      ],
    });
    session = TestBed.inject(SessionService);
    backend = TestBed.inject(HttpTestingController);
    session.config.set(CONFIG);
  });

  afterEach(() => backend.verify());

  describe('guards', () => {
    async function visit(url: string): Promise<string> {
      await RouterTestingHarness.create(url);
      return TestBed.inject(Router).url;
    }

    it('sends an anonymous visitor to the login, keeping the address', async () => {
      await visit('/painel?ano=2026');
      expect(open).toHaveBeenCalledWith('/oidc/authenticate/?next=%2Fpainel%3Fano%3D2026');
    });

    it('does not start the login when the server did not answer', async () => {
      session.unavailable.set(true);
      await visit('/painel');
      expect(open).not.toHaveBeenCalled();
    });

    it.each([
      ['/perfis', {}, '/sem-permissao'],
      ['/perfis', { is_management: true }, '/sem-permissao'],
      ['/perfis', { is_lab: true }, '/perfis'],
      ['/painel', {}, '/sem-permissao'],
      ['/painel', { is_management: true }, '/painel'],
      ['/painel', { is_lab: true }, '/painel'],
    ])('%s with %o leads to %s', async (url, roles, expected) => {
      session.me.set(person(roles));
      expect(await visit(url)).toBe(expected);
      expect(open).not.toHaveBeenCalled();
    });
  });

  describe('session', () => {
    it('loads the configuration first, which brings the CSRF cookie, and then the user', async () => {
      session.config.set(null);
      const loading = session.load();
      backend.expectOne('/api/v1/config').flush(CONFIG);
      await Promise.resolve();
      await vi.waitFor(() => backend.expectOne('/api/v1/me').flush(person()));
      await loading;
      expect(session.config()).toEqual(CONFIG);
      expect(session.me()?.name).toBe('Servidor Um');
    });

    it('treats a 401 on the first load as an anonymous visitor, not as an ended session', async () => {
      const loading = session.load();
      backend.expectOne('/api/v1/config').flush(CONFIG);
      await vi.waitFor(() =>
        backend.expectOne('/api/v1/me').flush({}, { status: 401, statusText: '' }),
      );
      await loading;
      expect(session.me()).toBeNull();
      expect(session.expired()).toBe(false);
      expect(session.unavailable()).toBe(false);
    });

    it('reports an unavailable server', async () => {
      const loading = session.load();
      backend.expectOne('/api/v1/config').flush({}, { status: 502, statusText: '' });
      await loading;
      expect(session.unavailable()).toBe(true);
    });

    it('sends the CSRF token on writes only', () => {
      const http = TestBed.inject(HttpClient);
      http.post('/api/v1/echo', {}).subscribe();
      http.get('/api/v1/echo').subscribe();
      const [write, read] = backend.match('/api/v1/echo').map((call) => call.request);
      expect(write.headers.get('X-CSRFToken')).toBe('token-1');
      expect(read.headers.has('X-CSRFToken')).toBe(false);
    });
  });

  it('keeps the text when the session ends while someone writes', async () => {
    session.me.set(person());
    const stored = vi.spyOn(Storage.prototype, 'setItem');
    const fixture = TestBed.createComponent(App);
    const page = fixture.nativeElement as HTMLElement;
    await TestBed.inject(Router).navigateByUrl('/editor');
    await fixture.whenStable();

    const text = page.querySelector('textarea')!;
    text.value = 'Uma ideia longa';
    page.querySelector<HTMLButtonElement>('#send')!.click();
    backend.expectOne('/api/v1/echo').flush({}, { status: 401, statusText: '' });
    await fixture.whenStable();

    expect(page.querySelector('textarea')).toBe(text);
    expect(text.value).toBe('Uma ideia longa');
    const notice = page.querySelector('[role=alert]')!;
    expect(notice.textContent).toContain('Sua sessão terminou');
    expect(notice.textContent).toContain('O que você escreveu continua nesta página');
    expect(notice.textContent).toContain('pode continuar aberta neste navegador');
    expect(notice.textContent).toContain('computador compartilhado');
    expect(notice.querySelector('a[href="/sair"]')?.textContent).toContain('Sair');
    const login = notice.querySelector<HTMLAnchorElement>('a[href="/oidc/authenticate/"]')!;
    expect(login.target).toBe('_blank');
    expect(open).not.toHaveBeenCalled();
    expect(stored).not.toHaveBeenCalled();

    // Still signed out: the notice stays.
    notice.querySelector('button')!.click();
    backend.expectOne('/api/v1/me').flush({}, { status: 401, statusText: '' });
    await fixture.whenStable();
    expect(page.querySelector('[role=alert]')?.textContent).toContain('Ainda não encontramos');

    // Back from the other tab, the same text can be sent.
    window.dispatchEvent(new Event('focus'));
    backend.expectOne('/api/v1/me').flush(person());
    await fixture.whenStable();
    expect(page.querySelector('[role=alert]')).toBeNull();
    page.querySelector<HTMLButtonElement>('#send')!.click();
    expect(backend.expectOne('/api/v1/echo').request.body).toEqual({ text: 'Uma ideia longa' });
  });

  it('calls the system Castanha when the connection fails (D-88)', () => {
    expect(errorMessage(new HttpErrorResponse({ status: 0 }))).toBe(
      'Não foi possível falar com o Castanha. Confira sua conexão e tente de novo.',
    );
  });
});
