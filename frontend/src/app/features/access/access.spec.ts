import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { CONFIG, httpProviders, person } from '../../../testing/session';
import { routes } from '../../app.routes';
import { PublicConfig } from '../../core/api.types';
import { BrowserNavigation } from '../../core/browser-navigation';
import { SessionService } from '../../core/session';

describe('access pages', () => {
  const open = vi.fn();
  const back = vi.fn();
  const hasPrevious = vi.fn(() => true);

  beforeEach(() => back.mockReset());

  async function visit(url: string, config: PublicConfig | null = CONFIG) {
    TestBed.configureTestingModule({
      providers: [
        ...httpProviders,
        provideRouter(routes),
        { provide: BrowserNavigation, useValue: { open, back, hasPrevious } },
      ],
    });
    TestBed.inject(SessionService).config.set(config);
    const harness = await RouterTestingHarness.create(url);
    return harness.routeNativeElement!;
  }

  function links(page: HTMLElement) {
    return [...page.querySelectorAll('a')].map((link) => link.getAttribute('href'));
  }

  afterEach(() => expect(open).not.toHaveBeenCalled()); // no page starts the login by itself

  it('dominio: only institutional accounts; the attempt was recorded', async () => {
    const page = await visit('/acesso-recusado?motivo=dominio');
    expect(page.textContent).toContain('só aceita a conta institucional');
    expect(page.textContent).toContain('tentativa foi registrada');
    expect(links(page)).toContain('/privacidade');
    const other = page.querySelector('a[href="/oidc/authenticate/?trocar_conta=1"]');
    expect(other?.textContent).toContain('Entrar com outra conta');
  });

  it.each([
    ['cadastro', 'já está ligado a outro cadastro'],
    ['desativado', 'está desativado'],
  ])('%s: contact the Laboratório, only by its name (FR-312)', async (reason, text) => {
    const page = await visit(`/acesso-recusado?motivo=${reason}`);
    const shown = page.textContent!.replace(/\s+/g, ' ');
    expect(shown).toContain(text);
    expect(shown).toContain('Procure o Laboratório de Inovação Cajuína LAB');
    expect(shown).not.toMatch(/\bTI\b/);
    expect(shown).not.toMatch(/@|\d/); // neither an e-mail nor a phone number
    expect(links(page).join(' ')).not.toMatch(/mailto:|tel:/);
    expect(shown).not.toContain('registrada');
  });

  it.each(['dominio', 'cadastro', 'desativado', 'falha', 'inexistente'])(
    '%s: never mentions the admin (FR-310)',
    async (reason) => {
      const page = await visit(`/acesso-recusado?motivo=${reason}`);
      expect(page.textContent).not.toMatch(/\badmin\b|painel/i);
    },
  );

  it.each(['falha', 'inexistente', ''])('"%s": try again or contact the TI', async (reason) => {
    const page = await visit(`/acesso-recusado?motivo=${reason}`);
    expect(page.textContent).toContain('Não foi possível concluir a entrada');
    expect(page.textContent).toContain('Tente de novo');
    expect(page.textContent).toContain('procure a TI');
    expect(page.textContent).not.toMatch(/token|OIDC|erro \d|inexistente/i);
    expect(links(page)).toContain('/oidc/authenticate/');
  });

  it.each([
    ['dominio', 'O Castanha só aceita a conta institucional do TRE-PI'],
    ['cadastro', 'já está ligado a outro cadastro do Castanha.'],
    ['desativado', 'O seu cadastro no Castanha está desativado.'],
    ['desativado', 'se precisar voltar a usar o Castanha.'],
    ['falha', 'Tente de novo em alguns minutos.'],
  ])('%s: the system is called Castanha (D-56)', async (reason, text) => {
    const page = await visit(`/acesso-recusado?motivo=${reason}`);
    expect(page.textContent?.replace(/\s+/g, ' ')).toContain(text);
    expect(page.textContent).not.toMatch(/catálogo/i);
  });

  it('the title of the tab also says Castanha (D-88)', async () => {
    await visit('/acesso-recusado?motivo=dominio');
    expect(TestBed.inject(Title).getTitle()).toBe('Acesso ao Castanha');
  });

  it.each(['/sem-permissao', '/pagina-que-nao-existe'])(
    '%s: "Voltar ao catálogo" looks like a button and is still a link (D-57)',
    async (url) => {
      const page = await visit(url);
      const link = page.querySelector('a[href="/ideias"]')!;
      expect(link.textContent?.trim()).toBe('Voltar ao catálogo');
      expect(link.classList).toContain('button');
      expect(link.getAttribute('role')).toBeNull();
    },
  );

  describe('/sair', () => {
    const button = (page: HTMLElement, name: string) =>
      [...page.querySelectorAll('button')].find((item) => item.textContent?.trim() === name)!;

    it('warns about the institutional account and the other systems', async () => {
      const page = await visit('/sair');
      expect(page.querySelector('h1')?.textContent).toContain('Sair');
      expect(page.textContent).toContain('conta institucional (login único do TRE-PI)');
      expect(page.textContent).toContain('outros sistemas');
    });

    it('leaves only by a POST with the current CSRF token', async () => {
      const page = await visit('/sair');
      const form = page.querySelector<HTMLFormElement>('form[action="/oidc/logout/"]')!;
      expect(form.method).toBe('post');
      document.cookie = 'csrftoken=token-2; path=/';
      form.addEventListener('submit', (event) => event.preventDefault());
      button(page, 'Confirmar').click();
      expect(new FormData(form).get('csrfmiddlewaretoken')).toBe('token-2');
    });

    it('goes back to the previous page when cancelled', async () => {
      hasPrevious.mockReturnValue(true);
      const page = await visit('/sair');
      button(page, 'Cancelar').click();
      expect(back).toHaveBeenCalledOnce();
      expect(TestBed.inject(Router).url).toBe('/sair');
    });

    it.each([
      ['the catalog', person(), '/ideias'],
      ['the home page, without a session', null, '/'],
    ])('without a previous page, cancelling leads to %s', async (_, me, url) => {
      hasPrevious.mockReturnValue(false);
      const page = await visit('/sair');
      TestBed.inject(SessionService).me.set(me);
      button(page, 'Cancelar').click();
      await vi.waitFor(() => expect(TestBed.inject(Router).url).toBe(url));
      expect(back).not.toHaveBeenCalled();
    });
  });

  it('/saida no longer exists', async () => {
    expect((await visit('/saida')).textContent).toContain('Página não encontrada');
  });
});
