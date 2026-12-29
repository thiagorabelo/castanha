import { Component, inject } from '@angular/core';

import { SessionService } from '../../core/session';
import { PageBand } from '../../shared/page-band/page-band';

/** Privacy page, open without login (FR-100, FR-102, FR-107). */
@Component({
  selector: 'app-privacy',
  imports: [PageBand],
  templateUrl: './privacy.html',
})
export class Privacy {
  protected readonly config = inject(SessionService).config;

  /** The shortcuts of "Nesta página": the `id` and the text of each title, in order (D-70). */
  protected readonly parts = [
    { id: 'entrada', title: 'Como você entra' },
    { id: 'dados', title: 'Quais dados são tratados e para quê' },
    { id: 'quem-ve', title: 'Quem vê cada dado' },
    { id: 'ia', title: 'Uso de inteligência artificial' },
    { id: 'prazos', title: 'Por quanto tempo os dados são guardados' },
    { id: 'direitos', title: 'Seus direitos e contato' },
  ];

  protected goTo(event: Event, id: string): void {
    event.preventDefault(); // the title takes the focus, and the page is not loaded again
    const title = document.getElementById(id)!;
    title.scrollIntoView();
    title.focus({ preventScroll: true });
  }
}
