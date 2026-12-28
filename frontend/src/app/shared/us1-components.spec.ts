import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';

import { choose, buttonNamed, fileOf, textOf } from '../../testing/ideas';
import { CONFIG, httpProviders } from '../../testing/session';
import { SessionService } from '../core/session';
import { AiDisclaimer } from './ai-disclaimer';
import { FileUpload } from './file-upload';
import { PrivacyNotice } from './privacy-notice';

@Component({
  imports: [FileUpload, PrivacyNotice, AiDisclaimer],
  template: `
    <app-privacy-notice id="aviso" />
    <app-file-upload [(files)]="files" [existing]="existing()" describedBy="aviso" />
    <app-ai-disclaimer text="Gerada por IA." />
  `,
})
class Host {
  readonly files = signal<File[]>([]);
  readonly existing = signal(0);
}

describe('US1 shared components', () => {
  async function render(existing = 0) {
    TestBed.configureTestingModule({ providers: httpProviders });
    TestBed.inject(SessionService).config.set(CONFIG);
    const fixture = TestBed.createComponent(Host);
    fixture.componentInstance.existing.set(existing);
    await fixture.whenStable();
    const page = fixture.nativeElement as HTMLElement;
    const pick = async (...files: File[]) => {
      choose(page, ...files);
      await fixture.whenStable();
    };
    return { page, pick, files: fixture.componentInstance.files };
  }

  it('warns against personal data, without asking for a click', async () => {
    const { page } = await render();
    const notice = page.querySelector<HTMLElement>('#aviso')!;
    expect(textOf(notice)).toMatch(/não inclua seu nome nem outros dados pessoais/i);
    expect(notice.querySelector('button, input')).toBeNull();
  });

  it('has a title of its own, with the whole warning below it (D-40)', async () => {
    const { page } = await render();
    const notice = page.querySelector<HTMLElement>('#aviso')!;
    expect(textOf(notice.querySelector('h3')!)).toBe('Não inclua dados pessoais');
    expect(textOf(notice.querySelector('p')!)).toBe(
      'Não inclua seu nome nem outros dados pessoais, seus ou de outras pessoas, no título, ' +
        'na descrição ou nos anexos. O que você escrever aparece como está.',
    );
  });

  it('shows the disclaimer of the API', async () => {
    const { page } = await render();
    expect(textOf(page.querySelector('app-ai-disclaimer')!)).toContain('Gerada por IA.');
  });

  describe('file upload', () => {
    it('ties the field to the notice and to the limits, shown beforehand', async () => {
      const { page } = await render();
      const input = page.querySelector<HTMLInputElement>('input[type=file]')!;
      expect(page.querySelector(`label[for="${input.id}"]`)).not.toBeNull();
      const described = input.getAttribute('aria-describedby')!.split(' ');
      expect(described).toContain('aviso');
      const text = described.map((id) => textOf(page.querySelector(`#${id}`)!)).join(' ');
      expect(text).toContain('Até 5 anexos');
      expect(text).toContain('20 MB');
      expect(text).toContain('200 MB');
      expect(text).toContain('PDF');
    });

    it('lists and removes the chosen files', async () => {
      const { page, pick, files } = await render();
      await pick(fileOf('a.pdf', 'application/pdf'), fileOf('b.png', 'image/png'));
      expect(files().map((file) => file.name)).toEqual(['a.pdf', 'b.png']);
      buttonNamed(page, 'Retirar a.pdf').click();
      expect(files().map((file) => file.name)).toEqual(['b.png']);
    });

    it('tells that the metadata of videos are kept', async () => {
      const { page, pick } = await render();
      await pick(fileOf('a.pdf', 'application/pdf'));
      expect(textOf(page)).not.toContain('metadados');
      await pick(fileOf('demo.mov', ''));
      expect(textOf(page)).toMatch(/metadados do vídeo são mantidos e podem identificar você/);
    });

    it('refuses what is over the limits and says which limit', async () => {
      const { page, pick, files } = await render(4);
      const megabyte = 1024 * 1024;
      await pick(fileOf('grande.pdf', 'application/pdf', 21 * megabyte));
      expect(files()).toEqual([]);
      expect(textOf(page.querySelector('[role=alert]')!)).toMatch(/grande\.pdf.*20 MB/);
      await pick(fileOf('v.mp4', 'video/mp4', 150 * megabyte));
      expect(files().length).toBe(1);
      expect(page.querySelector('[role=alert]')).toBeNull();
      await pick(fileOf('mais.pdf', 'application/pdf'));
      expect(files().length).toBe(1);
      expect(textOf(page.querySelector('[role=alert]')!)).toContain('até 5 anexos');
    });
  });
});
