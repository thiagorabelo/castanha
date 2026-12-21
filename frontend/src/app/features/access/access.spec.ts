import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { CONFIG, httpProviders } from '../../../testing/session';
import { routes } from '../../app.routes';
import { PublicConfig } from '../../core/api.types';
import { BrowserNavigation } from '../../core/browser-navigation';
import { SessionService } from '../../core/session';

describe('access pages', () => {
  const open = vi.fn();

  async function visit(url: string, config: PublicConfig | null = CONFIG) {
    TestBed.configureTestingModule({
      providers: [
        ...httpProviders,
        provideRouter(routes),
        { provide: BrowserNavigation, useValue: { open } },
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
  ])('%s: contact the TI', async (reason, text) => {
    const page = await visit(`/acesso-recusado?motivo=${reason}`);
    expect(page.textContent).toContain(text);
    expect(page.textContent).toContain('Procure a TI');
    expect(page.textContent).not.toContain('registrada');
  });

  it.each(['falha', 'inexistente', ''])('"%s": try again or contact the TI', async (reason) => {
    const page = await visit(`/acesso-recusado?motivo=${reason}`);
    expect(page.textContent).toContain('Não foi possível concluir a entrada');
    expect(page.textContent).toContain('Tente de novo');
    expect(page.textContent).toContain('procure a TI');
    expect(page.textContent).not.toMatch(/token|OIDC|erro \d|inexistente/i);
    expect(links(page)).toContain('/oidc/authenticate/');
  });

  it.each([
    ['with the configuration', CONFIG],
    ['before the configuration arrives', null],
  ])('/saida names the single sign-on %s', async (_, config) => {
    const page = await visit('/saida', config);
    expect(page.textContent).toContain('Você saiu do catálogo');
    expect(page.textContent).toContain('continua aberta neste navegador');
    expect(page.textContent).toContain('computador compartilhado');
    expect(page.textContent).toContain('A sua conta institucional (login único do TRE-PI)');
    expect(page.textContent).not.toContain('Google');
    expect(page.querySelector('a[href="/oidc/authenticate/"]')?.textContent).toContain(
      'Entrar com o login único do TRE-PI',
    );
  });
});
