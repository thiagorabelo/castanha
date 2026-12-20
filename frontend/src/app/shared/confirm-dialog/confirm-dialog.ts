import {
  Component,
  ElementRef,
  Injector,
  OnDestroy,
  afterNextRender,
  computed,
  inject,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';

/** Whether the dialog asks for a justification, and whether it may be left empty. */
export type JustificationMode = 'none' | 'optional' | 'required';

export const JUSTIFICATION_MAX_LENGTH = 2000;

const FOCUSABLE = 'button, textarea, input, select, a[href], [tabindex]:not([tabindex="-1"])';
let nextId = 0;

/**
 * Modal confirmation (FR-072), after the WAI-ARIA APG dialog pattern: the focus goes inside and
 * stays there, Escape cancels, and on closing the focus returns to whatever opened it.
 *
 * The parent shows it with `@if` and keeps it open while the request runs, so that a refusal from
 * the server is read in the same place (`error`).
 */
@Component({
  selector: 'app-confirm-dialog',
  template: `
    <div class="fixed inset-0 z-50 flex items-center justify-center bg-gray-900/60 p-4">
      <div
        #panel
        role="dialog"
        aria-modal="true"
        class="max-h-full w-full max-w-lg overflow-y-auto rounded bg-white p-6 text-gray-900 shadow-lg"
        [attr.aria-labelledby]="ids.heading"
        [attr.aria-describedby]="ids.message"
        (keydown)="keydown($event)"
      >
        <h2 class="!mt-0" [id]="ids.heading">{{ heading() }}</h2>
        <p [id]="ids.message">{{ message() }}</p>
        <form class="space-y-2" novalidate (submit)="submit($event)">
          @if (justification() !== 'none') {
            <label class="font-bold" [for]="ids.field">
              Justificativa ({{ required() ? 'obrigatória' : 'opcional' }})
            </label>
            @if (reminder()) {
              <p class="notice" [id]="ids.reminder">
                Não divulgue quem é o autor da ideia, nem por indícios: ele ainda não foi revelado
                aos demais servidores.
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
            <button type="button" class="button-secondary" (click)="cancel()">Cancelar</button>
          </p>
        </form>
      </div>
    </div>
  `,
})
export class ConfirmDialog implements OnDestroy {
  private readonly injector = inject(Injector);
  private readonly opener = document.activeElement as HTMLElement | null;
  private readonly panel = viewChild.required<ElementRef<HTMLElement>>('panel');

  readonly heading = input.required<string>();
  readonly message = input.required<string>();
  readonly confirmLabel = input('Confirmar');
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
      heading: `${id}-titulo`,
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

  constructor() {
    afterNextRender(() => this.focusables()[0]?.focus(), { injector: this.injector });
  }

  ngOnDestroy(): void {
    if (this.opener?.isConnected) {
      this.opener.focus();
    }
  }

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

  protected keydown(event: KeyboardEvent): void {
    if (event.key === 'Escape') {
      event.preventDefault();
      this.cancel();
    } else if (event.key === 'Tab') {
      this.keepFocusInside(event);
    }
  }

  private keepFocusInside(event: KeyboardEvent): void {
    const items = this.focusables();
    const first = items[0];
    const last = items.at(-1);
    if (!first || !last) {
      return;
    }
    const active = document.activeElement;
    if (event.shiftKey && (active === first || !this.panel().nativeElement.contains(active))) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault();
      first.focus();
    }
  }

  private focusables(): HTMLElement[] {
    return [...this.panel().nativeElement.querySelectorAll<HTMLElement>(FOCUSABLE)];
  }
}
