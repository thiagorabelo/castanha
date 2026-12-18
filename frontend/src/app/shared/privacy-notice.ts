import { Component } from '@angular/core';

/**
 * Fixed notice, with nothing to click (FR-010). Give it an `id` and name it in the
 * `aria-describedby` of the fields.
 */
@Component({
  selector: 'app-privacy-notice',
  host: { class: 'block border-l-4 border-amber-600 bg-amber-50 px-4 py-1' },
  template: `
    <p>
      <strong>Não inclua seu nome nem outros dados pessoais</strong>, seus ou de outras pessoas, no
      título, na descrição ou nos anexos. O que você escrever aparece como está.
    </p>
  `,
})
export class PrivacyNotice {}
