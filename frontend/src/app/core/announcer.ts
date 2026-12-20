import { Injectable, signal } from '@angular/core';

/** Text of the application's `aria-live` region. */
@Injectable({ providedIn: 'root' })
export class Announcer {
  readonly message = signal('');

  announce(message: string): void {
    this.message.set(message);
  }
}
