import { Component, input } from '@angular/core';

/** Goes with every score or suggestion of the AI (FR-026); the text comes from the API. */
@Component({
  selector: 'app-ai-disclaimer',
  template: `<p class="border-l-4 border-blue-800 bg-blue-50 px-4 py-2">{{ text() }}</p>`,
})
export class AiDisclaimer {
  readonly text = input.required<string>();
}
