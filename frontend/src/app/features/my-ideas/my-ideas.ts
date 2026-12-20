import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';

import { IdeasApi } from '../../core/ideas-api';
import { IdeaList } from '../../shared/idea-list';

/** The person's own ideas in every status, drafts and hidden ones included (FR-062). */
@Component({
  selector: 'app-my-ideas',
  imports: [IdeaList, RouterLink],
  template: `
    <h1>Minhas ideias</h1>
    <p><a class="button" routerLink="/ideias/nova">Cadastrar ideia</a></p>
    <app-idea-list [load]="load" empty="Você ainda não cadastrou nenhuma ideia." />
  `,
})
export class MyIdeas {
  private readonly api = inject(IdeasApi);
  protected readonly load = () => this.api.mine();
}
