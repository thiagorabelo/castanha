import { Component, inject } from '@angular/core';

import { SessionService } from '../core/session';

/**
 * Next to both ways of sending an idea to the AI (FR-101). Give it an `id`. The content, if any,
 * comes before the notice, in the same paragraph.
 */
@Component({
  selector: 'app-ai-provider-notice',
  host: { class: 'block' },
  template: `
    <p class="text-sm text-ink-soft">
      <ng-content />
      O título, a descrição e os anexos que a IA consegue ler são enviados ao serviço de IA do TRE e
      também a um provedor externo ao TRE. {{ config()?.ai_provider_notice }}
    </p>
  `,
})
export class AiProviderNotice {
  protected readonly config = inject(SessionService).config;
}
