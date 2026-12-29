import { Component } from '@angular/core';

/** The panel over the title band with the short text and the actions of the screens of access. */
@Component({
  selector: 'app-access-panel',
  host: { class: 'wrap block pb-14' },
  template: `
    <section
      class="relative -mt-14 max-w-180 rounded-card bg-white px-8 py-7.5 text-lg shadow-raised max-md:p-5 [&>:first-child]:mt-0 [&>:last-child]:mb-0"
    >
      <ng-content />
    </section>
  `,
})
export class AccessPanel {}
