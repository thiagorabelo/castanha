import {
  Component,
  ElementRef,
  Injector,
  OnDestroy,
  afterNextRender,
  booleanAttribute,
  inject,
  input,
  output,
  viewChild,
} from '@angular/core';

const FOCUSABLE = 'button, textarea, input, select, a[href], [tabindex]:not([tabindex="-1"])';
let nextId = 0;

/**
 * The base of every dialog, after the WAI-ARIA APG pattern (FR-218): the focus goes inside and
 * stays there, Escape closes, and on closing the focus returns to whatever opened it.
 *
 * The parent shows it with `@if`, gives the content and closes it on `closed`.
 */
@Component({
  selector: 'app-modal',
  template: `
    <!-- A click on the backdrop does nothing, and must not take the focus out of the dialog. -->
    <div
      #backdrop
      class="fixed inset-0 z-50 flex items-center justify-center bg-brand/75 p-4"
      (mousedown)="$event.target === backdrop && $event.preventDefault()"
    >
      <div
        #panel
        role="dialog"
        aria-modal="true"
        tabindex="-1"
        class="max-h-full w-full overflow-y-auto rounded-card bg-white p-7 text-ink shadow-raised max-md:p-5"
        [class]="wide() ? 'max-w-4xl' : 'max-w-lg'"
        [attr.aria-labelledby]="headingId"
        [attr.aria-describedby]="describedBy()"
        (keydown)="keydown($event)"
      >
        <h2 class="mt-0 wrap-anywhere" [id]="headingId">{{ heading() }}</h2>
        <ng-content />
      </div>
    </div>
  `,
})
export class Modal implements OnDestroy {
  private readonly injector = inject(Injector);
  private readonly opener = document.activeElement as HTMLElement | null;
  private readonly panel = viewChild.required<ElementRef<HTMLElement>>('panel');

  readonly heading = input.required<string>();
  /** The id of the text, in the content, that explains the dialog. */
  readonly describedBy = input<string | null>(null);
  /** For pictures and videos, instead of a question. */
  readonly wide = input(false, { transform: booleanAttribute });
  /** Escape was pressed. */
  readonly closed = output<void>();

  protected readonly headingId = `janela-${++nextId}-titulo`;

  constructor() {
    afterNextRender(() => this.focusables()[0]?.focus(), { injector: this.injector });
  }

  ngOnDestroy(): void {
    if (this.opener?.isConnected) {
      this.opener.focus();
    }
  }

  protected keydown(event: KeyboardEvent): void {
    if (event.key === 'Escape') {
      event.preventDefault();
      this.closed.emit();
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
    // The panel itself has the focus after a click on a text.
    if (event.shiftKey && (active === first || active === this.panel().nativeElement)) {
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
