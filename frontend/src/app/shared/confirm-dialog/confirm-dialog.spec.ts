import { TestBed } from '@angular/core/testing';

import { buttonNamed, textOf } from '../../../testing/ideas';
import { ConfirmDialog } from './confirm-dialog';

describe('ConfirmDialog (R207)', () => {
  async function render(inputs: Record<string, unknown> = {}) {
    const fixture = TestBed.createComponent(ConfirmDialog);
    fixture.componentRef.setInput('heading', 'Um título?');
    fixture.componentRef.setInput('message', 'Um texto.');
    for (const [name, value] of Object.entries(inputs)) {
      fixture.componentRef.setInput(name, value);
    }
    const cancelled = vi.fn();
    fixture.componentInstance.cancelled.subscribe(cancelled);
    await fixture.whenStable();
    const page = fixture.nativeElement as HTMLElement;
    return { page, cancelled, labels: [...page.querySelectorAll('button')].map(textOf) };
  }

  it('gives up with "Cancelar" when nothing else is said', async () => {
    const { page, cancelled, labels } = await render();
    expect(labels).toEqual(['Confirmar', 'Cancelar']);
    buttonNamed(page, 'Cancelar').click();
    expect(cancelled).toHaveBeenCalledOnce();
  });

  it('accepts another text to give up (D-89)', async () => {
    const { page, cancelled, labels } = await render({
      confirmLabel: 'Descartar',
      cancelLabel: 'Continuar editando',
    });
    expect(labels).toEqual(['Descartar', 'Continuar editando']);
    buttonNamed(page, 'Continuar editando').click();
    expect(cancelled).toHaveBeenCalledOnce();
  });
});
