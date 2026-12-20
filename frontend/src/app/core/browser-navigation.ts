import { DOCUMENT, Injectable, inject } from '@angular/core';

/** Leaves the SPA: the login belongs to Django, not to the router. */
@Injectable({ providedIn: 'root' })
export class BrowserNavigation {
  private readonly document = inject(DOCUMENT);

  open(url: string): void {
    this.document.location.assign(url);
  }
}
