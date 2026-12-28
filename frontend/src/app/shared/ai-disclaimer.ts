import { Component, input } from '@angular/core';

/** Goes with every score or suggestion of the AI (FR-026); the text comes from the API. */
@Component({
  selector: 'app-ai-disclaimer',
  template: `<p class="rounded-field border border-line px-4 py-3">{{ text() }}</p>`,
})
export class AiDisclaimer {
  readonly text = input.required<string>();
}
