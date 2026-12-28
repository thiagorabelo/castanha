import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { CONFIG, httpProviders } from '../../../testing/session';
import { PublicConfig } from '../../core/api.types';
import { SessionService } from '../../core/session';
import { Privacy } from './privacy';

describe('Privacy', () => {
  async function text(config: Partial<PublicConfig> | null = {}): Promise<string> {
    TestBed.configureTestingModule({ providers: [...httpProviders, provideRouter([])] });
    TestBed.inject(SessionService).config.set(config && { ...CONFIG, ...config });
    const fixture = TestBed.createComponent(Privacy);
    await fixture.whenStable();
    return (fixture.nativeElement as HTMLElement).textContent!.replace(/\s+/g, ' ');
  }

  it('shows both periods, the contact and the AI provider from the configuration', async () => {
    const page = await text();
    expect(page).toContain('90 dias');
    expect(page).toContain('45 dias');
    expect(page).toContain('encarregado@tre-pi.example');
    expect(page).toContain('Provedor X, que não guarda o conteúdo.');
  });

  it.each([
    ['with the configuration', {}],
    ['without the configuration', null],
  ])('names the single sign-on %s', async (_, config) => {
    const page = await text(config);
    expect(page).toContain('A entrada usa o login único do TRE-PI');
    expect(page).not.toContain('Google');
  });

  it('calls the system Castanha', async () => {
    const page = await text();
    expect(page).toContain('o Castanha trata');
    expect(page).not.toContain('Catálogo de Ideias de Inovação');
  });

  it('says so when a value is not configured or not loaded', async () => {
    expect(await text({ privacy_contact: '', ai_provider_notice: '' })).toContain(
      'ainda não foi informado',
    );
  });

  it.each([
    ['with the configuration', {}],
    ['without the configuration', null],
  ])('tells about the extra data sent by the login %s (FR-100, FR-111)', async (_, config) => {
    const page = await text(config);
    expect(page).toContain(
      'O login único envia também o seu CPF, o seu vínculo com o TRE-PI e outros dados do seu perfil',
    );
    expect(page).toContain('O Castanha não usa esses dados');
    expect(page).toContain('só enquanto a sua sessão estiver aberta');
  });

  it('tells that each e-mail change is recorded only with the person, the date and the time', async () => {
    const page = await text();
    expect(page).toContain(
      'Cada troca do seu e-mail percebida na entrada é registrada só com a pessoa, a data e a hora',
    );
    expect(page).toContain('sem o e-mail antigo nem o novo');
  });

  it('still opens without the configuration', async () => {
    const page = await text(null);
    expect(page).toContain('Não foi possível carregar');
    expect(page).not.toContain('serviço de login desta instalação');
  });
});
