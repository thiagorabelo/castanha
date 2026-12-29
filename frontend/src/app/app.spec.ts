import { TestBed } from '@angular/core/testing';
import { Router, TitleStrategy, provideRouter, withComponentInputBinding } from '@angular/router';

import { buttonNamed, ideaDetail, nextRequest, settle } from '../testing/ideas';
import { CONFIG, httpProviders, person } from '../testing/session';
import { App } from './app';
import { appConfig } from './app.config';
import { routes } from './app.routes';
import { Me } from './core/api.types';
import { BrowserNavigation } from './core/browser-navigation';
import { SessionService } from './core/session';

type AppProviders = typeof appConfig.providers;

describe('App', () => {
  async function render(me: Me | null, url = '/privacidade', providers: AppProviders = []) {
    document.cookie = 'csrftoken=token-1; path=/';
    TestBed.configureTestingModule({
      providers: [
        ...httpProviders,
        provideRouter(routes),
        { provide: BrowserNavigation, useValue: { open: vi.fn() } },
        ...providers,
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
    return [...page.querySelectorAll('nav[aria-label="Principal"] a')].map((link) =>
      link.textContent?.trim(),
    );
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
    expect(page.querySelector('header a[href="/sair"]')).toBeNull();
    expect(page.querySelector('header a[href="/oidc/authenticate/"]')?.textContent).toContain(
      'Entrar',
    );
  });

  it('asks for a confirmation before leaving', async () => {
    const { page } = await render(person());
    expect(page.querySelector('header a[href="/sair"]')?.textContent?.trim()).toBe('Sair');
    expect(page.querySelector('header form')).toBeNull();
  });

  it('marks the catalog in the menu only on its own page', async () => {
    const { page } = await render(person(), '/sair');
    const link = page.querySelector('nav a[href="/ideias"]')!;
    expect(link.textContent?.trim()).toBe('Catálogo');
    expect(link.getAttribute('aria-current')).toBeNull();
  });

  it('shows the name Castanha in the header and in the title of the pages', async () => {
    const strategy = appConfig.providers.find(
      (item) => 'provide' in item && item.provide === TitleStrategy,
    )!;
    const { page } = await render(null, '/privacidade', [strategy]);
    expect(page.querySelector('header a[href="/"]')?.textContent?.trim()).toBe('Castanha');
    expect(document.title).toBe('Privacidade | Castanha');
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

  describe('current section of the menu (D-03, D-04)', () => {
    /** What the menu marks: the address of the item and its `aria-current`. */
    function marked(page: HTMLElement): [string | null, string | null][] {
      return [...page.querySelectorAll('nav[aria-label="Principal"] a[aria-current]')].map(
        (link) => [link.getAttribute('href'), link.getAttribute('aria-current')],
      );
    }

    const visit = (url: string) =>
      render(person({ is_lab: true }), url, [provideRouter(routes, withComponentInputBinding())]);

    it.each([
      ['/ideias', '/ideias', 'page'],
      ['/ideias?q=filas&pagina=2', '/ideias', 'page'],
      ['/minhas-ideias', '/minhas-ideias', 'page'],
      ['/ideias/nova', '/minhas-ideias', 'true'],
      ['/ideias/i1/editar', '/minhas-ideias', 'true'],
      ['/painel', '/painel', 'page'],
      ['/perfis', '/perfis', 'page'],
    ])('%s marks %s as "%s"', async (url, section, value) => {
      const { page } = await visit(url);
      expect(marked(page)).toEqual([[section, value]]);
    });

    it.each(['/', '/privacidade', '/sair', '/acesso-recusado', '/sem-permissao', '/nao-existe'])(
      '%s marks nothing',
      async (url) => {
        const { page } = await visit(url);
        expect(menu(page)).toHaveLength(4);
        expect(marked(page)).toEqual([]);
      },
    );

    it('on the page of an idea, waits for it to arrive, and forgets it afterwards', async () => {
      const { page, fixture } = await visit('/ideias/i1');
      expect(marked(page)).toEqual([]);
      (await nextRequest('GET', '/ideas/i1')).flush(ideaDetail());
      await settle(fixture);
      expect(marked(page)).toEqual([['/minhas-ideias', 'true']]);
      await TestBed.inject(Router).navigateByUrl('/privacidade');
      await fixture.whenStable();
      expect(marked(page)).toEqual([]);
    });
  });

  it.each(['/', '/acesso-recusado?motivo=dominio'])(
    'at %s, the header depends on who is signed in, not on the screen (D-07)',
    async (url) => {
      const { page, fixture } = await render(person(), url);
      const header = page.querySelector('header')!;
      expect(menu(page)).toEqual(['Catálogo', 'Minhas ideias']);
      expect(header.textContent).toContain('Servidor Um');
      expect(header.querySelector('a[href="/oidc/authenticate/"]')).toBeNull();
      TestBed.inject(SessionService).me.set(null);
      await fixture.whenStable();
      expect(menu(page)).toEqual([]);
      expect(header.textContent).toContain('Entrar');
      expect(header.querySelector('a[href="/sair"]')).toBeNull();
    },
  );

  describe('"Menu" button of the phone (D-05)', () => {
    async function openMenu() {
      const rendered = await render(person(), '/privacidade');
      const button = buttonNamed(rendered.page, 'Menu');
      expect(button.getAttribute('aria-expanded')).toBe('false');
      button.click();
      await rendered.fixture.whenStable();
      expect(button.getAttribute('aria-expanded')).toBe('true');
      return { ...rendered, button };
    }

    it('controls the only block with the items, the name and "Sair"', async () => {
      const { page, button } = await openMenu();
      const block = page.querySelector(`#${button.getAttribute('aria-controls')}`)!;
      expect(block.querySelector('nav[aria-label="Principal"]')).not.toBeNull();
      expect(block.textContent).toContain('Servidor Um');
      expect(block.querySelector('a[href="/sair"]')).not.toBeNull();
      expect(page.querySelectorAll('nav[aria-label="Principal"]')).toHaveLength(1);
    });

    it('closes when used again, and keeps the focus', async () => {
      const { fixture, button } = await openMenu();
      button.click();
      await fixture.whenStable();
      expect(button.getAttribute('aria-expanded')).toBe('false');
      expect(document.activeElement).toBe(button);
    });

    it('closes with Esc from inside, and gives the focus back', async () => {
      const { page, fixture, button } = await openMenu();
      const item = page.querySelector<HTMLElement>('header a[href="/ideias"]')!;
      item.focus();
      item.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
      await fixture.whenStable();
      expect(button.getAttribute('aria-expanded')).toBe('false');
      expect(document.activeElement).toBe(button);
    });

    it('closes when an item is chosen, and the focus goes to the new screen', async () => {
      const { page, fixture, button } = await openMenu();
      page.querySelector<HTMLElement>('header a[href="/minhas-ideias"]')!.click();
      await vi.waitFor(() => expect(TestBed.inject(Router).url).toBe('/minhas-ideias'));
      await fixture.whenStable();
      expect(button.getAttribute('aria-expanded')).toBe('false');
      expect(document.activeElement).toBe(page.querySelector('main'));
    });

    it('closes when the item is the screen already open, and gives the focus back', async () => {
      const { page, fixture, button } = await openMenu();
      await TestBed.inject(Router).navigateByUrl('/minhas-ideias');
      await fixture.whenStable();
      expect(button.getAttribute('aria-expanded')).toBe('false'); // another screen closes it too
      button.click();
      await fixture.whenStable();
      page.querySelector<HTMLElement>('header a[href="/minhas-ideias"]')!.click();
      await fixture.whenStable();
      expect(button.getAttribute('aria-expanded')).toBe('false');
      expect(document.activeElement).toBe(button);
    });

    it('does not exist for an anonymous visitor', async () => {
      const { page } = await render(null);
      expect(page.querySelector('header button')).toBeNull();
    });
  });

  it('calls the system Castanha when it is unavailable (D-88)', async () => {
    const { page, fixture } = await render(null);
    TestBed.inject(SessionService).unavailable.set(true);
    await fixture.whenStable();
    expect(page.querySelector('[role=alert]')?.textContent).toContain(
      'O Castanha está fora do ar no momento. Tente de novo em alguns minutos.',
    );
  });
});
