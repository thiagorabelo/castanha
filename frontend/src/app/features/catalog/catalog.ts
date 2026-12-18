import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';

import { IdeasApi } from '../../core/ideas-api';
import { IdeaList } from '../../shared/idea-list';

/** Published ideas, newest first. Search, filter and order arrive with US4. */
@Component({
  selector: 'app-catalog',
  imports: [IdeaList, RouterLink],
  template: `
    <h1>Catálogo de ideias</h1>
    <p><a class="button" routerLink="/ideias/nova">Cadastrar ideia</a></p>
    <app-idea-list [load]="load" empty="Nenhuma ideia foi publicada ainda." />
  `,
})
export class Catalog {
  private readonly api = inject(IdeasApi);
  protected readonly load = () => this.api.list();
}
