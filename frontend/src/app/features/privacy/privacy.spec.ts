import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { CONFIG, httpProviders } from '../../../testing/session';
import { PublicConfig } from '../../core/api.types';
import { SessionService } from '../../core/session';
import { Privacy } from './privacy';

describe('Privacy', () => {
  async function open(config: Partial<PublicConfig> | null = {}): Promise<HTMLElement> {
    TestBed.configureTestingModule({ providers: [...httpProviders, provideRouter([])] });
    TestBed.inject(SessionService).config.set(config && { ...CONFIG, ...config });
    const fixture = TestBed.createComponent(Privacy);
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  async function text(config: Partial<PublicConfig> | null = {}): Promise<string> {
    return (await open(config)).textContent!.replace(/\s+/g, ' ');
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

  describe('who sees and does what (spec 003, FR-311)', () => {
    /** The text between the title of a part and the next one. */
    async function part(title: string): Promise<string> {
      const page = await open();
      const heading = [...page.querySelectorAll('h2[tabindex="-1"]')].find(
        (item) => item.textContent!.trim() === title,
      )!;
      let content = '';
      for (
        let item = heading.nextElementSibling;
        item && item.tagName !== 'H2';
        item = item.nextElementSibling
      ) {
        content += ` ${item.textContent}`;
      }
      return content.replace(/\s+/g, ' ');
    }

    it('"Como você entra": the Laboratório sees the records and deactivates accesses', async () => {
      const content = await part('Como você entra');
      expect(content).toContain('para que o Laboratório de Inovação possa investigar');
      expect(content.match(/No Castanha, só o Laboratório vê esse registro\./g)).toHaveLength(2);
      expect(content).toContain('quando o Laboratório desativa o seu acesso');
    });

    it('"Quais dados são tratados": who changed the prompt of the AI, and why it is kept', async () => {
      expect(await part('Quais dados são tratados e para quê')).toMatch(
        /Perfis e decisões:.*criou, reativou ou excluiu uma versão do prompt da IA.*para prestação de contas\./,
      );
    });

    it('"Quem vê cada dado": one exception, with the votes in the admin', async () => {
      const content = await part('Quem vê cada dado');
      expect(content).toContain(
        'Há uma só exceção: o Laboratório de Inovação pode ver o autor mesmo durante a votação',
      );
      expect(content).toMatch(/no admin.*pode ver e corrigir os votos, com as notas individuais/);
      expect(content).toContain('Só o Laboratório vê quem mudou o prompt da IA.');
    });

    it('"Prazos": the records of decisions stay as long as the Castanha exists', async () => {
      expect(await part('Por quanto tempo os dados são guardados')).toMatch(
        /registros de decisões ficam guardados enquanto o Castanha existir/,
      );
    });

    it('"Seus direitos": the officer decides and the Laboratório executes', async () => {
      expect(await part('Seus direitos e contato')).toContain(
        'O encarregado decide sobre o pedido, e o Laboratório de Inovação elimina os dados e libera e-mails no Castanha.',
      );
    });

    it.each([
      ['with the configuration', {}],
      ['without the configuration', null],
    ])('never mentions the TI nor the old name of the admin %s', async (_, config) => {
      const page = await text(config);
      expect(page).not.toMatch(/\bTI\b/);
      expect(page).not.toMatch(/painel/i);
    });
  });

  it('still opens without the configuration', async () => {
    const page = await text(null);
    expect(page).toContain('Não foi possível carregar');
    expect(page).not.toContain('serviço de login desta instalação');
  });

  it.each([
    ['with the configuration', {}],
    ['without the configuration', null],
  ])('never calls the system "catálogo" %s (D-88)', async (_, config) => {
    const page = await text(config);
    expect(page).not.toMatch(/catálogo/i);
    expect(page).toContain('O Castanha não recebe nem guarda a sua senha');
    expect(page).toContain('enquanto o Castanha existir');
  });

  it('warns that the periods and the contact were not loaded, and only then (D-87)', async () => {
    const warning = (await open(null)).querySelector('[role="alert"]');
    expect(warning!.classList).toContain('notice');
    expect(warning!.textContent!.replace(/\s+/g, ' ').trim()).toBe(
      'Não foi possível carregar os prazos e o canal de contato desta instalação. ' +
        'Recarregue a página em alguns minutos.',
    );
    TestBed.resetTestingModule();
    expect((await open()).querySelector('[role="alert"]')).toBeNull();
  });

  describe('"Nesta página" (D-70)', () => {
    const shortcutsOf = (page: HTMLElement) => [
      ...page.querySelectorAll<HTMLAnchorElement>('nav[aria-labelledby="nesta-pagina"] li a'),
    ];

    it('has one shortcut for each part, in order, before the text', async () => {
      const page = await open();
      const nav = page.querySelector('nav[aria-labelledby="nesta-pagina"]')!;
      expect(nav.querySelector('h2')!.textContent).toBe('Nesta página');
      const parts = [...page.querySelectorAll('h2')].filter((title) => !nav.contains(title));
      expect(parts).toHaveLength(6);
      expect(shortcutsOf(page).map((link) => link.textContent!.trim())).toEqual(
        parts.map((title) => title.textContent!.trim()),
      );
      for (const part of parts) {
        expect(nav.compareDocumentPosition(part)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
      }
    });

    it('moves the focus to the title of the part, without leaving the page', async () => {
      const page = await open();
      document.body.append(page); // only what is in the document takes the focus
      const scroll = vi.fn();
      for (const link of shortcutsOf(page)) {
        const title = [...page.querySelectorAll('h2')].find(
          (item) => item.textContent!.trim() === link.textContent!.trim(),
        )!;
        title.scrollIntoView = scroll;
        // With <base href="/">, "#part" alone would lead to the home page.
        expect(link.getAttribute('href')).toBe(`/privacidade#${title.id}`);
        const click = new MouseEvent('click', { bubbles: true, cancelable: true });
        link.dispatchEvent(click);
        expect(click.defaultPrevented).toBe(true);
        expect(document.activeElement).toBe(title);
      }
      expect(scroll).toHaveBeenCalledTimes(6);
    });
  });
});
