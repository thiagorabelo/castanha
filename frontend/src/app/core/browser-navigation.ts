import { DOCUMENT, Injectable, inject } from '@angular/core';

/** Leaves the SPA: the login and the emergency panel belong to Django, not to the router. */
@Injectable({ providedIn: 'root' })
export class BrowserNavigation {
  private readonly document = inject(DOCUMENT);

  open(url: string): void {
    this.document.location.assign(url);
  }

  /** Whether this tab has a page to go back to. */
  hasPrevious(): boolean {
    return (this.document.defaultView?.history.length ?? 0) > 1;
  }

  back(): void {
    this.document.defaultView?.history.back();
  }
}
