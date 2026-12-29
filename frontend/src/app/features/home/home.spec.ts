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
    expect(page.querySelector('h1')?.textContent?.trim()).toBe('Toda ideia nasce de uma semente');
    expect(page.textContent).toContain(
      'O sistema de ideias de inovação do Cajuína LAB, o Laboratório de Inovação do TRE-PI.',
    );
    expect(page.textContent).toContain('servidores do TRE-PI');
    expect(page.textContent).toContain('conta institucional');
    expect(page.textContent).toMatch(/cadastr.*avali.*coment/is);
    expect(page.querySelector('a[href="/oidc/authenticate/"]')?.textContent?.trim()).toBe(
      'Entrar com a conta institucional',
    );
    expect(page.querySelector('a[href="/ideias"]')).toBeNull();
    expect(page.textContent).not.toContain('Você saiu');
  });

  it('has the opening in place of the title band, with a decorative chestnut (D-06)', async () => {
    const page = await visit('/');
    expect(page.querySelector('app-page-band')).toBeNull();
    expect(page.querySelector('nav')).toBeNull();
    expect(page.querySelectorAll('h1')).toHaveLength(1);
    expect(page.querySelector('img')?.getAttribute('alt')).toBe('');
  });

  it('says in three blocks what people do here (D-10)', async () => {
    const page = await visit('/');
    const blocks = [...page.querySelectorAll('h2')].map((title) => [
      title.textContent?.trim(),
      title.nextElementSibling?.textContent?.trim(),
    ]);
    expect(blocks).toEqual([
      ['Cadastre', 'Registre a sua ideia. Se quiser, a IA dá uma orientação.'],
      ['Avalie', 'Dê de 1 a 5 estrelas às ideias dos colegas.'],
      ['Comente', 'Ajude a melhorar as propostas.'],
    ]);
  });

  it('says who can use it, without a title, after the blocks (D-11)', async () => {
    const page = await visit('/');
    expect(page.textContent).not.toContain('Quem pode usar');
    expect([...page.querySelectorAll('p')].at(-1)?.textContent?.trim()).toBe(
      'Todos os servidores do TRE-PI, com a conta institucional. A participação é voluntária.',
    );
  });

  it('leads to the catalog instead of the login when there is a session', async () => {
    const page = await visit('/', person());
    expect(page.querySelector('a[href="/ideias"]')?.textContent?.trim()).toBe('Ver as ideias'); // D-74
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
