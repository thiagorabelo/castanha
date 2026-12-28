import { Component } from '@angular/core';

/**
 * Fixed notice, with nothing to click (FR-010), for the panel beside the form (D-40, D-41). Give it
 * an `id` and name it in the `aria-describedby` of the fields.
 */
@Component({
  selector: 'app-privacy-notice',
  host: { class: 'block' },
  template: `
    <h3 class="mt-4 mb-1 font-bold">Não inclua dados pessoais</h3>
    <p class="my-0 text-[0.9375rem]">
      Não inclua seu nome nem outros dados pessoais, seus ou de outras pessoas, no título, na
      descrição ou nos anexos. O que você escrever aparece como está.
    </p>
  `,
})
export class PrivacyNotice {}
