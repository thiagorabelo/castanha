import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

import { PageBand } from '../../shared/page-band/page-band';
import { AccessPanel } from './access-panel';

@Component({
  selector: 'app-not-found',
  imports: [AccessPanel, PageBand, RouterLink],
  template: `
    <app-page-band heading="Página não encontrada" current="Página não encontrada" />
    <app-access-panel>
      <p>O endereço pode ter mudado ou sido digitado com erro.</p>
      <p class="mt-6"><a class="button" routerLink="/ideias">Voltar ao catálogo</a></p>
    </app-access-panel>
  `,
})
export class NotFound {}
