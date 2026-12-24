import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { httpProviders, person } from '../../../testing/session';
import { routes } from '../../app.routes';
import { Me } from '../../core/api.types';
import { BrowserNavigation } from '../../core/browser-navigation';
import { SessionService } from '../../core/session';

describe('Home (FR-009)', () => {
  const open = vi.fn();

  async function visit(url: string, me: Me | null = null) {
    TestBed.configureTestingModule({
      providers: [
        ...httpProviders,
        provideRouter(routes),
        { provide: BrowserNavigation, useValue: { open } },
      ],
    });
    TestBed.inject(SessionService).me.set(me);
    return (await RouterTestingHarness.create(url)).routeNativeElement!;
  }

  afterEach(() => expect(open).not.toHaveBeenCalled()); // it never starts the login by itself

  it('presents the system and offers the login to an anonymous visitor', async () => {
    const page = await visit('/');
    expect(page.querySelector('h1')?.textContent).toContain('Castanha');
    expect(page.textContent).toContain('ideias de inovação');
    expect(page.textContent).toContain('servidores do TRE-PI');
    expect(page.textContent).toContain('conta institucional');
    expect(page.textContent).toMatch(/cadastr.*avali.*coment/is);
    expect(page.querySelector('a[href="/oidc/authenticate/"]')?.textContent).toContain(
      'Entrar com o login único do TRE-PI',
    );
    expect(page.querySelector('a[href="/ideias"]')).toBeNull();
    expect(page.textContent).not.toContain('Você saiu');
  });

  it('leads to the catalog instead of the login when there is a session', async () => {
    const page = await visit('/', person());
    expect(page.querySelector('a[href="/ideias"]')).not.toBeNull();
    expect(page.querySelector('a[href="/oidc/authenticate/"]')).toBeNull();
  });

  it('says "Você saiu" to whoever arrives from the logout', async () => {
    const page = await visit('/?saiu=1');
    expect(page.querySelector('[role=status]')?.textContent).toContain('Você saiu');
  });

  it('does not say it to someone who is signed in', async () => {
    expect((await visit('/?saiu=1', person())).textContent).not.toContain('Você saiu');
  });
});
