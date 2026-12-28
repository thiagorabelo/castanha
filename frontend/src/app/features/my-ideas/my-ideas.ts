import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';

import { IdeasApi } from '../../core/ideas-api';
import { IdeaList } from '../../shared/idea-list';
import { PageBand } from '../../shared/page-band/page-band';

/** The person's own ideas in every status, drafts and hidden ones included (FR-062). */
@Component({
  selector: 'app-my-ideas',
  imports: [IdeaList, PageBand, RouterLink],
  template: `
    <app-page-band heading="Minhas ideias" current="Minhas ideias">
      <a class="button" routerLink="/ideias/nova">Cadastrar ideia</a>
    </app-page-band>
    <div class="wrap pt-6 pb-14">
      <app-idea-list [load]="load" empty="Você ainda não cadastrou nenhuma ideia." />
    </div>
  `,
})
export class MyIdeas {
  private readonly api = inject(IdeasApi);
  protected readonly load = () => this.api.mine();
}
