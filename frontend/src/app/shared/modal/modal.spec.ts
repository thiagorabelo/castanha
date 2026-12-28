import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';

import { buttonNamed, textOf } from '../../../testing/ideas';
import { Modal } from './modal';

@Component({
  imports: [Modal],
  template: `
    <button type="button" (click)="open.set(true)">Abrir</button>
    @if (open()) {
      <app-modal heading="Um título" (closed)="open.set(false)">
        <button type="button">Primeiro</button>
        <p>Um texto</p>
        <a href="/ideias">Último</a>
      </app-modal>
    }
  `,
})
class Host {
  readonly open = signal(false);
}

describe('Modal (R207, FR-218)', () => {
  async function render() {
    const fixture = TestBed.createComponent(Host);
    const page = fixture.nativeElement as HTMLElement;
    document.body.appendChild(page); // focus needs a node in the document
    onTestFinished(() => page.remove());
    await fixture.whenStable();
    const opener = buttonNamed(page, 'Abrir');
    opener.focus();
    opener.click();
    await fixture.whenStable();
    const dialog = () => page.querySelector<HTMLElement>('[role=dialog]');
    const press = async (key: string, shiftKey = false) => {
      const event = new KeyboardEvent('keydown', {
        key,
        shiftKey,
        bubbles: true,
        cancelable: true,
      });
      document.activeElement!.dispatchEvent(event);
      await fixture.whenStable();
      return event;
    };
    return { page, opener, dialog, press };
  }

  it('is a modal dialog named by its title', async () => {
    const { page, dialog } = await render();
    expect(dialog()!.getAttribute('aria-modal')).toBe('true');
    const title = page.querySelector<HTMLElement>(`#${dialog()!.getAttribute('aria-labelledby')}`)!;
    expect(title.tagName).toBe('H2');
    expect(textOf(title)).toBe('Um título');
  });

  it('receives the focus and keeps it inside, in both directions', async () => {
    const { page, press } = await render();
    const first = buttonNamed(page, 'Primeiro');
    const last = page.querySelector('a')!;
    expect(document.activeElement).toBe(first);
    expect((await press('Tab', true)).defaultPrevented).toBe(true);
    expect(document.activeElement).toBe(last);
    expect((await press('Tab')).defaultPrevented).toBe(true);
    expect(document.activeElement).toBe(first);
    // Between them the browser itself moves the focus.
    expect((await press('Tab')).defaultPrevented).toBe(false);
  });

  it('still holds the keyboard after a click on a text of the dialog', async () => {
    const { page, dialog, press } = await render();
    dialog()!.focus(); // what the browser does on such a click
    expect(document.activeElement).toBe(dialog());
    await press('Tab', true);
    expect(document.activeElement).toBe(page.querySelector('a'));
  });

  it('closes with Esc and gives the focus back to what opened it', async () => {
    const { opener, dialog, press } = await render();
    await press('Escape');
    expect(dialog()).toBeNull();
    expect(document.activeElement).toBe(opener);
  });
});
