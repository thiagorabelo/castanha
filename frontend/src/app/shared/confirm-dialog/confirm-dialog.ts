import { Component, computed, input, output, signal } from '@angular/core';

import { Modal } from '../modal/modal';

/** Whether the dialog asks for a justification, and whether it may be left empty. */
export type JustificationMode = 'none' | 'optional' | 'required';

export const JUSTIFICATION_MAX_LENGTH = 2000;

let nextId = 0;

/**
 * Modal confirmation (FR-072), over `app-modal`: Escape cancels.
 *
 * The parent shows it with `@if` and keeps it open while the request runs, so that a refusal from
 * the server is read in the same place (`error`).
 */
@Component({
  selector: 'app-confirm-dialog',
  imports: [Modal],
  template: `
    <app-modal [heading]="heading()" [describedBy]="ids.message" (closed)="cancel()">
      <p [id]="ids.message">{{ message() }}</p>
      <form class="space-y-2" novalidate (submit)="submit($event)">
        @if (justification() !== 'none') {
          <label class="font-bold" [for]="ids.field">
            Justificativa ({{ required() ? 'obrigatória' : 'opcional' }})
          </label>
          @if (reminder()) {
            <p class="notice" [id]="ids.reminder">
              Não divulgue quem é o autor da ideia, nem por indícios: ele ainda não foi revelado aos
              demais servidores.
            </p>
          }
          <textarea
            #field
            class="field"
            rows="4"
            [id]="ids.field"
            [maxLength]="max"
            [required]="required()"
            [attr.aria-invalid]="missing() || null"
            [attr.aria-describedby]="describedBy()"
            [value]="text()"
            (input)="text.set($any($event.target).value)"
          ></textarea>
          @if (missing()) {
            <p role="alert" class="error" [id]="ids.missing">Informe a justificativa.</p>
          }
        }
        @if (error()) {
          <p role="alert" class="error">{{ error() }}</p>
        }
        <p class="flex flex-wrap gap-3">
          <button type="submit" class="button" [attr.aria-disabled]="busy()">
            {{ confirmLabel() }}
          </button>
          <button type="button" class="button-secondary" (click)="cancel()">
            {{ cancelLabel() }}
          </button>
        </p>
      </form>
    </app-modal>
  `,
})
export class ConfirmDialog {
  readonly heading = input.required<string>();
  readonly message = input.required<string>();
  readonly confirmLabel = input('Confirmar');
  /** The button that gives up, for a dialog that is already about cancelling (R207). */
  readonly cancelLabel = input('Cancelar');
  readonly justification = input<JustificationMode>('none');
  /** FR-063: while the author is not revealed, next to the justification, with no click. */
  readonly reminder = input(false);
  readonly busy = input(false);
  /** The server's answer to the last attempt. */
  readonly error = input('');

  /** The justification without surrounding spaces, or null when none was asked or given. */
  readonly confirmed = output<string | null>();
  readonly cancelled = output<void>();

  protected readonly max = JUSTIFICATION_MAX_LENGTH;
  protected readonly text = signal('');
  protected readonly missing = signal(false);
  protected readonly required = computed(() => this.justification() === 'required');
  protected readonly ids = (() => {
    const id = `dialogo-${++nextId}`;
    return {
      message: `${id}-texto`,
      field: `${id}-justificativa`,
      reminder: `${id}-lembrete`,
      missing: `${id}-falta`,
    };
  })();
  protected readonly describedBy = computed(
    () =>
      [this.reminder() && this.ids.reminder, this.missing() && this.ids.missing]
        .filter(Boolean)
        .join(' ') || null,
  );

  protected submit(event: Event): void {
    event.preventDefault();
    if (this.busy()) {
      return;
    }
    const text = this.text().trim();
    if (this.required() && !text) {
      this.missing.set(true);
      document.getElementById(this.ids.field)?.focus();
      return;
    }
    this.missing.set(false);
    this.confirmed.emit(this.justification() === 'none' ? null : text || null);
  }

  protected cancel(): void {
    this.cancelled.emit();
  }
}
