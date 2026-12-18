import { Component, inject } from '@angular/core';

import { SessionService } from '../../core/session';

/** Provisional start page; the catalog takes its place (US1 and US4). */
@Component({
  selector: 'app-home',
  template: `
    <h1>Catálogo de Ideias de Inovação</h1>
    <p>Olá, {{ me()?.name }}. O catálogo de ideias aparecerá nesta página.</p>
  `,
})
export class Home {
  protected readonly me = inject(SessionService).me;
}
