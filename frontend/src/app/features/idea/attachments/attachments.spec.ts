import { TestBed } from '@angular/core/testing';

import { attachment, buttonNamed, textOf } from '../../../../testing/ideas';
import { Attachment } from '../../../core/api.types';
import { Attachments } from './attachments';

const IMAGE = attachment({
  id: 'img',
  name: 'planta.png',
  kind: 'IMAGE',
  mime_type: 'image/png',
  size_bytes: 842_035,
  download_url: '/api/v1/attachments/img/download',
});
const VIDEO = attachment({
  id: 'vid',
  name: 'demo.mov',
  kind: 'VIDEO',
  mime_type: 'video/quicktime',
  download_url: '/api/v1/attachments/vid/download',
});

describe('Attachments (FR-214)', () => {
  async function render(...items: Attachment[]) {
    const fixture = TestBed.createComponent(Attachments);
    fixture.componentRef.setInput('attachments', items);
    const page = fixture.nativeElement as HTMLElement;
    document.body.appendChild(page); // focus needs a node in the document
    onTestFinished(() => page.remove());
    await fixture.whenStable();
    const open = async (name: string) => {
      const button = buttonNamed(page, name);
      button.focus();
      button.click();
      await fixture.whenStable();
      return page.querySelector<HTMLElement>('[role=dialog]')!;
    };
    return { fixture, page, open };
  }

  it('shows name, size and "Baixar", named by the file (D-29, D-30)', async () => {
    const { page } = await render(IMAGE, VIDEO);
    const [row] = page.querySelectorAll('li');
    expect(textOf(row)).toContain('planta.png');
    expect(textOf(row)).toContain('822 KB');
    const links = [...page.querySelectorAll<HTMLAnchorElement>('li a')];
    expect(links.map(textOf)).toEqual(['Baixar planta.png', 'Baixar demo.mov']);
    expect(links[0].getAttribute('href')).toBe(IMAGE.download_url);
    expect(links[0].hasAttribute('download')).toBe(true);
  });

  it('opens images and videos from the square, a named button (D-90)', async () => {
    const { page } = await render(IMAGE, VIDEO);
    const [image, video] = page.querySelectorAll<HTMLElement>('li button');
    expect(textOf(image)).toBe('Abrir a imagem planta.png');
    const thumbnail = image.querySelector('img')!;
    expect(thumbnail.getAttribute('src')).toBe(IMAGE.download_url);
    expect(thumbnail.getAttribute('loading')).toBe('lazy');
    expect(thumbnail.getAttribute('alt')).toBe('');
    expect(textOf(video.querySelector('[aria-hidden=true]')!)).toBe('MOV');
    expect(textOf(video)).toContain('Abrir o vídeo demo.mov');
  });

  it('never shows a PDF: its square has no action nor focus', async () => {
    const { page } = await render(attachment());
    const row = page.querySelector('li')!;
    expect(textOf(row.querySelector('[aria-hidden=true]')!)).toBe('PDF');
    expect(row.querySelector('button, [tabindex], iframe, embed, object, [target]')).toBeNull();
    expect(row.querySelectorAll('a')).toHaveLength(1);
  });

  it('opens the whole image: title, "Fechar", content and "Baixar", in this order', async () => {
    const { page, open } = await render(IMAGE);
    const dialog = await open('Abrir a imagem');
    const parts = [...dialog.querySelectorAll<HTMLElement>('h2, button, img, a')];
    expect(parts.map((part) => part.tagName)).toEqual(['H2', 'BUTTON', 'IMG', 'A']);
    expect(textOf(parts[0])).toBe('planta.png');
    expect(textOf(parts[1])).toBe('Fechar');
    expect(parts[2].getAttribute('src')).toBe(IMAGE.download_url);
    expect(parts[2].getAttribute('alt')).toBe('Imagem anexada: planta.png');
    expect(textOf(parts[3])).toBe('Baixar planta.png');
    expect(document.activeElement).toBe(parts[1]);

    parts[1].click();
    await vi.waitFor(() => expect(page.querySelector('[role=dialog]')).toBeNull());
    expect(document.activeElement).toBe(buttonNamed(page, 'Abrir a imagem'));
  });

  it('shows the video with controls, stopped and loading only its beginning', async () => {
    const { open } = await render(VIDEO);
    const video = (await open('Abrir o vídeo')).querySelector('video')!;
    expect(video.getAttribute('src')).toBe(VIDEO.download_url);
    expect(video.controls).toBe(true);
    expect(video.autoplay).toBe(false);
    expect(video.getAttribute('preload')).toBe('metadata');
  });

  it.each([
    ['image', IMAGE, 'Abrir a imagem', 'img'],
    ['video', VIDEO, 'Abrir o vídeo', 'video'],
  ])('says when the browser cannot show the %s, and keeps "Baixar"', async (...args) => {
    const [, item, name, tag] = args;
    const { fixture, page, open } = await render(item);
    const dialog = await open(name);
    dialog.querySelector(tag)!.dispatchEvent(new Event('error'));
    await fixture.whenStable();
    expect(textOf(dialog.querySelector('[role=alert]')!)).toBe(
      'O navegador não conseguiu mostrar este arquivo. Use o botão Baixar.',
    );
    expect(dialog.querySelector(tag)).toBeNull();
    expect(textOf(dialog.querySelector('a')!)).toContain('Baixar');

    // Opening again is a new attempt.
    buttonNamed(dialog, 'Fechar').click();
    await fixture.whenStable();
    expect(page.querySelector('[role=dialog]')).toBeNull();
    expect((await open(name)).querySelector(tag)).not.toBeNull();
  });
});
