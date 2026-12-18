import { Component, inject } from '@angular/core';
import { ActivatedRoute } from '@angular/router';

/** Stands in for the menu pages that arrive with later stories; delete it with the last one. */
@Component({
  selector: 'app-placeholder',
  template: `
    <h1>{{ title }}</h1>
    <p>Esta página ainda está em construção.</p>
  `,
})
export class Placeholder {
  protected readonly title = inject(ActivatedRoute).snapshot.title;
}
